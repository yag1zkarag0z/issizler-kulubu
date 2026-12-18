from datetime import date, datetime, timezone, timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select, or_, and_

from .models import (
    Career,
    Filter,
    Follow,
    Login,
    User,
    Post,
    Report,
    Suspension,
    ModEvent,
    now,
)
from .auth import DB, ME, moderator, digest, suspended
from .models import Appeal, AppealPass, SiteSettings
from .models import Ticket, Note, Removal

router = APIRouter()
MOD = Depends(moderator)


def excluded(u, blocks_only=False):
    if not u:
        return []
    outgoing = select(Filter.target).where(Filter.user == u.id)
    if blocks_only:
        outgoing = outgoing.where(Filter.mode == "block")
    return outgoing.union_all(
        select(Filter.user).where(Filter.target == u.id, Filter.mode == "block")
    )


def blocked(db, a, b):
    return (
        a != b
        and db.query(Filter)
        .filter(
            Filter.mode == "block",
            or_(
                and_(Filter.user == a, Filter.target == b),
                and_(Filter.user == b, Filter.target == a),
            ),
        )
        .first()
        is not None
    )


def ignore_sender(db, recipient, sender):
    if blocked(db, recipient, sender):
        return True
    return db.get(Filter, (recipient, sender)) is not None


@router.get("/filters")
def filters(db=DB, u=ME):
    return [
        dict(id=x.id, name=x.name, avatar=x.avatar, mode=f.mode)
        for f, x in db.query(Filter, User)
        .join(User, User.id == Filter.target)
        .filter(Filter.user == u.id)
        .order_by(User.name)
    ]


@router.put("/filters/{uid}")
def change_filter(uid: int, mode: Literal["mute", "block", "clear"], db=DB, u=ME):
    if uid == u.id or not db.get(User, uid):
        raise HTTPException(400, "Geçersiz kullanıcı.")
    old = db.get(Filter, (u.id, uid))
    if mode == "clear":
        if old:
            db.delete(old)
        return True
    if mode == "block":
        db.query(Follow).filter(
            or_(
                and_(Follow.user == u.id, Follow.target == uid),
                and_(Follow.user == uid, Follow.target == u.id),
            )
        ).delete()
    if old:
        old.mode = mode
    else:
        db.add(Filter(user=u.id, target=uid, mode=mode))
    return True


def today():
    return datetime.now(timezone(timedelta(hours=3))).date()


def career_info(c, private=False):
    if not c:
        return {}
    duration = (
        (date.fromisoformat(c.found) if c.found else today())
        - date.fromisoformat(c.start)
        if c.start
        else None
    )
    days = duration.days if duration is not None else None
    badges = []
    if c.graduate:
        badges.append("Yeni mezun")
    if days is not None and days >= 100:
        badges.append("100 gün")
    if c.interviews >= 10:
        badges.append("Mülakat gazisi")
    if c.found and not c.working_on_entry:
        badges.append("İş buldum")
    result = dict(
        stage=c.stage or "",
        days=days,
        employed=bool(c.found),
        workingOnEntry=bool(c.working_on_entry),
        badges=badges,
    )
    if private:
        result.update(start=c.start, graduate=c.graduate, interviews=c.interviews)
    return result


class Status(BaseModel):
    stage: Literal["", "interview", "freelance"] = ""
    start: date | None = None
    graduate: bool = False
    interviews: int = Field(default=0, ge=0, le=10000)


@router.put("/career")
def save_status(data: Status, db=DB, u=ME):
    c = db.get(Career, u.id) or Career(user=u.id)
    if data.start and not date(1950, 1, 1) <= data.start <= today():
        raise HTTPException(422, "Başlangıç tarihi geçersiz.")
    if c.found and data.start and data.start.isoformat() > c.found:
        raise HTTPException(422, "Önce yeniden iş aramaya başla.")
    c.start = data.start.isoformat() if data.start else None
    c.stage = "" if c.found else data.stage
    c.graduate = data.graduate
    c.interviews = data.interviews
    u.seeking = ""
    db.add(c)
    return career_info(c, True)


