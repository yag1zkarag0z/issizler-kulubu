"""One-time email challenges. Local previews never enter an HTTP response."""

import hashlib
import httpx
import os
import secrets
import smtplib
import time
import ssl
from email.message import EmailMessage

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

from .models import DATA, PROD, Challenge, MailBudget, now

HOST = os.getenv("SMTP_HOST", "")
SENDER = os.getenv("SMTP_FROM", "")
RESEND_KEY = os.getenv("RESEND_API_KEY", "").strip()
PREVIEW = os.getenv("VERCEL_ENV") == "preview"
LOCAL = not HOST and not RESEND_KEY and not PROD
DAILY_LIMIT = int(os.getenv("SMTP_DAILY_LIMIT", "80"))


def configured():
    return not PREVIEW and bool(LOCAL or (SENDER and (HOST or RESEND_KEY)))


def mailbox(email, purpose):
    key = hashlib.sha256(email.encode()).hexdigest()
    return DATA / "mailbox" / f"{purpose}-{key}.txt"


def deliver(email, purpose, code):
    if LOCAL:
        path = mailbox(email, purpose)
        path.parent.mkdir(exist_ok=True, mode=0o700)
        path.write_text(code, encoding="utf8")
        return
    if not configured():
        raise HTTPException(503, "E-posta servisi yapılandırılmamış.")
    title = "Şifre sıfırlama" if purpose == "reset" else "E-posta doğrulama"
    msg = EmailMessage()
    msg["From"] = SENDER
    msg["To"] = email
    msg["Subject"] = f"İşsizler Kulübü · {title}"
    msg.set_content(
        f"{title} kodun {code}. Kod 10 dakika geçerli. Kodu kimseyle paylaşma. Bu isteği sen yapmadıysan mesajı yok say."
    )
    if RESEND_KEY:
        httpx.post(
            "https://api.resend.com/emails",
            headers={"Authorization": "Bearer " + RESEND_KEY},
            json={
                "from": SENDER,
                "to": [email],
                "subject": str(msg["Subject"]),
                "text": msg.get_content(),
            },
            timeout=8,
        ).raise_for_status()
        return
    port = int(os.getenv("SMTP_PORT", "587"))
    ctx = ssl.create_default_context()
    with (
        smtplib.SMTP_SSL(HOST, port, timeout=8, context=ctx)
        if port == 465
        else smtplib.SMTP(HOST, port, timeout=8)
    ) as smtp:
        if port != 465:
            smtp.starttls(context=ctx)
        if os.getenv("SMTP_USER"):
            smtp.login(os.environ["SMTP_USER"], os.getenv("SMTP_PASSWORD", ""))
        smtp.send_message(msg)


def key(email, purpose, code):
    return hashlib.pbkdf2_hmac(
        "sha256", code.encode(), f"{purpose}|{email}".encode(), 100000
    ).hex()


def reserve_mail(db, clock, priority=False):
    # Leave the last eighth for password recovery and login challenges.
    ceiling = DAILY_LIMIT if priority else DAILY_LIMIT - DAILY_LIMIT // 8
    day = (clock + 10800) // 86400
    db.query(MailBudget).filter(MailBudget.day < day).delete()
    if not db.get(MailBudget, day):
        try:
            with db.begin_nested():
                db.add(MailBudget(day=day, attempts=0))
                db.flush()
        except IntegrityError:
            pass
    if (
        not db.query(MailBudget)
        .filter(MailBudget.day == day, MailBudget.attempts < ceiling)
        .update({MailBudget.attempts: MailBudget.attempts + 1})
    ):
        raise HTTPException(429, "Günlük e-posta sınırına ulaşıldı. Yarın tekrar dene.")


def issue(db, email, purpose, *, priority=False):
    if not configured():
        raise HTTPException(503, "E-posta gönderimi henüz etkin değil.")
    clock = now()
    q = db.query(Challenge).filter_by(email=email, purpose=purpose)
    db.query(Challenge).filter(Challenge.created <= clock - 600).delete()
    if q.filter(Challenge.created > clock - 60).first():
        db.commit()
        return
    if LOCAL:
        folder = DATA / "mailbox"
        for path in folder.glob("*.txt"):
            if (
                path.name.startswith(("reset-", "verify-"))
                and len(path.stem.split("-")[-1]) == 64
                and path.exists()
                and path.stat().st_mtime < time.time() - 600
            ):
                path.unlink(missing_ok=True)
    else:
        reserve_mail(db, clock, priority)
    q.delete()
    code = f"{secrets.randbelow(100000000):08d}"
    hashed = key(email, purpose, code)
    db.add(Challenge(email=email, purpose=purpose, key=hashed))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        return
    try:
        deliver(email, purpose, code)
    except (OSError, ValueError, smtplib.SMTPException, HTTPException, httpx.HTTPError):
        q.filter_by(key=hashed).delete()
        db.commit()
        raise HTTPException(
            503, "Kod gönderilemedi. E-posta ayarlarını kontrol et."
        ) from None


def consume(db, email, purpose, code):
    q = db.query(Challenge).filter_by(email=email, purpose=purpose)
    active = q.filter(Challenge.created > now() - 600, Challenge.attempts < 5)
    if not active.filter_by(key=key(email, purpose, code)).delete():
        active.update({Challenge.attempts: Challenge.attempts + 1})
        db.commit()
        raise HTTPException(
            400, "Kod hatalı veya süresi dolmuş. Gerekirse yeni bir kod iste."
        )
    if LOCAL:
        mailbox(email, purpose).unlink(missing_ok=True)
