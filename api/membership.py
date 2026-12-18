"""Account settings and the one-time welcome survey."""

import calendar
import os
import re
import secrets
import hashlib
import base64
from datetime import date
from urllib.parse import urlencode
from typing import Literal

from argon2.exceptions import VerificationError
from fastapi import APIRouter, Request, Response, HTTPException
from fastapi.responses import RedirectResponse, JSONResponse
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from . import mail
from .auth import (
    registration_open,
    restricted_response,
    DB,
    ME,
    ORIGIN,
    COGNITO,
    login,
    hasher,
    digest,
)
from .models import (
    PROD,
    Preference,
    SessionInfo,
    Login,
    LinkGoogle,
    Post,
    PostDetail,
    Reaction,
    Board,
    PostPoll,
    User,
    Career,
    Note,
    Challenge,
    Filter,
    Follow,
    Salary,
    Ballot,
    PostBallot,
    Report,
    Ticket,
    now,
)
from .community import today, excluded, blocked

router = APIRouter()
GID = os.getenv("GOOGLE_CLIENT_ID", "").strip()
GSECRET = os.getenv("GOOGLE_CLIENT_SECRET", "").strip()
GOOGLE = bool(GID and GSECRET and not COGNITO)
CALLBACK = ORIGIN + "/api/google/callback"


class Settings(BaseModel):
    career: bool = True
    details: bool = True
    network: bool = True
    replies: bool = True
    mentions: bool = True
    follows: bool = True
    goal: str = Field(default="", max_length=80)
    city: str = Field(default="", max_length=50)


def preferences(db, uid):
    p = db.get(Preference, uid)
    if p:
        return p
    p = Preference(user=uid)
    db.add(p)
    db.flush()
    return p


class Welcome(BaseModel):
    action: Literal["skip", "working", "search"]
    months: int | None = Field(default=None, ge=0, le=600, strict=True)
    graduate: bool = False
    share: bool = False


@router.post("/welcome")
def welcome(data: Welcome, db=DB, u=ME):
    if (
        not db.query(Preference)
        .filter_by(user=u.id, welcome=True)
        .update({"welcome": False})
    ):
        return {"saved": False}
    preferences(db, u.id).career = data.share if data.action != "skip" else False
    if data.action != "skip":
        c = db.get(Career, u.id) or Career(user=u.id)
        c.graduate = data.graduate
        c.working_on_entry = data.action == "working"
        if data.action == "search":
            if data.months is None:
                raise HTTPException(422, "Ay sayısını seç.")
            t = today()
            y, m = divmod(t.year * 12 + t.month - 1 - data.months, 12)
            c.start = date(
                y, m + 1, min(t.day, calendar.monthrange(y, m + 1)[1])
            ).isoformat()
            c.found = None
        else:
            c.found = today().isoformat()
        u.seeking = ""
        db.add(c)
    return {"saved": True}


@router.get("/settings")
def settings(db=DB, u=ME):
    p = preferences(db, u.id)
    return dict(
        values=Settings.model_validate(p, from_attributes=True),
        email=u.email,
        password=bool(u.password),
    )


@router.put("/settings")
def put_settings(data: Settings, db=DB, u=ME):
    p = preferences(db, u.id)
    for k, v in data.model_dump().items():
        setattr(p, k, v.strip() if isinstance(v, str) else v)
    return True


@router.get("/sessions")
def sessions(request: Request, db=DB, u=ME):
    cur = digest(request.cookies.get("ik_session", ""))
    return [
        dict(
            id=digest(s.digest),
            expires=s.expires,
            current=cur == s.digest,
            device=i.device if i else "Önceki oturum",
            created=i.created if i else None,
        )
        for s, i in db.query(Login, SessionInfo)
        .outerjoin(SessionInfo, SessionInfo.digest == Login.digest)
        .filter(Login.user == u.id, Login.expires > now())
        .order_by(Login.expires.desc())
    ]


@router.delete("/sessions/{sid}")
def revoke(sid: str, request: Request, db=DB, u=ME):
    cur = digest(request.cookies.get("ik_session", ""))
    for s in db.query(Login).filter(Login.user == u.id, Login.digest != cur):
        if sid == "others" or secrets.compare_digest(digest(s.digest), sid):
            db.delete(s)
    return True


class EmailUpdate(BaseModel):
    turnstile: str = Field(default="", max_length=2048)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    code: str = Field(default="", max_length=8)


