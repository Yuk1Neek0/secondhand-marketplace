# server/resources/negotiations.py
from datetime import datetime, timedelta, timezone

from flask import request
from flask_smorest import Blueprint
from flask_jwt_extended import jwt_required, get_jwt_identity
from marshmallow import Schema, fields, validate, validates, ValidationError, pre_load
from werkzeug.exceptions import BadRequest, Forbidden, NotFound

from sqlalchemy import desc, func  # used for ordering and simple aggregates
from extensions import db
from models.negotiation import Negotiation
from models.listing import Listing
from models.question import Question
from models.answer import Answer
from models.event import Event
from models.user import User  # used to render counterparty display info

blp = Blueprint("negotiations_bp", __name__, url_prefix="/negotiations")


# -------- Helpers --------
def _strip_or_none(v):
    """Trim whitespace; convert empty string to None."""
    if v is None:
        return None
    s = v.strip()
    return s or None


def _ensure_participant(nego: "Negotiation", user_id: int) -> int:
    """
    Ensure the current user is either the buyer or the seller of this negotiation.
    Returns the seller_id (resolved via listing if it's not on the negotiation).
    """
    seller_id = getattr(nego, "seller_id", None)
    if seller_id is None:
        lst = db.session.get(Listing, nego.listing_id)
        if not lst:
            raise BadRequest("Linked listing not found.")
        seller_id = lst.seller_id

    if user_id not in (nego.buyer_id, seller_id):
        raise Forbidden("Not a participant of this negotiation.")
    return seller_id


# -------- Schemas (inputs) --------
class QuestionInSchema(Schema):
    body_text = fields.Str(required=True, validate=validate.Length(min=1, max=200))

    @pre_load
    def strip_body(self, data, **kwargs):
        if "body_text" in data:
            data["body_text"] = _strip_or_none(data["body_text"])
        return data

    @validates("body_text")
    def validate_not_blank(self, v):
        if not v or not v.strip():
            raise ValidationError("Question cannot be blank.")


class CreateNegotiationSchema(Schema):
    listing_id = fields.Int(required=True)
    # 1~5 questions, each 1~200 chars
    questions = fields.List(
        fields.Nested(QuestionInSchema),
        required=True,
        validate=validate.Length(min=1, max=5),
    )

    @validates("questions")
    def validate_unique_nonempty(self, items):
        """Disallow blank and duplicated questions (case-insensitive)."""
        seen = set()
        for q in items:
            txt = (q.get("body_text") or "").strip()
            if not txt:
                raise ValidationError("Question cannot be blank.")
            key = txt.lower()
            if key in seen:
                raise ValidationError("Duplicate questions are not allowed.")
            seen.add(key)


class AnswerInSchema(Schema):
    idx = fields.Int(required=True, validate=validate.Range(min=1, max=5))
    body_text = fields.Str(allow_none=True, load_default=None, validate=validate.Length(max=2000))
    media_urls = fields.List(fields.Url(), allow_none=True, load_default=None)

    @pre_load
    def strip_text(self, data, **kwargs):
        if "body_text" in data:
            data["body_text"] = _strip_or_none(data["body_text"])
        return data


class DecisionSchema(Schema):
    decision = fields.Str(required=True, validate=validate.OneOf(["accept", "reject"]))
    reason = fields.Str(allow_none=True, load_default=None, validate=validate.Length(max=500))

    @pre_load
    def norm(self, data, **kwargs):
        """Normalize decision and optional reason content."""
        if "decision" in data and isinstance(data["decision"], str):
            data["decision"] = data["decision"].lower()
        if "reason" in data:
            data["reason"] = _strip_or_none(data["reason"])
        return data


class ListNegotiationsQuerySchema(Schema):
    """
    Query params for listing user's negotiations (buyer/seller view).
    """
    role = fields.Str(load_default="buyer", validate=validate.OneOf(["buyer", "seller"]))
    page = fields.Int(load_default=1, validate=validate.Range(min=1))
    size = fields.Int(load_default=10, validate=validate.Range(min=1, max=100))


