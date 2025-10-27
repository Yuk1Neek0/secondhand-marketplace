from extensions import db

class Question(db.Model):
    __tablename__ = "questions"

    id = db.Column(db.Integer, primary_key=True)
    negotiation_id = db.Column(db.Integer, db.ForeignKey("negotiations.id"), nullable=False, index=True)
    idx = db.Column(db.Integer, nullable=False)  # 1..5
    body_text = db.Column(db.Text, nullable=False)

    __table_args__ = (
        db.UniqueConstraint("negotiation_id", "idx", name="uq_question_neg_idx"),
    )