@router.post("/access/email")
def update_email(data: EmailUpdate, request: Request, response: Response, db=DB, u=ME):
    from .protection import verify

    verify(data.turnstile, "email", ORIGIN)
    if not u.password or COGNITO:
        raise HTTPException(400, "Giriş sağlayıcını kullan.")
    try:
        hasher.verify(u.password, data.password)
    except VerificationError:
        raise HTTPException(403, "Şifreni kontrol et.")
    email = data.email.lower()
    if db.query(User).filter_by(email=email).first():
        raise HTTPException(409, "Başka bir adres kullan.")
    purpose = f"e{u.id}"
    if not data.code:
        mail.issue(db, email, purpose)
        return dict(pending=True, local=mail.LOCAL)
    mail.consume(db, email, purpose, data.code)
    db.query(Challenge).filter(Challenge.email.in_([email, u.email])).delete()
    db.query(Login).filter_by(user=u.id).delete()
    u.email = email
    try:
        return login(db, u, response, request)
    except IntegrityError:
        raise HTTPException(409, "Başka bir adres kullan.")


@router.get("/google")
def google():
    if not GOOGLE:
        raise HTTPException(503, "Google bağlı değil.")
    state, nonce, verifier = (secrets.token_urlsafe(38) for _ in range(3))
    challenge = (
        base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest())
        .decode()
        .rstrip("=")
    )
    params = dict(
        client_id=GID,
        redirect_uri=CALLBACK,
        response_type="code",
        scope="openid email",
        state=state,
        nonce=nonce,
        code_challenge=challenge,
        code_challenge_method="S256",
    )
    res = RedirectResponse(
        "https://accounts.google.com/o/oauth2/v2/auth?" + urlencode(params)
    )
    res.set_cookie(
        "club_flow",
        ".".join((state, nonce, verifier)),
        max_age=600,
        httponly=True,
        samesite="lax",
        secure=PROD,
    )
    return res


@router.get("/google/callback")
def google_callback(request: Request, state: str = "", code: str = "", db=DB):
    import httpx
    import jwt

    flow = request.cookies.get("club_flow", "").split(".")
    if (
        not GOOGLE
        or not code
        or len(flow) != 3
        or not secrets.compare_digest(state.encode(), flow[0].encode())
    ):
        return RedirectResponse("/?login=failed")
    try:
        token = (
            httpx.post(
                "https://oauth2.googleapis.com/token",
                data=dict(
                    code=code,
                    client_id=GID,
                    client_secret=GSECRET,
                    redirect_uri=CALLBACK,
                    grant_type="authorization_code",
                    code_verifier=flow[2],
                ),
                timeout=8,
            )
            .raise_for_status()
            .json()["id_token"]
        )
        key = jwt.PyJWKClient(
            "https://www.googleapis.com/oauth2/v3/certs", timeout=8
        ).get_signing_key_from_jwt(token)
        claims = jwt.decode(
            token,
            key.key,
            algorithms=["RS256"],
            audience=GID,
            issuer=["https://accounts.google.com", "accounts.google.com"],
            options={"require": ["exp", "iat", "sub", "email"]},
        )
        if claims.get("email_verified") is not True or claims.get("nonce") != flow[1]:
            raise ValueError()
    except (KeyError, ValueError, httpx.HTTPError, jwt.PyJWTError):
        return RedirectResponse("/?login=failed")
    entry = db.query(LinkGoogle).filter_by(subject=claims["sub"]).first()
    if entry:
        u = db.get(User, entry.user)
    else:
        email = claims["email"].lower()
        if db.query(User).filter_by(email=email).first():
            return RedirectResponse("/?login=existing")
        if not registration_open(db):
            return RedirectResponse("/?login=closed")
        u = User(name="uye_" + secrets.token_hex(5), email=email)
        db.add(u)
        db.flush()
        db.add_all(
            [
                LinkGoogle(user=u.id, subject=claims["sub"]),
                Preference(user=u.id, welcome=True),
            ]
        )
    from .auth import suspended

    if u.banned or suspended(db, u):
        res = restricted_response(db, u, True)
    else:
        res = RedirectResponse("/")
        login(db, u, res, request)
    res.delete_cookie("club_flow")
    return res


def erase_post(db, p):
    # A reply belongs to its writer. Keep a content-free marker for live children.
    if db.query(Post.id).filter_by(parent=p.id).first():
        for model in (Reaction, Board, PostPoll, PostDetail, Note, Report):
            db.query(model).filter_by(post=p.id).delete()
        p.user = None
        p.body = "[İçerik silindi]"
        p.title = ""
        p.anon = True
        p.base_score = 0
    else:
        db.delete(p)
    db.flush()


