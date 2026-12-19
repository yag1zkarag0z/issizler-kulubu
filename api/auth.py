import base64
import hashlib
import os
import re
import secrets
from urllib.parse import urlencode

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.exc import IntegrityError

from . import mail, maintenance, protection
from .models import Preference, SessionInfo, SiteSettings, AppealPass
from .models import (
    Verified,
    Challenge,
    Suspension,
    DATA,
    HOSTED,
    PROD,
    Login,
    Session,
    User,
    now,
)

router = APIRouter()
DOMAIN = os.getenv("COGNITO_DOMAIN", "").rstrip("/")
ISSUER = os.getenv("COGNITO_ISSUER", "").rstrip("/")
CLIENT = os.getenv("COGNITO_CLIENT_ID", "")
BUCKET = os.getenv("S3_BUCKET")
ORIGIN = os.getenv("PUBLIC_URL", "http://127.0.0.1:3000").rstrip("/")
if HOSTED:
    # A preview must never redirect a login to the production domain.
    preview = os.getenv("VERCEL_ENV") == "preview"
    host = os.getenv("VERCEL_URL" if preview else "VERCEL_PROJECT_PRODUCTION_URL")
    if preview or not os.getenv("PUBLIC_URL"):
        ORIGIN = f"https://{host}" if host else ""
REDIRECT = ORIGIN + "/api/callback"
COGNITO = bool(DOMAIN and ISSUER and CLIENT)
hasher = PasswordHasher()
dummy = hasher.hash(secrets.token_hex(20))
if PROD and not ORIGIN.startswith("https://"):
    raise RuntimeError("Production requires an HTTPS origin")


def database():
    if HOSTED:
        maintenance.prepare_function()
    with Session() as db:
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise


DB = Depends(database)


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def suspended(db, u):
    row = db.get(Suspension, u.id)
    return row and row.until > now()


def session_user(request, db):
    cookie = request.cookies.get("ik_session")
    if not cookie:
        return None
    clock = now()
    u = (
        db.query(User)
        .join(Login, Login.user == User.id)
        .outerjoin(Suspension, Suspension.user == User.id)
        .filter(
            Login.digest == digest(cookie),
            Login.expires > clock,
            User.banned.is_(False),
            Suspension.until.is_(None) | (Suspension.until <= clock),
        )
        .one_or_none()
    )
    if u and clock - u.active > 120:
        u.active = clock
    return u


def current(request: Request, db=DB):
    u = session_user(request, db)
    if (
        u
        and not u.mod
        and request.method not in ("GET", "HEAD")
        and not request.url.path.startswith(
            (
                "/api/access/",
                "/api/account",
                "/api/sessions",
                "/api/settings",
                "/api/filters",
                "/api/report",
                "/api/complain",
            )
        )
        and db.get(SiteSettings, 1).maintenance
    ):
        raise HTTPException(503, "Bakım sürüyor. Şimdilik sadece okuyabilirsin.")
    return u


def registration_open(db):
    site = db.get(SiteSettings, 1)
    return site.registrations and not site.maintenance


def required(u=Depends(current)):
    if not u:
        raise HTTPException(401, "Lütfen giriş yap.")
    return u


ME = Depends(required)
OPTIONAL = Depends(current)


def moderator(u=ME):
    if not u.mod:
        raise HTTPException(403, "Bu işlem için moderatör yetkisi gerekiyor.")
    return u


def restricted_response(db, u, provider=False):
    # Proof is issued only after password or provider authentication. It never grants a session.
    from fastapi.responses import JSONResponse

    res = (
        RedirectResponse("/?itiraz")
        if provider
        else JSONResponse({"detail": "Bu hesap askıya alındı.", "appeal": True}, 403)
    )
    key = secrets.token_urlsafe(32)
    db.add(AppealPass(user=u.id, digest=digest(key), expires=now() + 900))
    res.set_cookie(
        "ik_appeal",
        key,
        httponly=True,
        secure=PROD,
        samesite="lax",
        max_age=900,
        path="/api/appeal",
    )
    return res


def login(db, u, response, request=None):
    if u.banned or suspended(db, u):
        raise HTTPException(403, "Bu hesap askıya alındı.")
    key = secrets.token_urlsafe(32)
    ttl = 86400 if COGNITO else 604800
    db.query(Login).filter(Login.expires <= now()).delete()
    db.add(Login(digest=digest(key), user=u.id, expires=now() + ttl))
    db.flush()
    ua = request.headers.get("user-agent", "") if request else ""
    platform = next(
        (
            name
            for name in ["Android", "iPhone", "iPad", "Windows", "Macintosh", "Linux"]
            if name in ua
        ),
        "Cihaz",
    )
    browser = next(
        (name for name in ["Edg", "Firefox", "Chrome", "Safari"] if name in ua),
        "Tarayıcı",
    )
    db.add(SessionInfo(digest=digest(key), device=platform + " · " + browser))
    response.set_cookie(
        "ik_session", key, httponly=True, samesite="lax", secure=PROD, max_age=ttl
    )
    db.commit()
    return {"id": u.id}