@router.post("/career/{status}")
def job_status(status: Literal["found", "restart"], db=DB, u=ME):
    c = db.get(Career, u.id) or Career(user=u.id, interviews=0)
    c.stage = ""
    if status == "found":
        c.found = c.found or today().isoformat()
    elif c.found:
        c.found = None
        c.working_on_entry = False
        c.start = today().isoformat()
        c.interviews = 0
    else:
        raise HTTPException(409, "Zaten iş arıyorsun.")
    u.seeking = ""
    db.add(c)
    return career_info(c, True)


def log(db, actor, target, action, reason):
    db.add(ModEvent(actor=actor.id, target=target, action=action, reason=reason[:250]))


@router.get("/admin")
def admin(q: str = "", page: int = 0, db=DB, u=MOD):
    page = max(0, page)
    query = db.query(User, Suspension).outerjoin(Suspension, Suspension.user == User.id)
    if q.strip():
        query = query.filter(
            User.name.contains(q.strip().lower().lstrip("@")[:24], autoescape=True)
        )
    members = [
        dict(
            id=x.id,
            name=x.name,
            avatar=x.avatar,
            mod=x.mod,
            role=x.role,
            banned=x.banned,
            until=s.until if s and s.until > now() else None,
        )
        for x, s in query.order_by(
            User.banned.desc(),
            (Suspension.until > now()).desc().nullslast(),
            User.id.desc(),
        )
        .offset(40 * page)
        .limit(40)
    ]
    history = db.query(ModEvent)
    tickets = (
        db.query(Ticket, User.name)
        .join(User, User.id == Ticket.target)
        .filter(Ticket.closed == False)
    )
    removed = (
        db.query(Post)
        .join(Removal, Removal.post == Post.id)
        .filter(Removal.origin == Post.id, Post.user != None, Post.hidden == True)
    )
    if q.strip():
        term = q.strip()[:80]
        ids = select(User.id).where(
            User.name.contains(term.lower().lstrip("@"), autoescape=True)
        )
        history = history.filter(
            or_(
                ModEvent.target.in_(ids),
                ModEvent.actor.in_(ids),
                ModEvent.action.contains(term, autoescape=True),
                ModEvent.reason.contains(term, autoescape=True),
            )
        )
        tickets = tickets.filter(
            or_(Ticket.target.in_(ids), Ticket.reason.contains(term, autoescape=True))
        )
        removed = removed.filter(
            or_(
                Post.title.contains(term, autoescape=True),
                Post.body.contains(term, autoescape=True),
            )
        )
    events = history.order_by(ModEvent.id.desc()).offset(50 * page).limit(50).all()
    names = dict(
        db.query(User.id, User.name)
        .filter(User.id.in_({i for e in events for i in (e.actor, e.target)}))
        .all()
    )
    appeals = []
    if u.role in ("admin", "founder"):
        query = (
            db.query(Appeal, User)
            .join(User, User.id == Appeal.user)
            .outerjoin(Suspension, Suspension.user == User.id)
            .filter(
                Appeal.denial.is_(None),
                or_(User.banned.is_(True), Suspension.until > now()),
            )
        )
        if q.strip():
            query = query.filter(
                or_(
                    Appeal.user.in_(ids), Appeal.message.contains(term, autoescape=True)
                )
            )
        appeals = [
            dict(
                id=a.id,
                name=member.name,
                message=a.message,
                created=a.created,
                permanent=member.banned,
            )
            for a, member in query.order_by(Appeal.id).offset(page * 20).limit(20)
        ]
    site = db.get(SiteSettings, 1)
    return dict(
        appeals=appeals,
        settings=dict(**site.public(), registrationSetting=site.registrations),
        members=members,
        tickets=[
            dict(id=r.id, name=name, target=r.target, reason=r.reason)
            for r, name in tickets.order_by(Ticket.id.desc())
            .offset(page * 20)
            .limit(20)
        ],
        removed=[
            dict(id=p.id, body=p.body[:500], title=p.title)
            for p in removed.order_by(Removal.created.desc(), Post.id.desc())
            .offset(20 * page)
            .limit(20)
        ],
        users=db.query(User).count(),
        posts=db.query(Post)
        .filter_by(hidden=False, parent=None)
        .filter(Post.user != None)
        .count(),
        reports=db.query(Ticket).filter_by(closed=False).count()
        + db.query(Report)
        .join(Post, Post.id == Report.post)
        .filter(Report.closed == False, Post.hidden == False)
        .count(),
        history=[
            dict(
                actor=names.get(e.actor, "Terminal"),
                target=names[e.target],
                action=e.action,
                reason=e.reason,
                created=e.created,
            )
            for e in events
        ],
    )