@router.get("/export")
def export(db=DB, u=ME):
    def rows(model, fields):
        return [
            dict((k, getattr(r, k)) for k in fields.split())
            for r in db.query(model).filter_by(user=u.id)
        ]

    data = dict(
        profile={
            k: getattr(u, k)
            for k in "name email job sector bio level seeking created".split()
        },
        settings=settings(db, u)["values"].model_dump(),
        career=rows(Career, "start found working_on_entry graduate interviews stage"),
        posts=rows(Post, "id title body created anon category parent hidden"),
        reactions=rows(Reaction, "post vote saved"),
        follows=rows(Follow, "target"),
        filters=rows(Filter, "target mode"),
        salaries=rows(Salary, "job sector amount"),
        polls=rows(PostBallot, "post choice"),
        daily=rows(Ballot, "day choice"),
        reports=rows(Report, "reason post created closed"),
        tickets=rows(Ticket, "target reason created closed"),
    )
    data["authored_polls"] = [
        {"post": x.post, "options": x.options}
        for x in db.query(PostPoll)
        .join(Post, Post.id == PostPoll.post)
        .filter(Post.user == u.id)
    ]
    data["reviews"] = [
        {"post": x.post, "kind": x.kind, "rating": x.rating}
        for x in db.query(Board)
        .join(Post, Post.id == Board.post)
        .filter(Post.user == u.id)
    ]
    return JSONResponse(
        data,
        headers={"Content-Disposition": 'attachment; filename="issizler-kulubu.json"'},
    )


@router.delete("/salaries")
def erase_salary(db=DB, u=ME):
    db.query(Salary).filter_by(user=u.id).delete()
    return True


@router.get("/network/{uid}")
def network(
    uid: int,
    kind: Literal["followers", "following", "suggestions"],
    offset: int = 0,
    db=DB,
    u=ME,
):
    prefs = db.get(Preference, uid)
    if (
        not db.get(User, uid)
        or blocked(db, u.id, uid)
        or (uid != u.id and prefs and not prefs.network)
    ):
        raise HTTPException(403, "Liste gizli.")
    base = db.query(User).filter(User.banned == False, User.id.not_in(excluded(u)))
    hidden = select(Preference.user).where(
        Preference.network == False, Preference.user != u.id
    )
    base = base.filter(User.id.not_in(hidden))
    if kind == "suggestions":
        mine = preferences(db, u.id)
        base = base.outerjoin(Preference, Preference.user == User.id).filter(
            User.id != u.id,
            User.id.not_in(select(Follow.target).where(Follow.user == u.id)),
            (Preference.details == True) | (Preference.user == None),
        )
        from sqlalchemy import case

        score = (
            case(((User.sector == u.sector) & (User.sector != ""), 1), else_=0)
            + case(((User.job == u.job) & (User.job != ""), 2), else_=0)
            + case(
                ((Preference.goal == mine.goal) & (Preference.goal != ""), 3), else_=0
            )
        )
        base = base.order_by(score.desc())
    elif kind == "followers":
        base = base.filter(User.id.in_(select(Follow.user).where(Follow.target == uid)))
    else:
        base = base.filter(User.id.in_(select(Follow.target).where(Follow.user == uid)))
    return [
        dict(id=x.id, name=x.name, avatar=x.avatar)
        for x in base.order_by(User.id.desc()).offset(max(0, offset)).limit(20)
    ]


def personal_info(text):
    if re.search(
        r"[\w.+-]+@[\w.-]+\.\w+|(?:\d[\s().+-]*){10,}|https?://|www\.", text, re.I
    ):
        raise HTTPException(
            422,
            "Kişisel bilgileri, telefon numaralarını ve bağlantıları çıkardıktan sonra paylaş.",
        )


def company_key(name):
    return re.sub(r"[^\w]", "", name.lower().replace("ı", "i").replace("i̇", "i"))


class Complaint(BaseModel):
    reason: str = Field(min_length=3, max_length=1000)


@router.post("/complaints/{uid}")
def complain(uid: int, data: Complaint, db=DB, u=ME):
    if uid == u.id or not db.get(User, uid):
        raise HTTPException(400, "Geçersiz kullanıcı.")
    if db.query(Ticket).filter_by(user=u.id, target=uid, closed=False).first():
        raise HTTPException(409, "Açık bildirimin zaten var.")
    db.add(Ticket(user=u.id, target=uid, reason=data.reason))
    return True