# -------- Create negotiation --------
@blp.route("", methods=["POST"])
@jwt_required()
@blp.arguments(CreateNegotiationSchema)
def create_nego(payload):
    """
    Create a negotiation for a listing:
    - listing must be active;
    - buyer cannot be the seller (no self-deal);
    - 1~5 questions required; duplicates not allowed.
    """
    me = int(get_jwt_identity())
    listing_id = payload["listing_id"]
    questions = payload["questions"]

    lst = db.session.get(Listing, listing_id)
    if not lst or not getattr(lst, "is_active", True):
        raise BadRequest("Listing not available.")

    if lst.seller_id == me:
        raise BadRequest("You cannot start a negotiation on your own listing.")

    now = datetime.now(timezone.utc)
    # Set seller deadline to 23:59:00 of the next day (UTC)
    seller_deadline = (now + timedelta(days=1)).replace(hour=23, minute=59, second=0, microsecond=0)

    nego = Negotiation(
        listing_id=listing_id,
        buyer_id=me,
        status="pending_questions",
        seller_reply_due_at=seller_deadline,
        buyer_decision_due_at=None,
        created_at=now,
    )
    db.session.add(nego)
    db.session.flush()  # get nego.id for FK inserts

    for i, item in enumerate(questions[:5], start=1):
        db.session.add(Question(negotiation_id=nego.id, idx=i, body_text=item["body_text"]))

    # Append event (seq starts from 1)
    db.session.add(
        Event(
            negotiation_id=nego.id,
            seq=1,
            actor="buyer",
            type="NEGOTIATION_CREATED",
            payload={"listing_id": listing_id, "question_count": len(questions)},
        )
    )

    db.session.commit()
    return {
        "negotiation_id": nego.id,
        "seller_reply_due_at": nego.seller_reply_due_at.isoformat() if nego.seller_reply_due_at else None,
    }, 201


# -------- Get negotiation (participant-only) --------
@blp.route("/<int:nego_id>", methods=["GET"])
@jwt_required()
def get_nego(nego_id: int):
    """
    Fetch a negotiation detail.
    Only the buyer or the seller can view this resource.
    """
    nego = db.session.get(Negotiation, nego_id)
    if not nego:
        raise NotFound("Negotiation not found.")

    me = int(get_jwt_identity())
    seller_id = _ensure_participant(nego, me)

    # Query questions and answers in order (1..5)
    qs = (
        db.session.query(Question)
        .filter_by(negotiation_id=nego_id)
        .order_by(Question.idx.asc())
        .all()
    )
    ans = (
        db.session.query(Answer)
        .filter_by(negotiation_id=nego_id)
        .order_by(Answer.idx.asc())
        .all()
    )

    return {
        "id": nego.id,
        "listing_id": nego.listing_id,
        "buyer_id": nego.buyer_id,
        "seller_id": seller_id,
        "status": nego.status,
        "seller_reply_due_at": nego.seller_reply_due_at.isoformat() if nego.seller_reply_due_at else None,
        "buyer_decision_due_at": nego.buyer_decision_due_at.isoformat() if nego.buyer_decision_due_at else None,
        "questions": [{"idx": q.idx, "body_text": q.body_text} for q in qs],
        "answers": [
            {
                "idx": a.idx,
                "body_text": a.body_text,
                "media_urls": a.media_urls,
                "created_at": a.created_at.isoformat() if getattr(a, "created_at", None) else None,
            }
            for a in ans
        ],
    }, 200


# -------- Seller submits answers --------
@blp.route("/<int:nego_id>/answers:submit", methods=["POST"])
@jwt_required()
@blp.arguments(AnswerInSchema(many=True))
def submit_answers(answers_payload, nego_id: int):
    """
    Seller upserts answers by (negotiation_id, idx).
    - Only seller can submit answers.
    - idx must be between 1..5.
    - When all questions are answered, status moves to 'answered' and buyer deadline is set.
    """
    nego = db.session.get(Negotiation, nego_id)
    if not nego:
        raise NotFound("Negotiation not found.")

    lst = db.session.get(Listing, nego.listing_id)
    if not lst:
        raise BadRequest("Linked listing not found.")
    if int(get_jwt_identity()) != lst.seller_id:
        raise Forbidden("Only the seller can submit answers.")

    # Upsert by (negotiation_id, idx)
    for a in answers_payload:
        idx = a["idx"]
        obj = (
            db.session.query(Answer)
            .filter_by(negotiation_id=nego_id, idx=idx)
            .one_or_none()
        )
        if obj:
            obj.body_text = a.get("body_text")
            obj.media_urls = a.get("media_urls")
        else:
            db.session.add(
                Answer(
                    negotiation_id=nego_id,
                    idx=idx,
                    body_text=a.get("body_text"),
                    media_urls=a.get("media_urls"),
                )
            )

    # If all questions have answers, move to 'answered'
    total_q = db.session.query(Question).filter_by(negotiation_id=nego_id).count()
    total_a = db.session.query(Answer).filter_by(negotiation_id=nego_id).count()
    if total_q > 0 and total_q == total_a:
        nego.status = "answered"
        nego.buyer_decision_due_at = datetime.now(timezone.utc) + timedelta(days=1)

    # Append event with next seq
    next_seq = (
        (db.session.query(func.coalesce(func.max(Event.seq), 0))
         .filter_by(negotiation_id=nego_id)
         .scalar()
         or 0)
        + 1
    )
    db.session.add(
        Event(
            negotiation_id=nego_id,
            seq=next_seq,
            actor="seller",
            type="ANSWERS_SUBMITTED",
            payload={"count": len(answers_payload)},
        )
    )

    db.session.commit()
    return {
        "status": nego.status,
        "buyer_decision_due_at": nego.buyer_decision_due_at.isoformat() if nego.buyer_decision_due_at else None,
    }, 200