class Decision(BaseModel):
    days: Literal[-1, 0, 1, 7, 30]
    reason: str = Field(min_length=3, max_length=250)


@router.post("/admin/{uid}")
def restrict(uid: int, data: Decision, db=DB, u=MOD):
    target = db.query(User).filter_by(id=uid).with_for_update().first()
    if u.role == "moderator" and (data.days == -1 or (target and target.banned)):
        raise HTTPException(
            403, "Kalıcı uzaklaştırmayı yalnızca admin veya kurucu yönetebilir."
        )
    if not target or target.mod or len(data.reason.strip()) < 3:
        raise HTTPException(400, "Kullanıcıyı ve gerekçeyi kontrol et.")
    row = db.get(Suspension, uid)
    clear_appeal(db, uid)
    target.banned = data.days == -1
    if data.days > 0:
        row = row or Suspension(user=uid)
        row.until = now() + 86400 * data.days
        db.add(row)
    elif row:
        db.delete(row)
    if data.days != 0:
        db.query(Login).filter_by(user=uid).delete()
    action = {0: "Erişim açıldı", -1: "Kalıcı uzaklaştırma"}.get(
        data.days, f"{data.days} gün uzaklaştırma"
    )
    log(db, u, uid, action, data.reason.strip())
    return True


@router.post("/tickets/{tid}")
def resolve(tid: int, action: Literal["dismiss", "warn", "week"], db=DB, u=MOD):
    t = db.get(Ticket, tid)
    if not t or t.closed:
        raise HTTPException(404, "Şikâyet kapandı.")
    if action == "week":
        restrict(t.target, Decision(days=7, reason=t.reason[:250]), db, u)
    else:
        log(
            db,
            u,
            t.target,
            "Üye uyarıldı" if action == "warn" else "Kullanıcı bildirimi reddedildi",
            t.reason,
        )
    if action == "warn":
        db.add(
            Note(
                user=t.target,
                sender=u.id,
                text="Moderatör uyarısı · Lütfen topluluk kurallarını gözden geçir.",
            )
        )
    db.add(
        Note(
            user=t.user,
            sender=u.id,
            text="Kullanıcı bildirimin incelendi. "
            + ("İhlal bulunamadı." if action == "dismiss" else "İşlem yapıldı."),
        )
    )
    t.closed = True
    return True


def clear_appeal(db, uid):
    db.query(AppealPass).filter_by(user=uid).delete()
    db.query(Appeal).filter_by(user=uid).delete()


class RoleChange(BaseModel):
    role: Literal["member", "moderator", "admin"]
    reason: str = Field(min_length=3, max_length=250)


@router.put("/admin/roles/{uid}")
def change_role(uid: int, data: RoleChange, db=DB, u=MOD):
    from .mod import set_role

    if u.role != "founder" or uid == u.id:
        raise HTTPException(
            403, "Yalnızca kurucu diğer üyelerin rollerini yönetebilir."
        )
    target = db.query(User).filter_by(id=uid).with_for_update().first()
    if not target or target.role == "founder" or len(data.reason.strip()) < 3:
        raise HTTPException(400, "Üyeyi ve gerekçeyi kontrol et.")
    old = target.role
    if old == data.role:
        raise HTTPException(409, "Bu rol zaten tanımlı.")
    try:
        set_role(
            db,
            target.name,
            data.role != "member",
            target.email,
            data.role if data.role != "member" else "moderator",
        )
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from None
    labels = dict(member="Üye", moderator="Moderatör", admin="Admin")
    log(db, u, uid, labels[old] + " → " + labels[data.role], data.reason.strip())
    return True


