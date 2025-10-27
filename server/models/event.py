from datetime import datetime, timezone
from extensions import db
from sqlalchemy.dialects.postgresql import JSONB

class Event(db.Model):
    __tablename__ = "events"
    id = db.Column(db.Integer, primary_key=True)
    negotiation_id = db.Column(db.Integer, db.ForeignKey("negotiations.id"), nullable=False, index=True)

    seq   = db.Column(db.Integer, nullable=False)        
    actor = db.Column(db.String(32), nullable=False)       # buyer / seller / system
    type  = db.Column(db.String(64), nullable=False)       # e.g. NEGOTIATION_CREATED, PAID, AUTO_CANCELLED_...
    payload = db.Column(JSONB, nullable=True)

    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    __table_args__ = (
        db.UniqueConstraint("negotiation_id", "seq", name="uq_event_neg_seq"),
        db.Index("ix_event_neg_created", "negotiation_id", "created_at"),
    )
