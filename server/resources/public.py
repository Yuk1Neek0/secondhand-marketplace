# resources/public.py
from flask_smorest import Blueprint
from flask import jsonify
from sqlalchemy import func, select
from datetime import datetime, date
from extensions import db
from models.event import Event

blp = Blueprint("public_bp", "public", url_prefix="/public")

@blp.get("/history")
def history():

    sub_created = (
        db.session.query(
            Event.negotiation_id,
            func.min(Event.created_at).label("started_at"),
        )
        .filter(Event.type == "NEGOTIATION_CREATED")
        .group_by(Event.negotiation_id)
        .subquery()
    )


    stmt = (
        select(sub_created.c.negotiation_id, sub_created.c.started_at)
        .order_by(sub_created.c.started_at.desc())
        .limit(20)
    )


    rows = db.session.execute(stmt).mappings().all()


    out = []
    for r in rows:
        item = dict(r)  # RowMapping -> dict
        dt = item.get("started_at")
        if isinstance(dt, (datetime, date)):
            item["started_at"] = dt.isoformat()
        out.append(item)

    return jsonify(out)
