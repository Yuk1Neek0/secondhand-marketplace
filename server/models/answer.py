from datetime import datetime, timezone
from extensions import db
from sqlalchemy.dialects.postgresql import JSONB

class Answer(db.Model):
    __tablename__ = "answers"
    id = db.Column(db.Integer, primary_key=True)
    negotiation_id = db.Column(db.Integer, db.ForeignKey("negotiations.id"), nullable=False, index=True)
    idx = db.Column(db.Integer, nullable=False)  # 
    body_text = db.Column(db.Text, nullable=True)
    media_urls = db.Column(JSONB, nullable=True)  # ["s3://...","..."]

    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    __table_args__ = (
        db.UniqueConstraint("negotiation_id", "idx", name="uq_answer_neg_idx"),
    )