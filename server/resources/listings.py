# server/resources/listings.py
from datetime import datetime, timezone

from flask_smorest import Blueprint
from flask_jwt_extended import jwt_required, get_jwt_identity
from marshmallow import Schema, fields, validate, validates, ValidationError, pre_load
from werkzeug.exceptions import Forbidden, NotFound

from sqlalchemy import func  # ✅ for aggregation
from extensions import db
from models.listing import Listing
from models.negotiation import Negotiation  # ✅ to count active conversations

blp = Blueprint("listings_bp", __name__, url_prefix="/listings")


# -------- Helpers --------
def _strip_or_none(v):
    """Trim whitespace; convert empty string to None."""
    if v is None:
        return None
    s = v.strip()
    return s or None


# -------- Schemas --------
class ListingCreateSchema(Schema):
    """
    Payload for creating a listing.
    `image_url` is optional. We accept both `image_url` and camelCase `imageUrl`.
    """
    title = fields.Str(required=True, validate=validate.Length(min=1, max=120))
    description = fields.Str(allow_none=True, load_default=None, validate=validate.Length(max=2000))
    price_cents = fields.Int(required=True, validate=validate.Range(min=1, max=10_000_000))
    # If you want strict URL validation, use Url; otherwise use Str. Here we choose Url.
    image_url = fields.Url(allow_none=True, load_default=None)

    @pre_load
    def normalize_inputs(self, data, **kwargs):
        """Normalize text inputs, coalesce camelCase to snake_case, and empty string to None."""
        # Coalesce camelCase -> snake_case for FE flexibility
        if "image_url" not in data and "imageUrl" in data:
            data["image_url"] = data.get("imageUrl")

        # Normalize strings
        if "title" in data:
            data["title"] = _strip_or_none(data["title"])
        if "description" in data:
            data["description"] = _strip_or_none(data["description"])
        if "image_url" in data:
            data["image_url"] = _strip_or_none(data["image_url"])
        return data

    @validates("title")
    def validate_title_not_blank(self, v):
        """Extra safety: reject blank titles after trimming."""
        if not v or not v.strip():
            raise ValidationError("Title cannot be blank.")


class ListingOutSchema(Schema):
    """
    Public/owner-facing output representation of a listing.
    Always include `image_url`; when the model doesn't define it, this will be None.
    Also expose `active_conversations` which is computed at query time (not a DB column).
    """
    id = fields.Int()
    title = fields.Str()
    description = fields.Str(allow_none=True)
    price_cents = fields.Int()
    is_active = fields.Bool()
    seller_id = fields.Int()
    # Prefer a plain Str now that the column exists; fall back safely if not.
    image_url = fields.Function(lambda obj: getattr(obj, "image_url", None), allow_none=True)
    # Computed, runtime-only field (default 0 if not attached by the list handler)
    active_conversations = fields.Function(lambda obj: int(getattr(obj, "active_conversations", 0)))
    created_at = fields.DateTime()
    updated_at = fields.DateTime(allow_none=True)
    deactivated_at = fields.DateTime(allow_none=True)


class ListQuerySchema(Schema):
    """
    Query params for listing collection:
    pagination, basic filters, and sorting.
    """
    # Pagination
    page = fields.Int(load_default=1, validate=validate.Range(min=1))
    size = fields.Int(load_default=20, validate=validate.Range(min=1, max=100))
    # Filters
    include_inactive = fields.Bool(load_default=False)
    seller_id = fields.Int(allow_none=True, load_default=None)
    q = fields.Str(allow_none=True, load_default=None, validate=validate.Length(max=120))
    # Sorting
    sort_by = fields.Str(load_default="created_at", validate=validate.OneOf(["created_at", "price_cents"]))
    order = fields.Str(load_default="desc", validate=validate.OneOf(["asc", "desc"]))

    @pre_load
    def strip_query(self, data, **kwargs):
        """Normalize the keyword filter."""
        if "q" in data:
            data["q"] = _strip_or_none(data["q"])
        return data


# -------- Health --------
@blp.get("/_health")
def health():
    """Simple health endpoint."""
    return {"ok": True}


# -------- Create --------
@blp.post("/")
@blp.arguments(ListingCreateSchema)
@blp.response(201, ListingOutSchema)
@jwt_required()
def create_listing(payload):
    """
    Create a listing for the current authenticated seller.
    Only set `image_url` if the column exists in the model to avoid runtime errors
    when the DB schema hasn't been migrated yet.
    """
    seller_id = int(get_jwt_identity())

    lst_kwargs = dict(
        seller_id=seller_id,
        title=payload["title"],
        description=payload.get("description"),
        price_cents=payload["price_cents"],
        is_active=True,
    )

    # Defensive: only add image_url if the model supports it.
    if hasattr(Listing, "image_url"):
        img = payload.get("image_url")
        if isinstance(img, str) and img.strip():
            lst_kwargs["image_url"] = img.strip()

    lst = Listing(**lst_kwargs)

    db.session.add(lst)
    db.session.commit()
    return lst


