from flask_smorest import Blueprint, abort
from flask_jwt_extended import jwt_required, get_jwt_identity
from marshmallow import Schema, fields, validate
from extensions import db
from models.user import User
from models.negotiation import Negotiation
from models.listing import Listing

blp = Blueprint("users", __name__, url_prefix="/users")

class UserProfileSchema(Schema):
    name = fields.Str(required=True, validate=validate.Length(min=1, max=100))
    username = fields.Str(required=True, validate=validate.Length(min=3, max=50))
    home_address = fields.Str(required=True, validate=validate.Length(max=200))
    description = fields.Str(allow_none=True, validate=validate.Length(max=1000))
    birthday = fields.Date(required=True)
    gender = fields.Str(validate=validate.OneOf(['male', 'female', 'other']))
    email = fields.Email(allow_none=True)
    profile_picture_url = fields.Str(allow_none=True, validate=validate.Length(max=500))

@blp.post("/register")
@jwt_required()
@blp.arguments(UserProfileSchema)
def register_user(profile_data):
    user_id = get_jwt_identity()
    user = User.query.get_or_404(user_id)
    
    # Check if username is already taken
    if User.query.filter(User.username == profile_data['username'], User.id != user_id).first():
        abort(400, message="Username already taken")
    
    # Update user profile
    for key, value in profile_data.items():
        setattr(user, key, value)
    user.is_registered = True
    
    db.session.commit()
    return {"message": "Profile registered successfully"}

@blp.get("/me")
@jwt_required()
def get_profile():
    user_id = get_jwt_identity()
    user = User.query.get_or_404(user_id)
    return {
        "id": user.id,
        "is_registered": user.is_registered,
        "name": user.name,
        "username": user.username,
        "home_address": user.home_address,
        "description": user.description,
        "birthday": user.birthday.isoformat() if user.birthday else None,
        "gender": user.gender,
        "email": user.email,
        "phone_e164": user.phone_e164,
        "profile_picture_url": user.profile_picture_url
    }


@blp.get("/me/breach-history")
@jwt_required()
def get_breach_history():
    """
    Get the current user's negotiation breach history.
    Returns breaches where user failed to respond in time (as buyer or seller).
    Does NOT reveal item details for privacy.
    """
    user_id = int(get_jwt_identity())

    # Find all negotiations where this user breached (timed out)
    # Buyer breaches: closed_buyer_timeout where user is the buyer
    # Seller breaches: closed_seller_timeout where user is the seller (via listing)

    buyer_breaches = (
        db.session.query(Negotiation)
        .filter(
            Negotiation.buyer_id == user_id,
            Negotiation.status == "closed_buyer_timeout"
        )
        .all()
    )

    seller_breaches = (
        db.session.query(Negotiation)
        .join(Listing, Negotiation.listing_id == Listing.id)
        .filter(
            Listing.seller_id == user_id,
            Negotiation.status == "closed_seller_timeout"
        )
        .all()
    )

    # Format breach records (no item details for privacy)
    breaches = []

    for nego in buyer_breaches:
        breaches.append({
            "breach_type": "buyer_timeout",
            "stage": "decision_stage",
            "description": "Failed to make purchase decision in time",
            "occurred_at": nego.buyer_decision_due_at.isoformat() if nego.buyer_decision_due_at else None,
            "negotiation_id": nego.id,
        })

    for nego in seller_breaches:
        breaches.append({
            "breach_type": "seller_timeout",
            "stage": "question_response_stage",
            "description": "Failed to answer buyer's questions in time",
            "occurred_at": nego.seller_reply_due_at.isoformat() if nego.seller_reply_due_at else None,
            "negotiation_id": nego.id,
        })

    # Sort by most recent first
    breaches.sort(key=lambda x: x["occurred_at"] or "", reverse=True)

    # Calculate statistics
    total_breaches = len(breaches)
    buyer_breach_count = len(buyer_breaches)
    seller_breach_count = len(seller_breaches)

    return {
        "total_breaches": total_breaches,
        "buyer_breaches": buyer_breach_count,
        "seller_breaches": seller_breach_count,
        "breaches": breaches,
    }


@blp.get("/<int:user_id>/breach-history")
def get_user_breach_history_public(user_id: int):
    """
    Public endpoint to view any user's breach history.
    Shows breach count and records but NO item details for privacy.
    """
    user = User.query.get_or_404(user_id)

    # Find all negotiations where this user breached
    buyer_breaches = (
        db.session.query(Negotiation)
        .filter(
            Negotiation.buyer_id == user_id,
            Negotiation.status == "closed_buyer_timeout"
        )
        .all()
    )

    seller_breaches = (
        db.session.query(Negotiation)
        .join(Listing, Negotiation.listing_id == Listing.id)
        .filter(
            Listing.seller_id == user_id,
            Negotiation.status == "closed_seller_timeout"
        )
        .all()
    )

    # Format breach records (minimal info for public view)
    breaches = []

    for nego in buyer_breaches:
        breaches.append({
            "breach_type": "buyer_timeout",
            "stage": "decision_stage",
            "description": "Failed to make purchase decision in time",
            "occurred_at": nego.buyer_decision_due_at.isoformat() if nego.buyer_decision_due_at else None,
        })

    for nego in seller_breaches:
        breaches.append({
            "breach_type": "seller_timeout",
            "stage": "question_response_stage",
            "description": "Failed to answer buyer's questions in time",
            "occurred_at": nego.seller_reply_due_at.isoformat() if nego.seller_reply_due_at else None,
        })

    # Sort by most recent first
    breaches.sort(key=lambda x: x["occurred_at"] or "", reverse=True)

    return {
        "user_id": user_id,
        "username": user.username,
        "total_breaches": len(breaches),
        "buyer_breaches": len(buyer_breaches),
        "seller_breaches": len(seller_breaches),
        "breaches": breaches[:20],  # Limit to 20 most recent for public view
    }