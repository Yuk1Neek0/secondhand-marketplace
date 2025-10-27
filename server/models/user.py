from datetime import datetime, timezone
from extensions import db

class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    phone_e164 = db.Column(db.String(32), unique=True, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    # New fields
    name = db.Column(db.String(100), nullable=True)
    username = db.Column(db.String(50), unique=True, nullable=True)
    home_address = db.Column(db.String(200), nullable=True)
    description = db.Column(db.Text, nullable=True)
    birthday = db.Column(db.Date, nullable=True)
    gender = db.Column(db.String(20), nullable=True)
    email = db.Column(db.String(120), nullable=True)
    profile_picture_url = db.Column(db.String(500), nullable=True)
    is_registered = db.Column(db.Boolean, default=False, nullable=False)