# -------- Buyer decision --------
@blp.route("/<int:nego_id>/decision", methods=["POST"])
@jwt_required()
@blp.arguments(DecisionSchema)
def buyer_decision(payload, nego_id: int):
    """
    Buyer makes a decision: accept or reject.
    Only the buyer can call this endpoint.
    """
    decision = payload["decision"]  # 'accept' | 'reject'
    reason = payload.get("reason")

    nego = db.session.get(Negotiation, nego_id)
    if not nego:
        raise NotFound("Negotiation not found.")
    if int(get_jwt_identity()) != nego.buyer_id:
        raise Forbidden("Only the buyer can decide.")

    next_seq = (
        (db.session.query(func.coalesce(func.max(Event.seq), 0))
         .filter_by(negotiation_id=nego_id)
         .scalar()
         or 0)
        + 1
    )

    if decision == "accept":
        nego.status = "accepted"
        db.session.add(
            Event(
                negotiation_id=nego_id,
                seq=next_seq,
                actor="buyer",
                type="BUYER_ACCEPTED",
                payload=None,
            )
        )
        db.session.commit()
        return {"status": "accepted"}, 200

    # reject path
    nego.status = "rejected"
    db.session.add(
        Event(
            negotiation_id=nego_id,
            seq=next_seq,
            actor="buyer",
            type="BUYER_REJECTED",
            payload={"reason": reason} if reason else None,
        )
    )
    db.session.commit()
    return {"status": "rejected"}, 200


# -------- List user's negotiations (buyer/seller) --------
@blp.get("")
@jwt_required()
@blp.arguments(ListNegotiationsQuerySchema, location="query")
def list_negotiations(args):
    """
    Lightweight list for "My Negotiations" page.
    Sort by latest activity:
      MAX(Event.created_at) if exists, otherwise Negotiation.created_at.
    """
    role = args["role"]
    page = args["page"]
    size = args["size"]
    me = int(get_jwt_identity())

    # Subquery: last event time per negotiation
    last_evt_sq = (
        db.session.query(
            Event.negotiation_id.label("nid"),
            func.max(Event.created_at).label("last_event_at"),
        )
        .group_by(Event.negotiation_id)
        .subquery()
    )

    # Base query returns: (Negotiation, Listing, CounterpartyUser, last_event_at)
    q = (
        db.session.query(
            Negotiation,
            Listing,
            User,
            last_evt_sq.c.last_event_at,
        )
        .join(Listing, Listing.id == Negotiation.listing_id)
        .outerjoin(last_evt_sq, last_evt_sq.c.nid == Negotiation.id)
    )

    if role == "seller":
        # Seller perspective → counterparty is buyer
        q = q.join(User, User.id == Negotiation.buyer_id).filter(Listing.seller_id == me)
    else:
        # Buyer perspective → counterparty is seller
        q = q.join(User, User.id == Listing.seller_id).filter(Negotiation.buyer_id == me)

    # Sort by COALESCE(last_event_at, Negotiation.created_at) DESC
    sort_key = func.coalesce(last_evt_sq.c.last_event_at, Negotiation.created_at)
    q = q.order_by(sort_key.desc()).limit(size).offset((page - 1) * size)

    rows = q.all()
    items = []
    for n, lst, counterparty, last_evt in rows:
        items.append(
            {
                "negotiation_id": n.id,
                "listing_id": lst.id,
                "listing_title": lst.title,
                "listing_price_cents": lst.price_cents,
                "status": n.status,
                "counterparty_display": getattr(counterparty, "phone_e164", None)
                or getattr(counterparty, "email", None)
                or getattr(counterparty, "name", None),
                # Use last event time, fallback to negotiation created time
                "last_event_at": (last_evt or getattr(n, "created_at", None)).isoformat()
                if (last_evt or getattr(n, "created_at", None))
                else None,
                "message_count": getattr(n, "message_count", 0) or 0,
            }
        )

    return {"items": items, "page": page, "size": size}, 200

