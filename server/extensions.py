# server/extensions.py
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from flask_smorest import Api

db = SQLAlchemy()
jwt = JWTManager()
api = Api()

try:
    from flask_apscheduler import APScheduler
    scheduler = APScheduler()
except Exception:
    scheduler = None  #
