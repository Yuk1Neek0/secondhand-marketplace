# server/models/negotiation.py
from datetime import datetime, timezone
from extensions import db

class Negotiation(db.Model):
    __tablename__ = "negotiations"

    id = db.Column(db.Integer, primary_key=True)

    listing_id = db.Column(
        db.Integer, db.ForeignKey("listings.id"), nullable=False, index=True
    )
    buyer_id = db.Column(
        db.Integer, db.ForeignKey("users.id"), nullable=False, index=True
    )

    status = db.Column(db.String(32), nullable=False, default="pending_questions")
    seller_reply_due_at = db.Column(db.DateTime(timezone=True), nullable=True)
    buyer_decision_due_at = db.Column(db.DateTime(timezone=True), nullable=True)

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
