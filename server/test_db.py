# server/test_db.py
from extensions import db
from models.user import User
from app import create_app

app = create_app()

with app.app_context():
    u = User(phone_e164="+15551234567")
    db.session.add(u)
    db.session.commit()
    print("Inserted:", u.id, u.phone_e164)