def valid_name(name):
    if not re.fullmatch(r"[a-z0-9_][a-z0-9_.]{2,23}", name) or name in (
        "anonim",
        "admin",
        "moderator",
    ):
        raise HTTPException(
            422,
            "Takma ad 3-24 karakter olmalı. Küçük Latin harfi, rakam, nokta ve alt çizgi kullan.",
        )
    return name


class Credentials(BaseModel):
    turnstile: str = Field(default="", max_length=2048)
    code: str = Field(default="", max_length=8)
    website: str = ""
    name: str = ""
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


@router.post("/auth/{mode}")
def auth(mode: str, data: Credentials, response: Response, request: Request, db=DB):
    if COGNITO:
        raise HTTPException(400, "Cognito girişini kullan.")
    if mode not in ("register", "login"):
        raise HTTPException(404)
    if data.website:
        raise HTTPException(422, "Kayıt isteği geçersiz.")
    protection.verify(data.turnstile, mode, ORIGIN)
    email = data.email.lower()
    user = db.query(User).filter_by(email=email).first()
    if mode == "register":
        if not registration_open(db):
            raise HTTPException(403, "Yeni üyelikler geçici olarak kapalı.")
        name = valid_name(data.name.lower().strip())
        if user or db.query(User).filter_by(name=name).first():
            raise HTTPException(409, "E-posta veya takma ad kullanımda.")
        if not data.code:
            mail.issue(db, email, "verify")
            return {"pending": True, "local": mail.LOCAL}
        mail.consume(db, email, "verify", data.code)
        user = User(
            name=name,
            avatar=str(secrets.randbelow(12) + 1),
            email=email,
            password=hasher.hash(data.password),
        )
        db.add(user)
        try:
            db.flush()
            db.add(Verified(user=user.id))
            db.add(Preference(user=user.id, welcome=True))
        except IntegrityError:
            raise HTTPException(409, "E-posta veya takma ad kullanımda.")
    elif mode == "login":
        try:
            hasher.verify((user and user.password) or dummy, data.password)
        except VerificationError:
            raise HTTPException(401, "E-posta veya şifre hatalı.")
        if not db.get(Verified, user.id) or (user.mod and PROD):
            if not data.code:
                mail.issue(db, email, "verify", priority=True)
                return {"pending": True, "local": mail.LOCAL}
            mail.consume(db, email, "verify", data.code)
            if not db.get(Verified, user.id):
                db.add(Verified(user=user.id))
    else:
        raise HTTPException(404)
    if user.banned or suspended(db, user):
        return restricted_response(db, user)
    return login(db, user, response, request)


class Address(BaseModel):
    turnstile: str = Field(default="", max_length=2048)
    email: EmailStr
    website: str = ""


class Reset(Address):
    code: str = Field(pattern=r"^[0-9]{8}$")
    password: str = Field(min_length=8, max_length=128)


class ChangePassword(BaseModel):
    current: str = Field(max_length=128)
    password: str = Field(min_length=8, max_length=128)


@router.post("/access/forgot")
def forgot(data: Address, db=DB):
    if COGNITO or data.website:
        raise HTTPException(400, "Geçersiz istek.")
    protection.verify(data.turnstile, "forgot", ORIGIN)
    if not mail.configured():
        raise HTTPException(503, "E-posta servisi yapılandırılmamış.")
    email = data.email.lower()
    user = db.query(User).filter_by(email=email).first()
    if user and user.password:
        mail.issue(db, email, "reset", priority=True)
    return {"pending": True, "local": mail.LOCAL}


def replace_password(db, user, password):
    user.password = hasher.hash(password)
    db.query(AppealPass).filter_by(user=user.id).delete()
    db.query(Login).filter_by(user=user.id).delete()
    db.query(Challenge).filter_by(email=user.email).delete()


@router.post("/access/reset")
def reset(data: Reset, db=DB):
    if COGNITO or data.website:
        raise HTTPException(400, "Geçersiz istek.")
    email = data.email.lower()
    protection.verify(data.turnstile, "forgot", ORIGIN)
    mail.consume(db, email, "reset", data.code)
    user = db.query(User).filter_by(email=email).first()
    if not user or not user.password:
        raise HTTPException(400, "Kod geçersiz.")
    replace_password(db, user, data.password)
    if not db.get(Verified, user.id):
        db.add(Verified(user=user.id))
    return True


@router.post("/access/change")
def change_password(
    data: ChangePassword, response: Response, request: Request, db=DB, u=ME
):
    if not u.password or COGNITO:
        raise HTTPException(400, "Harici hesabını kullan.")
    try:
        hasher.verify(u.password, data.current)
    except VerificationError:
        raise HTTPException(400, "Mevcut şifre hatalı.")
    replace_password(db, u, data.password)
    return login(db, u, response, request)