class SiteChange(BaseModel):
    announcement: str = Field(max_length=500)
    registrations: bool
    maintenance: bool
    version: int


@router.put("/admin/settings")
def settings_update(data: SiteChange, db=DB, u=MOD):
    if u.role not in ("founder", "admin"):
        raise HTTPException(403, "Site ayarları için yetkin yok.")
    site = db.query(SiteSettings).filter_by(id=1).with_for_update().one()
    if site.version != data.version:
        raise HTTPException(409, "Ayarlar değişti. Paneli yeniden aç.")
    if u.role != "founder" and (
        site.maintenance != data.maintenance or site.registrations != data.registrations
    ):
        raise HTTPException(
            403, "Bakım ve kayıt ayarlarını yalnızca kurucu değiştirebilir."
        )
    if site.maintenance != data.maintenance:
        log(db, u, u.id, "Bakım modu", "Açıldı" if data.maintenance else "Kapatıldı")
    if site.registrations != data.registrations:
        log(
            db,
            u,
            u.id,
            "Yeni üyelikler",
            "Açıldı" if data.registrations else "Kapatıldı",
        )
    if site.announcement != data.announcement.strip():
        log(db, u, u.id, "Duyuru", data.announcement.strip() or "Kaldırıldı")
    site.announcement = data.announcement.strip()
    site.maintenance = data.maintenance
    site.registrations = data.registrations
    site.version += 1
    return True


def appeal_user(request, db):
    proof = db.get(AppealPass, digest(request.cookies.get("ik_appeal", "")))
    if proof and proof.expires > now():
        user = db.query(User).filter_by(id=proof.user).with_for_update().first()
        if user and (user.banned or suspended(db, user)):
            return user
    raise HTTPException(403, "İtiraz için hesabına tekrar giriş yap.")


@router.get("/appeal")
def appeal_status(request: Request, db=DB):
    user = appeal_user(request, db)
    item = db.query(Appeal).filter_by(user=user.id).first()
    return dict(
        until=None if user.banned else db.get(Suspension, user.id).until,
        sent=bool(item),
        denial=item.denial if item else None,
    )


class AppealInput(BaseModel):
    message: str = Field(min_length=10, max_length=1000)


@router.post("/appeal")
def submit_appeal(request: Request, data: AppealInput, db=DB):
    from sqlalchemy.exc import IntegrityError

    user = appeal_user(request, db)
    if len(data.message.strip()) < 10:
        raise HTTPException(422, "En az 10 karakterlik bir açıklama yaz.")
    db.add(Appeal(user=user.id, message=data.message.strip()))
    try:
        db.flush()
    except IntegrityError:
        raise HTTPException(409, "Bu uzaklaştırmaya zaten itiraz ettin.") from None
    return True


class Resolution(BaseModel):
    accept: bool
    reason: str = Field(min_length=3, max_length=250)


@router.post("/admin/appeals/{aid}")
def resolve_appeal(aid: int, data: Resolution, db=DB, u=MOD):
    if u.role not in ("admin", "founder"):
        raise HTTPException(403, "İtirazları yalnızca admin veya kurucu inceleyebilir.")
    item = db.get(Appeal, aid)
    if not item or item.denial or len(data.reason.strip()) < 3:
        raise HTTPException(409, "Başvuru ve gerekçeyi kontrol et.")
    uid = item.user
    target = db.query(User).filter_by(id=uid).with_for_update().first()
    if (
        not target
        or not (target.banned or suspended(db, target))
        or not db.query(Appeal).filter_by(id=aid, denial=None).first()
    ):
        raise HTTPException(409, "Bu başvuru artık açık değil.")
    log(
        db,
        u,
        uid,
        "İtiraz kabul edildi" if data.accept else "İtiraz reddedildi",
        data.reason.strip(),
    )
    if data.accept:
        target.banned = False
        db.query(Suspension).filter_by(user=uid).delete()
        clear_appeal(db, uid)
        db.add(
            Note(
                user=uid,
                sender=u.id,
                text="İtirazın kabul edildi. " + data.reason.strip(),
            )
        )
    else:
        item.denial = data.reason.strip()
    return True
