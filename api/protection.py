"""Anti-abuse checks shared by serverless workers."""

import hashlib
import hmac
import os
from urllib.parse import urlsplit

import httpx
from fastapi import HTTPException
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from . import maintenance
from .models import DB, HOSTED, POSTGRES, RequestBucket, Session, User


def post_slots(uid):
    return [f"post:{uid}:{i}" for i in range(7)]


def clear_post_slots(db, uid):
    db.query(RequestBucket).filter(RequestBucket.key.in_(post_slots(uid))).delete()


def reserve_post(db, uid, clock):
    # Seven sliding slots shared by posts and replies. The reservation commits
    # with the post, so validation failures are free and deletions don't reset it.
    if POSTGRES:
        db.query(User.id).filter_by(id=uid).with_for_update().one()
    keys = post_slots(uid)
    used = {
        key
        for (key,) in db.query(RequestBucket.key).filter(
            RequestBucket.key.in_(keys), RequestBucket.expires > clock
        )
    }
    insert = pg_insert if POSTGRES else sqlite_insert
    for key in keys:
        if key in used:
            continue
        reserve = insert(RequestBucket).values(key=key, attempts=1, expires=clock + 60)
        if db.scalar(
            reserve.on_conflict_do_update(
                index_elements=[RequestBucket.key],
                set_={"expires": clock + 60},
                where=RequestBucket.expires <= clock,
            ).returning(RequestBucket.key)
        ):
            return
    raise HTTPException(
        429, "Bir dakikada en fazla 7 gönderi veya yorum paylaşabilirsin."
    )


SITE_KEY = os.getenv("TURNSTILE_SITE_KEY", "").strip()
SECRET = os.getenv("TURNSTILE_SECRET_KEY", "").strip()


def verify(token, action, origin):
    if not SITE_KEY and not SECRET:
        return
    unavailable = HTTPException(
        503, "Güvenlik kontrolü yapılamadı. Biraz sonra tekrar dene."
    )
    if not SITE_KEY or not SECRET:
        raise unavailable
    invalid = HTTPException(400, "Güvenlik kontrolünü yeniden tamamla.")
    if not token or len(token) > 2048:
        raise invalid
    try:
        result = (
            httpx.post(
                "https://challenges.cloudflare.com/turnstile/v0/siteverify",
                data={"secret": SECRET, "response": token},
                timeout=5,
            )
            .raise_for_status()
            .json()
        )
    except (httpx.HTTPError, ValueError):
        raise unavailable from None
    if (
        not isinstance(result, dict)
        or result.get("success") is not True
        or result.get("hostname") != urlsplit(origin).hostname
        or result.get("action") != action
    ):
        raise invalid


def client_address(request):
    if HOSTED:
        ip = request.headers.get("x-vercel-forwarded-for", "").split(",")[0].strip()
        if ip:
            return ip
    return request.client.host if request.client else "unknown"


def increment(ip, group, minute):
    if HOSTED:
        maintenance.prepare_function()
    # Rotate the pseudonym every minute. Never store raw addresses here.
    key = hmac.new(
        (DB.password or SECRET or "local").encode(),
        f"rate:{minute}:{group}:{ip}".encode(),
        hashlib.sha256,
    ).hexdigest()
    insert = pg_insert if POSTGRES else sqlite_insert
    query = insert(RequestBucket).values(key=key, attempts=1, expires=(minute + 1) * 60)
    with Session.begin() as db:
        return db.scalar(
            query.on_conflict_do_update(
                index_elements=[RequestBucket.key],
                set_={"attempts": RequestBucket.attempts + 1},
            ).returning(RequestBucket.attempts)
        )
