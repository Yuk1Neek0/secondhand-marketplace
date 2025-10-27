# server/jobs/checks.py
from __future__ import annotations

from datetime import datetime, timezone
from flask import current_app
from sqlalchemy import func

from extensions import db
from models.negotiation import Negotiation
from models.listing import Listing
from models.event import Event


# ---------- Helpers ----------
def _utcnow() -> datetime:
    """Return timezone-aware UTC 'now'."""
    return datetime.now(timezone.utc)


def _next_seq(nid: int) -> int:
    """Compute next Event.seq for a negotiation."""
    return (
        (db.session.query(func.coalesce(func.max(Event.seq), 0))
         .filter_by(negotiation_id=nid)
         .scalar()
         or 0) + 1
    )


def _with_app_ctx(app, fn):
    """Run job function inside app context and log any unexpected errors."""
    with app.app_context():
        try:
            fn()
        except Exception as e:  # noqa: BLE001 - we want to log any job exceptions
            current_app.logger.exception("[jobs] job error: %s", e)


# ---------- Core jobs ----------
def _auto_expire_seller_replies():
    """
    Seller timeout:
      - PRE:  status == 'pending_questions'
      - DUE:  seller_reply_due_at is not None AND < now
      - ACTIONS:
          1) Deactivate listing (idempotent)
          2) Transition negotiation -> 'closed_seller_timeout' (idempotent)
          3) Append one Event ONLY WHEN something changed (idempotent)
    """
    now = _utcnow()

    # Find negotiations still waiting for seller reply and already past due time
    rows = (
        db.session.query(Negotiation)
        .filter(
            Negotiation.status == "pending_questions",
            Negotiation.seller_reply_due_at.isnot(None),
            Negotiation.seller_reply_due_at < now,
        )
        .all()
    )

    touched_listings = 0
    touched_negot = 0
    appended_events = 0

    for n in rows:
        changed = False

        # 1) Deactivate listing if still active (idempotent)
        lst = db.session.get(Listing, n.listing_id)
        if lst and lst.is_active:
            lst.is_active = False
            lst.deactivated_at = now
            changed = True
            touched_listings += 1

        # 2) Transition negotiation status if still waiting on seller (idempotent)
        if n.status == "pending_questions":
            n.status = "closed_seller_timeout"
            changed = True
            touched_negot += 1

        # 3) Only append an event if any state actually changed
        if changed:
            seq = _next_seq(n.id)
            db.session.add(
                Event(
                    negotiation_id=n.id,
                    seq=seq,
                    actor="system",
                    type="SELLER_REPLY_TIMEOUT",
                    payload={"at": now.isoformat()},
                )
            )
            appended_events += 1

    if touched_listings or touched_negot:
        db.session.commit()

    current_app.logger.info(
        "[jobs] seller_timeout: deactivated_listings=%s, closed_negot=%s, events=%s",
        touched_listings, touched_negot, appended_events
    )


def _auto_expire_buyer_decisions():
    """
    Buyer timeout:
      - PRE:  status == 'answered'  (seller already answered)
      - DUE:  buyer_decision_due_at is not None AND < now
      - ACTIONS:
          1) Transition negotiation -> 'closed_buyer_timeout' (idempotent)
          2) Append one Event ONLY WHEN status changed
    """
    now = _utcnow()

    rows = (
        db.session.query(Negotiation)
        .filter(
            Negotiation.status == "answered",
            Negotiation.buyer_decision_due_at.isnot(None),
            Negotiation.buyer_decision_due_at < now,
        )
        .all()
    )

    touched_negot = 0
    appended_events = 0

    for n in rows:
        changed = False

        if n.status == "answered":
            n.status = "closed_buyer_timeout"
            changed = True
            touched_negot += 1

        if changed:
            seq = _next_seq(n.id)
            db.session.add(
                Event(
                    negotiation_id=n.id,
                    seq=seq,
                    actor="system",
                    type="BUYER_DECISION_TIMEOUT",
                    payload={"at": now.isoformat()},
                )
            )
            appended_events += 1

    if touched_negot:
        db.session.commit()

    current_app.logger.info(
        "[jobs] buyer_timeout: closed_negot=%s, events=%s",
        touched_negot, appended_events
    )


# ---------- Public wrappers for APScheduler ----------
def auto_expire_seller_replies(app):
    """APScheduler entrypoint: run seller-timeout job with app context."""
    _with_app_ctx(app, _auto_expire_seller_replies)


def auto_expire_buyer_decisions(app):
    """APScheduler entrypoint: run buyer-timeout job with app context."""
    _with_app_ctx(app, _auto_expire_buyer_decisions)


def register_jobs(app, scheduler):
    """
    Register recurring jobs to APScheduler.
    - Dev: you can set seconds=10 for faster feedback.
    - Prod: 60s is usually enough; jobs are idempotent so overlap is safe.
    """
    scheduler.add_job(
        id="seller_reply_timeout",
        func=auto_expire_seller_replies,
        trigger="interval",
        seconds=60,
        args=[app],
        replace_existing=True,
    )
    scheduler.add_job(
        id="buyer_decision_timeout",
        func=auto_expire_buyer_decisions,
        trigger="interval",
        seconds=60,
        args=[app],
        replace_existing=True,
    )
    app.logger.info("[jobs] registered: seller_reply_timeout, buyer_decision_timeout (interval=60s)")