# -------- Detail --------
@blp.get("/<int:lid>")
@blp.response(200, ListingOutSchema)
def get_listing(lid: int):
    """
    Public detail API; returns only active items by default.
    Inactive items are treated as not found for now.
    """
    lst = db.session.get(Listing, lid)
    if not lst or not lst.is_active:
        raise NotFound("Listing not found")
    # Optional: attach 0 to make the field always present in detail as well.
    if not hasattr(lst, "active_conversations"):
        lst.active_conversations = 0
    return lst


# -------- List (paged + filters) --------
@blp.get("/")
@blp.arguments(ListQuerySchema, location="query")
@blp.response(200, ListingOutSchema(many=True))
def list_listings(args):
    """
    List listings with pagination, optional filters and sorting.
    Supported filters: include_inactive, seller_id, keyword 'q'.
    Also computes `active_conversations` in **one** grouped SQL to avoid N+1 queries.
    """
    page = args["page"]
    size = args["size"]
    include_inactive = args["include_inactive"]
    seller_id = args.get("seller_id")
    keyword = args.get("q")
    sort_by = args["sort_by"]
    order = args["order"]

    q = Listing.query

    # Show only active listings unless explicitly told otherwise.
    if not include_inactive:
        q = q.filter_by(is_active=True)

    if seller_id:
        q = q.filter(Listing.seller_id == seller_id)

    if keyword:
        like = f"%{keyword}%"
        # On PostgreSQL use ILIKE for case-insensitive matching.
        q = q.filter((Listing.title.ilike(like)) | (Listing.description.ilike(like)))

    # Sorting
    sort_col = Listing.created_at if sort_by == "created_at" else Listing.price_cents
    q = q.order_by(sort_col.asc() if order == "asc" else sort_col.desc())

    # Page slice
    items = q.limit(size).offset((page - 1) * size).all()

    # ---------- Batch-compute `active_conversations` (avoid N+1) ----------
    # Only count negotiations considered "active" by business rules.
    ACTIVE_STATES = ("pending_questions", "answered")

    # Collect current page listing ids and early-exit if empty page.
    ids = [it.id for it in items]
    if ids:
        # Single grouped query: listing_id -> count of active negotiations
        rows = (
            db.session.query(Negotiation.listing_id, func.count(Negotiation.id))
            .filter(Negotiation.listing_id.in_(ids))
            .filter(Negotiation.status.in_(ACTIVE_STATES))
            .group_by(Negotiation.listing_id)
            .all()
        )
        counts = {lid: int(cnt) for (lid, cnt) in rows}

        # Attach a runtime field to each Listing object so the schema can serialize it.
        for it in items:
            it.active_conversations = counts.get(it.id, 0)
    else:
        # Empty page: still attach 0 to keep field presence consistent
        for it in items:
            it.active_conversations = 0
    # ---------------------------------------------------------------------

    return items


# -------- Deactivate (seller only) --------
@blp.patch("/<int:lid>/deactivate")
@jwt_required()
def deactivate_listing(lid: int):
    """
    Seller-only: deactivate a listing (idempotent).
    Non-owner cannot deactivate others' listings.
    Cannot deactivate if there are active negotiations.
    """
    me = int(get_jwt_identity())
    lst = db.session.get(Listing, lid)
    if not lst:
        raise NotFound("Listing not found")
    if lst.seller_id != me:
        raise Forbidden("Only the seller can deactivate this listing.")
    if not lst.is_active:
        return {"ok": True}

    # Check for active negotiations
    ACTIVE_STATES = ("pending_questions", "answered")
    active_neg_count = (
        db.session.query(func.count(Negotiation.id))
        .filter(Negotiation.listing_id == lid)
        .filter(Negotiation.status.in_(ACTIVE_STATES))
        .scalar()
    )

    if active_neg_count > 0:
        raise Forbidden(
            f"Cannot deactivate listing with {active_neg_count} active negotiation(s). "
            "Please wait for negotiations to expire or complete."
        )

    lst.is_active = False
    lst.deactivated_at = datetime.now(timezone.utc)
    db.session.commit()
    return {"ok": True}


# -------- Delete (seller only) --------
@blp.delete("/<int:lid>")
@jwt_required()
def delete_listing(lid: int):
    """
    Seller-only: permanently delete a listing.
    Requirements:
    - Listing must be inactive
    - No active negotiations (pending_questions or answered)
    """
    me = int(get_jwt_identity())
    lst = db.session.get(Listing, lid)
    if not lst:
        raise NotFound("Listing not found")
    if lst.seller_id != me:
        raise Forbidden("Only the seller can delete this listing.")

    # Must be inactive to delete
    if lst.is_active:
        raise Forbidden("Cannot delete an active listing. Please deactivate it first.")

    # Check for active negotiations
    ACTIVE_STATES = ("pending_questions", "answered")
    active_neg_count = (
        db.session.query(func.count(Negotiation.id))
        .filter(Negotiation.listing_id == lid)
        .filter(Negotiation.status.in_(ACTIVE_STATES))
        .scalar()
    )

    if active_neg_count > 0:
        raise Forbidden(
            f"Cannot delete listing with {active_neg_count} active negotiation(s). "
            "Please wait for negotiations to expire or complete."
        )

    # Safe to delete
    db.session.delete(lst)
    db.session.commit()
    return {"ok": True, "message": "Listing deleted successfully"}