@router.get("/oauth")
def oauth(google: bool = False):
    if not COGNITO:
        raise HTTPException(503, "Cognito bağlı değil.")
    state, verifier = secrets.token_urlsafe(32), secrets.token_urlsafe(48)
    params = dict(
        response_type="code",
        client_id=CLIENT,
        scope="openid email profile",
        redirect_uri=REDIRECT,
        state=state,
        code_challenge_method="S256",
        code_challenge=base64.urlsafe_b64encode(
            hashlib.sha256(verifier.encode()).digest()
        )
        .decode()
        .rstrip("="),
    )
    if google:
        params["identity_provider"] = "Google"
    res = RedirectResponse(DOMAIN + "/oauth2/authorize?" + urlencode(params))
    res.set_cookie(
        "ik_flow",
        state + "." + verifier,
        httponly=True,
        secure=PROD,
        samesite="lax",
        max_age=600,
    )
    return res


@router.get("/callback")
def callback(request: Request, code: str, state: str, db=DB):
    saved, _, verifier = request.cookies.get("ik_flow", "").partition(".")
    if not COGNITO or not verifier or not secrets.compare_digest(saved, state):
        raise HTTPException(400, "Geçersiz oturum.")
    import httpx
    import jwt

    try:
        tokens = (
            httpx.post(
                DOMAIN + "/oauth2/token",
                data=dict(
                    grant_type="authorization_code",
                    client_id=CLIENT,
                    code=code,
                    redirect_uri=REDIRECT,
                    code_verifier=verifier,
                ),
            )
            .raise_for_status()
            .json()
        )
        token = tokens["id_token"]
        key = jwt.PyJWKClient(
            ISSUER + "/.well-known/jwks.json"
        ).get_signing_key_from_jwt(token)
        claims = jwt.decode(
            token,
            key.key,
            algorithms=["RS256"],
            issuer=ISSUER,
            audience=CLIENT,
            options={"require": ["sub", "exp", "email"]},
        )
        if claims.get("token_use") != "id" or claims.get("email_verified") is not True:
            raise ValueError()
    except (ValueError, KeyError, httpx.HTTPError, jwt.PyJWTError):
        raise HTTPException(
            401, "Giriş doğrulanamadı. E-posta doğrulamasını kontrol et."
        )
    u = db.query(User).filter_by(subject=claims["sub"]).first()
    if not u:
        if not registration_open(db):
            return RedirectResponse("/?login=closed")
        email = claims["email"].lower()
        if db.query(User).filter_by(email=email).first():
            raise HTTPException(409, "Hesabını oluşturduğun giriş yöntemini kullan.")
        u = User(email=email, subject=claims["sub"], name="uye_" + secrets.token_hex(5))
        db.add(u)
        db.flush()
        db.add(Preference(user=u.id, welcome=True))
    if u.banned or suspended(db, u):
        return restricted_response(db, u, True)
    res = RedirectResponse(ORIGIN)
    res.delete_cookie("ik_flow")
    login(db, u, res, request)
    return res


@router.post("/logout")
def logout(request: Request, response: Response, db=DB):
    db.query(Login).filter_by(
        digest=digest(request.cookies.get("ik_session", ""))
    ).delete()
    response.delete_cookie("ik_session")
    response.delete_cookie("ik_appeal", path="/api/appeal")
    return {
        "redirect": DOMAIN
        + "/logout?"
        + urlencode(dict(client_id=CLIENT, logout_uri=ORIGIN + "/"))
        if COGNITO
        else None
    }


class Profile(BaseModel):
    avatar: str = Field(default="1", pattern=r"^([1-9]|1[0-2])$")
    name: str
    bio: str = Field(max_length=400)
    job: str = Field(max_length=80)
    sector: str = Field(max_length=60)
    level: str = Field(max_length=40)
    seeking: str = Field(max_length=40)


@router.put("/profile")
def profile(data: Profile, db=DB, u=ME):
    data.name = valid_name(data.name.strip().lower())
    if db.query(User).filter(User.name == data.name, User.id != u.id).first():
        raise HTTPException(409, "Bu takma ad kullanımda.")
    for k, v in data.model_dump().items():
        setattr(u, k, v.strip())
    db.commit()
    return True


def s3():
    import boto3

    return boto3.client("s3")


def remove_image(key):
    if key.endswith(".webp"):
        if BUCKET:
            s3().delete_object(Bucket=BUCKET, Key="avatars/" + key)
        else:
            (DATA / key).unlink(missing_ok=True)


@router.delete("/account")
def remove_account(response: Response, db=DB, u=ME):
    if u.subject:
        import boto3

        boto3.client("cognito-idp").admin_delete_user(
            UserPoolId=ISSUER.split("/")[-1], Username=u.subject
        )
    db.query(Challenge).filter(
        (Challenge.email == u.email) | (Challenge.purpose == f"e{u.id}")
    ).delete()
    from .membership import erase_post
    from .models import Post

    for item in db.query(Post).filter_by(user=u.id).order_by(Post.id.desc()).all():
        erase_post(db, item)
    remove_image(u.avatar)
    protection.clear_post_slots(db, u.id)
    db.delete(u)
    response.delete_cookie("ik_session")
    response.delete_cookie("ik_appeal", path="/api/appeal")
    return True
