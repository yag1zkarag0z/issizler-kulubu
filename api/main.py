from pathlib import Path
import asyncio
import html
from contextlib import suppress
from fastapi.responses import HTMLResponse, PlainTextResponse, Response
from . import maintenance, daily, protection, mail
from fastapi.staticfiles import StaticFiles
import os
import re
from collections import Counter
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.exc import IntegrityError
from sqlalchemy import and_, func, or_, select

from . import trends as trending
from .community import (
    clear_appeal,
    router as club_router,
    excluded,
    blocked,
    ignore_sender,
    career_info,
    log,
)
from .models import SiteSettings, Career, Filter, Board, PostDetail, Preference, Removal
from .membership import (
    router as member_router,
    GOOGLE,
    erase_post,
    personal_info,
    company_key,
)
from sqlalchemy import case, literal
from fastapi.middleware.gzip import GZipMiddleware
from typing import Literal
from .auth import COGNITO, DB, ME, OPTIONAL, ORIGIN, moderator, router
from .extras import router as extras_router
from .models import (
    DEMO,
    HOSTED,
    PROD,
    Ballot,
    Follow,
    Login,
    Note,
    Post,
    Reaction,
    PostPoll,
    PostBallot,
    Report,
    User,
    now,
)
from .seed import seed, seed_diary


@asynccontextmanager
async def lifespan(app):
    if HOSTED:
        # Cloud functions initialize on first DB use, even without an ASGI lifespan.
        yield
        return
    maintenance.migrate()
    if DEMO:
        seed()
        seed_diary()
    task = (
        asyncio.create_task(maintenance.schedule())
        if os.getenv("ENVIRONMENT") != "test"
        else None
    )
    try:
        yield
    finally:
        if task:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task


app = FastAPI(
    title="İşsizler Kulübü", lifespan=lifespan, docs_url=None if PROD else "/docs"
)
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.include_router(member_router, prefix="/api")
app.include_router(club_router, prefix="/api")
app.include_router(router, prefix="/api")
app.include_router(extras_router, prefix="/api")
limits = Counter()

minute = 0


@app.middleware("http")
async def guard(req: Request, call_next):
    global minute
    if req.method not in ("GET", "HEAD"):
        if (
            req.headers.get("transfer-encoding")
            or not req.headers.get("content-length", "0").isdigit()
        ):
            return JSONResponse({"detail": "İstek boyutu geçersiz."}, 413)
        origin = req.headers.get("origin")
        if (PROD or origin) and origin not in (
            [ORIGIN]
            if PROD
            else [ORIGIN, "http://localhost:3000", "http://127.0.0.1:3000"]
        ):
            return JSONResponse({"detail": "İstek kaynağı doğrulanamadı."}, 403)
        path = req.url.path
        if int(req.headers.get("content-length", "0")) > 100000:
            return JSONResponse({"detail": "İstek çok büyük."}, 413)
        group = "auth" if path.startswith(("/api/auth", "/api/access")) else "write"
        tick = now() // 60
        addr = protection.client_address(req)
        key = (tick, addr, group)
        if tick != minute:
            limits.clear()
            minute = tick
        limits[key] += 1
        count = limits[key]
        cap = {"auth": 15, "write": 90}[group]
        if PROD and count <= cap:
            count = await asyncio.to_thread(protection.increment, addr, group, tick)
        if count > cap:
            return JSONResponse(
                {"detail": "Çok sık işlem yaptın. Bir dakika sonra tekrar dene."}, 429
            )
    response = await call_next(req)
    if req.url.path.startswith("/_next/static/"):
        response.headers["Cache-Control"] = "public,max-age=31536000,immutable"
    elif req.url.path.startswith("/avatars/"):
        response.headers["Cache-Control"] = "public,max-age=86400"
    if req.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "private, no-store"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "same-origin"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    return response


class Input(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


def need(item):
    if item is None:
        raise HTTPException(404, "Kayıt bulunamadı.")
    return item


def person(u, pref=None):
    if not u:
        return None
    data = {
        k: getattr(u, k)
        for k in (
            "id",
            "name",
            "avatar",
            "bio",
            "sector",
            "job",
            "seeking",
            "level",
            "mod",
        )
    }

    data["role"] = u.role
    if pref and not pref.details:
        for k in ("bio", "sector", "job", "level"):
            data[k] = ""
    if pref and not pref.career:
        data["seeking"] = ""
    return data


def alert(db, u, target, text, post=None, dm=False, kind="mentions"):
    prefs = db.get(Preference, target) if target else None
    if not target or (prefs and not getattr(prefs, kind)):
        return
    if target != u.id and not ignore_sender(db, target, u.id):
        db.add(Note(user=target, sender=u.id, text=text, post=post, dm=dm))


def visible(db, pid, u=None):
    p = need(db.query(Post).filter_by(id=pid, hidden=False).first())
    if u and not p.anon and blocked(db, u.id, p.user):
        raise HTTPException(404, "Kayıt bulunamadı.")
    if u and p.root:
        root = db.get(Post, p.root)
        if not root or root.hidden or (not root.anon and blocked(db, u.id, root.user)):
            raise HTTPException(404, "Kayıt bulunamadı.")
    return p


def post_polls(db, ids, u):
    if not ids:
        return {}
    polls = {
        row.post: dict(options=row.options, counts=[0] * len(row.options), choice=None)
        for row in db.query(PostPoll).filter(PostPoll.post.in_(ids))
    }
    if not polls:
        return {}
    for pid, choice, count in (
        db.query(PostBallot.post, PostBallot.choice, func.count())
        .filter(PostBallot.post.in_(polls.keys()))
        .group_by(PostBallot.post, PostBallot.choice)
    ):
        polls[pid]["counts"][choice] = count
    if u:
        for row in db.query(PostBallot).filter(
            PostBallot.post.in_(polls.keys()), PostBallot.user == u.id
        ):
            polls[row.post]["choice"] = row.choice
    return polls


@app.post("/api/posts/{pid}/poll")
def vote_post_poll(pid: int, choice: int, db=DB, u=ME):
    visible(db, pid, u)
    poll = need(db.get(PostPoll, pid))
    meta = db.get(PostDetail, pid)
    if meta and meta.deadline and meta.deadline <= now():
        raise HTTPException(409, "Anket sona erdi.")
    if choice not in range(len(poll.options)):
        raise HTTPException(422, "Geçersiz seçenek.")
    db.add(PostBallot(post=pid, user=u.id, choice=choice))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Bu ankette zaten oy kullandın.")
    result = post_polls(db, [pid], u)[pid]
    if meta and meta.deadline:
        result["deadline"] = meta.deadline
    return result


def render(db, posts, u):
    if not posts:
        return []
    ids = [p.id for p in posts]
    authors = {
        x.id: {**person(x, pref), **(career_info(c) if not pref or pref.career else {})}
        for x, c, pref in db.query(User, Career, Preference)
        .outerjoin(Preference, Preference.user == User.id)
        .outerjoin(Career, Career.user == User.id)
        .filter(User.id.in_({p.user for p in posts if not p.anon}))
    }
    details = {m.post: m for m in db.query(PostDetail).filter(PostDetail.post.in_(ids))}
    boards = {
        b.post: dict(kind=b.kind, rating=b.rating)
        for b in db.query(Board).filter(Board.post.in_(ids))
    }
    reactions = (
        {
            r.post: r
            for r in db.query(Reaction).filter(
                Reaction.user == u.id, Reaction.post.in_(ids)
            )
        }
        if u
        else {}
    )
    scores = dict(
        db.query(Reaction.post, func.sum(Reaction.vote))
        .filter(Reaction.post.in_(ids))
        .group_by(Reaction.post)
        .all()
    )
    counts = dict(
        db.query(Post.root, func.count())
        .filter(
            Post.root.in_(ids),
            Post.hidden == False,
            or_(Post.anon == True, Post.user.not_in(excluded(u))),
        )
        .group_by(Post.root)
        .all()
    )
    polls = post_polls(db, [p.id for p in posts if p.parent is None], u)
    result = []
    for p in posts:
        r = reactions.get(p.id)
        meta = details.get(p.id)
        if meta and meta.deadline and p.id in polls:
            polls[p.id]["deadline"] = meta.deadline
        result.append(
            dict(
                id=p.id,
                edited=meta.edited if meta else None,
                deleted=p.user is None,
                created=p.created,
                user=None if p.anon else authors[p.user],
                mine=bool(u and p.user == u.id),
                title=p.title,
                body=p.body,
                category=p.category,
                parent=p.parent,
                root=p.root,
                count=counts.get(p.id, 0),
                score=p.base_score + scores.get(p.id, 0),
                vote=r.vote if r else 0,
                saved=r.saved if r else False,
                **({"board": boards[p.id]} if p.id in boards else {}),
                **({"poll": polls[p.id]} if p.id in polls else {}),
            )
        )
    return result


POLLS = [
    ["Bu hafta kaç işe başvurdun?", "Henüz başvurmadım", "1–5", "6–10", "10’dan fazla"],
    [
        "En çok nereden iş arıyorsun?",
        "İlan siteleri",
        "Sosyal medya",
        "Şirket siteleri",
        "Çevremden",
    ],
    ["Nasıl çalışmak istersin?", "Uzaktan", "Hibrit", "Ofiste"],
    [
        "Mülakatın en zor kısmı hangisi?",
        "Kendimi tanıtmak",
        "Teknik sorular",
        "Maaş konuşmak",
        "Sonucu beklemek",
    ],
    [
        "Ne kadar süredir iş arıyorsun?",
        "1 aydan az",
        "1–3 ay",
        "3–6 ay",
        "6 aydan fazla",
    ],
    ["CV’ni en son ne zaman güncelledin?", "Bu hafta", "Bu ay", "Daha önce"],
    [
        "İş ararken en çok neye ihtiyaç duyuyorsun?",
        "Geri bildirim",
        "Referans",
        "Motivasyon",
        "Zaman",
    ],
]


def day():
    return (now() + 10800) // 86400


def timeline(db, u):
    return db.query(Post).filter(
        Post.hidden == False,
        Post.user != None,
        Post.parent == None,
        or_(Post.anon == True, Post.user.not_in(excluded(u))),
    )


@app.get("/api/pulse")
def pulse(after: int | None = None, db=DB, u=OPTIONAL):
    if not u:
        return dict(uid=None, day=day(), alerts=0, fresh=False)
    fresh = (
        timeline(db, u).filter(Post.id > after).exists()
        if after is not None
        else literal(False)
    )
    alerts, fresh = (
        db.query(func.count(Note.id), fresh)
        .filter(
            Note.user == u.id,
            Note.dm == False,
            Note.seen == False,
            Note.sender.not_in(excluded(u)),
        )
        .one()
    )
    return dict(uid=u.id, day=day(), alerts=alerts, fresh=fresh)


@app.get("/api/home")
def home(city: str = "", personal: bool = True, db=DB, u=OPTIONAL):
    d = day()
    poll = POLLS[d % len(POLLS)]
    uid = u.id if u else -1
    counts = dict(
        db.query(Ballot.choice, func.count())
        .filter_by(day=d)
        .group_by(Ballot.choice)
        .all()
    )
    following = (
        [target for (target,) in db.query(Follow.target).filter_by(user=uid)]
        if u
        else []
    )
    trends = trending.rank(
        db, u if personal else None, city, exclude=excluded(u), following=following
    )

    # Combine the one-row site and viewer data with independent scalar counts.
    members = select(func.count()).select_from(User).where(User.banned.is_(False))
    posts = (
        select(func.count())
        .select_from(Post)
        .where(Post.hidden.is_(False), Post.parent.is_(None), Post.user.is_not(None))
    )
    alerts = (
        select(func.count())
        .select_from(Note)
        .where(
            Note.user == uid,
            Note.dm.is_(False),
            Note.seen.is_(False),
            Note.sender.not_in(excluded(u)),
        )
        .scalar_subquery()
        if u
        else literal(0)
    )
    site, welcome, career, choice, unread, total, n_posts, active = (
        db.query(
            SiteSettings,
            Preference.welcome,
            Career,
            Ballot.choice,
            alerts,
            members.scalar_subquery(),
            posts.scalar_subquery(),
            members.where(User.active > now() - 300).scalar_subquery(),
        )
        .select_from(SiteSettings)
        .outerjoin(Preference, Preference.user == uid)
        .outerjoin(Career, Career.user == uid)
        .outerjoin(Ballot, and_(Ballot.user == uid, Ballot.day == d))
        .filter(SiteSettings.id == 1)
        .one()
    )
    return dict(
        me={**person(u), **career_info(career, True)} if u else None,
        site=site.public(),
        contact=os.getenv("CONTACT_EMAIL", ""),
        backupDays=maintenance.DAYS,
        operator=os.getenv("SITE_OPERATOR", ""),
        privacyDetails=os.getenv("PRIVACY_DETAILS", "").strip(),
        google=GOOGLE,
        turnstileKey=protection.SITE_KEY,
        emailAvailable=mail.configured(),
        welcome=bool(welcome),
        localPassword=bool(u and u.password),
        personal=personal,
        city=city.strip()[:50],
        demo=DEMO,
        cognito=COGNITO,
        following=following,
        alerts=unread,
        club=daily.summary(db, d),
        stats=[total, n_posts, active],
        trends=[list(t) for t in trends],
        poll=dict(
            day=d,
            question=poll[0],
            options=poll[1:],
            choice=choice,
            counts=[counts.get(i, 0) for i in range(len(poll) - 1)],
        ),
    )


@app.post("/api/poll")
def poll(day_id: int, choice: int, db=DB, u=ME):
    d = day()
    if (
        d != day_id
        or choice not in range(len(POLLS[d % 7]) - 1)
        or db.get(Ballot, (u.id, d))
    ):
        raise HTTPException(409, "Bu anket için oy kullanamazsın.")
    db.add(Ballot(user=u.id, day=d, choice=choice))
    return True


@app.get("/api/posts")
def feed(
    q: str = "",
    topic: str = "",
    city: str = "",
    category: int = -1,
    sort: str = "popular",
    scope: str = "",
    board: str = "",
    author: int = 0,
    period: int = 0,
    offset: int = 0,
    after: int | None = None,
    through: int | None = None,
    db=DB,
    u=OPTIONAL,
):
    if author and scope == "comments":
        query = db.query(Post).filter(
            Post.hidden == False,
            Post.user != None,
            or_(Post.anon == True, Post.user.not_in(excluded(u))),
            Post.parent != None,
            Post.root.in_(
                select(Post.id)
                .where(
                    Post.hidden == False,
                    or_(Post.anon == True, Post.user.not_in(excluded(u))),
                )
                .correlate(None)
            ),
        )
    else:
        query = timeline(db, u)
    if board:
        query = query.filter(Post.id.in_(select(Board.post).where(Board.kind == board)))
        if board in daily.QUESTIONS:
            start = daily.prompt(board, day())["period"]
            end = start + (7 if board == "interview" else 1)
            query = query.filter(
                Post.created >= daily.midnight(start),
                Post.created < daily.midnight(end),
            )
    if category >= 0:
        query = query.filter_by(category=category)
    if period > 0:
        query = query.filter(Post.created >= now() - 86400 * min(3650, period))
    if author:
        own = Post.user == author
        if not u or author != u.id:
            own = and_(own, Post.anon == False)
        query = query.filter(own)
    if scope in ("saved", "following"):
        if not u:
            raise HTTPException(401, "Giriş gerekli.")
        if scope == "saved":
            query = query.filter(
                Post.id.in_(select(Reaction.post).filter_by(user=u.id, saved=True))
            )
        else:
            friends = select(Follow.target).filter_by(user=u.id)
            query = query.filter(Post.user.in_(friends), Post.anon == False)
    users = []
    if topic:
        query = query.filter(Post.id.in_(trending.matching(db, topic, city)))
    elif q.strip():
        term = q.strip()[:100]

        def folded(col):
            for a, b in zip("İIıÇÜĞÖŞ", "iiiçüğöş"):
                col = func.replace(col, a, b)
            return func.lower(col)

        keyword = term.replace("İ", "i").replace("ı", "i").lower()
        name = keyword.lstrip("@")
        if name and not scope and not author and not board and category < 0:
            users = [
                person(x, pref)
                for x, pref in db.query(User, Preference)
                .outerjoin(Preference, Preference.user == User.id)
                .filter(
                    User.banned == False,
                    User.name.contains(name, autoescape=True),
                    User.id.not_in(excluded(u)),
                )
                .limit(5)
            ]
        query = query.filter(
            or_(
                folded(Post.title).contains(keyword, autoescape=True),
                folded(Post.body).contains(keyword, autoescape=True),
                and_(
                    Post.anon == False,
                    Post.user.in_(
                        select(User.id).where(
                            User.name.contains(keyword.lstrip("@"), autoescape=True)
                        )
                    ),
                ),
            )
        )
    # Read only new matches. Fetch the oldest unseen batch first to avoid gaps.
    if after is not None:
        batch = query.filter(Post.id > after).order_by(Post.id).limit(21).all()
        return dict(
            posts=render(db, batch[:20][::-1], u),
            more=len(batch) > 20,
            users=users,
        )
    if through is not None:
        query = query.filter(Post.id <= through)
    score = Post.base_score + func.coalesce(
        select(func.sum(Reaction.vote))
        .where(Reaction.post == Post.id)
        .scalar_subquery(),
        0,
    )
    if sort == "personal" and u:
        friends = select(Follow.target).where(Follow.user == u.id)
        interests = [
            k
            for (k,) in db.query(Post.category)
            .join(Reaction, Reaction.post == Post.id)
            .filter(
                Reaction.user == u.id,
                or_(Reaction.vote == 1, Reaction.saved == True),
                Post.hidden == False,
            )
            .order_by(Post.created.desc())
            .limit(80)
        ]
        score = (
            case((score > 30, 30), else_=score)
            + 4
            + case((and_(Post.anon == False, Post.user.in_(friends)), 18), else_=0)
            + case((Post.category.in_(set(interests)), 10), else_=0)
        ) / (1 + (now() - Post.created) / 43200.0)
    if sort == "rising":
        score = (score + 1) / (1 + (now() - Post.created) / 3600.0)
    # The first ranked page may not include the newest visible post.
    snapshot = not author and not offset and through is None and scope != "saved"
    if snapshot:
        newest = (
            query.with_entities(func.max(Post.id)).correlate(None).scalar_subquery()
        )
        query = query.add_columns(newest)
    if sort != "new":
        query = query.order_by(score.desc())
    posts = (
        query.order_by(Post.created.desc(), Post.id.desc())
        .offset(max(0, offset))
        .limit(21)
        .all()
    )
    latest = 0
    if snapshot and posts:
        latest = posts[0][1]
        posts = [row[0] for row in posts]
    items = render(db, posts[:20], u)
    return dict(posts=items, more=len(posts) > 20, users=users, latest=latest)


@app.get("/api/posts/{pid}")
def thread(pid: int, offset: int = 0, db=DB, u=OPTIONAL):
    p = visible(db, pid, u)
    root = visible(db, p.root, u) if p.root else p
    comments = (
        db.query(Post)
        .filter_by(root=root.id, hidden=False)
        .filter(or_(Post.anon == True, Post.user.not_in(excluded(u))))
        .order_by(Post.created, Post.id)
        .offset(max(0, offset))
        .limit(40)
        .all()
    )
    items = render(db, [root, *comments], u)
    if p.root and offset == 0 and all(item["id"] != p.id for item in items):
        items.extend(render(db, [p], u))
    return items


class Content(Input):
    duration: Literal[1, 24, 72, 168] | None = None
    prompt_period: int | None = None
    board: (
        Literal["rejection", "review", "discussion", "interview", "confession"] | None
    ) = None
    rating: int | None = Field(default=None, ge=1, le=5, strict=True)
    website: str = ""
    poll: list[str] | None = Field(default=None, min_length=2, max_length=4)
    body: str = Field(min_length=2, max_length=8000)
    title: str = Field(default="", max_length=160)
    category: int = Field(default=0, ge=0, le=12)
    anon: bool = False
    parent: int | None = None


def check_text(db, u, text, duplicate=True):
    if re.search(
        r"(?:https?://\S+\s*){4,}|(.)\1{24,}|(?:kapora|ön ödeme) gönder|şifreni paylaş",
        text,
        re.I,
    ):
        raise HTTPException(422, "İçerik spam veya şüpheli bir istek içeriyor.")
    if duplicate and (
        db.query(Post)
        .filter(Post.user == u.id, Post.created > now() - 120, Post.body == text)
        .first()
    ):
        raise HTTPException(409, "Bu içeriği az önce paylaştın.")


@app.post("/api/posts")
def create(data: Content, db=DB, u=ME):
    if (
        data.website
        or len(set(re.findall(r"@[a-z0-9_.]{3,24}", data.body.lower()))) > 6
    ):
        raise HTTPException(422, "Bu gönderi spam filtresine takıldı.")
    protection.reserve_post(db, u.id, now())
    if data.duration and not data.poll:
        raise HTTPException(422, "Süre yalnızca anketler için seçilebilir.")
    if data.board:
        personal_info(data.title + " " + data.body)
        if data.parent is not None or data.poll or len(data.body) > 2000:
            raise HTTPException(
                422, "Duvar paylaşımları 2.000 karakteri geçemez ve anket içeremez."
            )
        if data.board == "review":
            if not data.rating or not 2 <= len(data.title) <= 80:
                raise HTTPException(422, "Şirket adı ve puan gerekli.")
            data.category = 6
        elif data.board in daily.QUESTIONS:
            question = daily.prompt(data.board, day())
            if data.prompt_period != question["period"]:
                raise HTTPException(
                    409, "Soru değişti. Sayfayı yenileyip yeni soruyu kontrol et."
                )
            data.title = question["text"]
            data.category = 2 if data.board == "interview" else 0
        elif data.board == "confession":
            data.title = "İşsizler İtiraf Ediyor"
            data.category = 11
        else:
            data.title = "Ret maili duvarı"
            data.category = 1
        if data.board not in daily.QUESTIONS:
            data.anon = True
    if data.board != "review" and data.rating is not None:
        raise HTTPException(
            422, "Puan yalnızca şirket değerlendirmelerinde kullanılır."
        )
    parent = visible(db, data.parent, u) if data.parent is not None else None
    if not parent and not data.board and data.title and len(data.title) < 3:
        raise HTTPException(422, "Başlık en az 3 karakter olmalı.")
    if parent and parent.user is None:
        raise HTTPException(409, "Silinmiş bir içeriğe yanıt verilemez.")
    if data.poll:
        if parent:
            raise HTTPException(422, "Yorumlara anket eklenemez.")
        options = [" ".join(option.split()) for option in data.poll]
        if any(not 1 <= len(option) <= 60 for option in options):
            raise HTTPException(422, "Her seçenek 1–60 karakter olmalı.")
        if len(
            {x.translate(str.maketrans("İI", "iı")).lower() for x in options}
        ) != len(options):
            raise HTTPException(422, "Anket seçenekleri birbirinden farklı olmalı.")
        for option in options:
            check_text(db, u, option, duplicate=False)
    check_text(db, u, data.body)
    if data.title:
        check_text(db, u, data.title, duplicate=False)
    p = Post(
        user=u.id,
        body=data.body,
        anon=data.anon,
        parent=data.parent,
        title=None if parent else data.title,
        category=parent.category if parent else data.category,
        root=(parent.root or parent.id) if parent else None,
    )
    db.add(p)
    db.flush()
    if data.board:
        db.add(Board(post=p.id, kind=data.board, rating=data.rating))
    if data.board == "review":
        key = company_key(data.title)
        if not key:
            raise HTTPException(422, "Şirket adını kontrol et.")
        db.add(PostDetail(post=p.id, company=key, reviewer=u.id))
        try:
            db.flush()
        except IntegrityError:
            raise HTTPException(
                409,
                "Bu şirketi daha önce değerlendirdin. Önceki yorumunu düzenleyebilirsin.",
            )
    if data.duration:
        db.add(PostDetail(post=p.id, deadline=now() + data.duration * 3600))
    if data.poll:
        db.add(PostPoll(post=p.id, options=options))
    who = "Anonim" if p.anon else u.name
    if parent:
        alert(db, u, parent.user, who + " paylaşımını yanıtladı.", p.id, kind="replies")
    for name in set(re.findall(r"@([a-z0-9_.]{3,24})", data.body.lower())):
        target = db.query(User).filter_by(name=name.rstrip(".")).first()
        if target and (not parent or parent.user != target.id):
            alert(db, u, target.id, who + " sana bir paylaşımda değindi.", p.id)
    db.commit()
    return p.id


class Revision(Input):
    body: str = Field(min_length=2, max_length=8000)
    title: str = Field(default="", max_length=160)


@app.patch("/api/posts/{pid}")
def revise(pid: int, data: Revision, db=DB, u=ME):
    p = visible(db, pid, u)
    if p.user != u.id:
        raise HTTPException(403, "Yalnızca kendi paylaşımını düzenleyebilirsin.")
    if db.get(PostPoll, pid) and db.query(PostBallot).filter_by(post=pid).first():
        raise HTTPException(409, "Oy verilen anket değiştirilemez.")
    if db.get(Board, pid):
        personal_info(data.body)
        if len(data.body) > 2000:
            raise HTTPException(422, "Metin çok uzun.")
    elif not p.parent:
        check_text(db, u, data.title, duplicate=False)
        p.title = data.title
    check_text(db, u, data.body, duplicate=False)
    p.body = data.body
    meta = db.get(PostDetail, pid) or PostDetail(post=pid)
    meta.edited = now()
    db.add(meta)
    return True


class Action(Input):
    vote: int | None = Field(default=None, ge=-1, le=1)
    saved: bool | None = None


@app.put("/api/posts/{pid}")
def react(pid: int, data: Action, db=DB, u=ME):
    if visible(db, pid, u).user is None:
        raise HTTPException(404, "İçerik silindi.")
    r = db.get(Reaction, (u.id, pid)) or Reaction(user=u.id, post=pid)
    if data.vote is not None:
        r.vote = data.vote
    if data.saved is not None:
        r.saved = data.saved
    db.add(r)
    return True


def hide_content(db, p):
    descendants = select(Post.id).filter_by(id=p.id).cte(recursive=True)
    descendants = descendants.union_all(
        select(Post.id).where(Post.parent == descendants.c.id, Post.hidden == False)
    )
    db.execute(
        Removal.__table__.insert().from_select(
            ["post", "origin"], select(descendants.c.id, literal(p.id))
        )
    )
    db.query(Post).filter(
        Post.id.in_(select(Removal.post).filter_by(origin=p.id))
    ).update({"hidden": True}, synchronize_session=False)
    db.query(Report).filter_by(post=p.id).update({"closed": True})


@app.post("/api/admin/restore/{pid}")
def restore_post(pid: int, db=DB, u=Depends(moderator)):
    p = need(db.query(Post).filter_by(id=pid, hidden=True).first())
    group = db.query(Removal).filter_by(origin=pid)
    if not p.user or not group.first():
        raise HTTPException(404, "İçerik artık geri alınamıyor.")
    if p.parent and db.get(Post, p.parent).hidden:
        raise HTTPException(409, "Önce üst içerik hakkındaki kararı incele.")
    db.query(Post).filter(
        Post.id.in_(select(Removal.post).filter_by(origin=pid))
    ).update({"hidden": False}, synchronize_session=False)
    group.delete()
    log(db, u, p.user, "İçerik geri alındı", f"#{pid}")
    alert(db, u, p.user, "Paylaşımın yeniden yayında.", pid)
    return True


@app.delete("/api/posts/{pid}")
def delete(pid: int, db=DB, u=ME):
    p = visible(db, pid, u)
    if p.user != u.id:
        raise HTTPException(403, "Yalnızca kendi paylaşımını silebilirsin.")
    erase_post(db, p)
    return True


class TextIn(Input):
    text: str = Field(min_length=2, max_length=2000)


@app.post("/api/report/{pid}")
def report(pid: int, data: TextIn, db=DB, u=ME):
    visible(db, pid, u)
    if not db.get(Post, pid).user:
        raise HTTPException(404, "İçerik silindi.")
    prior = db.query(Report).filter_by(user=u.id, post=pid).first()
    if prior and prior.closed:
        prior.reason = data.text
        prior.closed = False
        prior.created = now()
        return True
    if prior:
        raise HTTPException(409, "Bu paylaşımı zaten bildirdin.")
    db.add(Report(user=u.id, post=pid, reason=data.text))
    return True


@app.get("/api/reports")
def reports(offset: int = 0, q: str = "", db=DB, u=Depends(moderator)):
    query = (
        db.query(Report, Post, PostPoll)
        .join(Post, Post.id == Report.post)
        .outerjoin(PostPoll, PostPoll.post == Post.id)
        .filter(Report.closed == False, Post.hidden == False)
    )
    if q.strip():
        term = q.strip()[:80]
        query = query.filter(
            or_(
                Report.reason.contains(term, autoescape=True),
                Post.body.contains(term, autoescape=True),
                Post.title.contains(term, autoescape=True),
            )
        )
    return [
        dict(
            id=r.id,
            reason=r.reason,
            post=p.id,
            title=p.title,
            body=p.body + (" · " + " / ".join(poll.options) if poll else ""),
        )
        for r, p, poll in query.order_by(Report.id.desc())
        .offset(max(0, offset))
        .limit(20)
        .all()
    ]


@app.post("/api/reports/{rid}")
def moderate(rid: int, action: str, db=DB, u=Depends(moderator)):
    r = need(db.query(Report).filter_by(id=rid, closed=False).first())
    p = visible(db, r.post)
    log(
        db,
        u,
        p.user,
        {
            "remove": "İçerik kaldırıldı",
            "ban": "İçerik kaldırıldı ve hesap kapatıldı",
            "dismiss": "Şikâyet reddedildi",
        }.get(action, "İnceleme"),
        r.reason,
    )
    for report in db.query(Report).filter_by(post=p.id, closed=False):
        if action == "dismiss" and report.id != rid:
            continue
        db.add(
            Note(
                user=report.user,
                sender=u.id,
                text="Bildirimin incelendi. "
                + ("İçerik kaldırıldı." if action != "dismiss" else "İhlal bulunmadı."),
            )
        )
    if action in ("remove", "ban"):
        owner = db.query(User).filter_by(id=p.user).with_for_update().first()
        if owner.mod and (
            owner.role == "founder"
            or u.role == "moderator"
            or (owner.role == "admin" and u.role != "founder")
        ):
            raise HTTPException(403, "Bu yetkilinin içeriğini kaldıramazsın.")
        if action == "ban":
            if u.role == "moderator":
                raise HTTPException(
                    403, "Kalıcı uzaklaştırma için admin yetkisi gerekiyor."
                )
            if owner.mod:
                raise HTTPException(403, "Moderatör askıya alınamaz.")
            if not owner.banned:
                clear_appeal(db, owner.id)
            owner.banned = True
            db.query(Login).filter_by(user=p.user).delete()
        hide_content(db, p)
        alert(db, u, p.user, "Bir paylaşımın moderasyon ekibi tarafından kaldırıldı.")
    elif action == "dismiss":
        r.closed = True
    else:
        raise HTTPException(400)
    return True


@app.get("/api/users/{uid}")
def profile(uid: str, db=DB, u=OPTIONAL):
    # Fetch visibility settings, counters and the viewer's filter in one round trip.
    condition = (
        User.name == uid[1:]
        if uid.startswith("@")
        else User.id == int(uid)
        if uid.isascii() and uid.isdigit() and len(uid) <= 10
        else False
    )
    followers = (
        select(func.count())
        .select_from(Follow)
        .where(Follow.target == User.id)
        .scalar_subquery()
    )
    following = (
        select(func.count())
        .select_from(Follow)
        .where(Follow.user == User.id)
        .scalar_subquery()
    )
    query = (
        db.query(User, Preference, Career, Filter.mode, followers, following)
        .outerjoin(Preference, Preference.user == User.id)
        .outerjoin(Career, Career.user == User.id)
        .outerjoin(
            Filter, and_(Filter.user == (u.id if u else -1), Filter.target == User.id)
        )
        .filter(condition)
    )
    if u:
        query = query.filter(User.id.not_in(excluded(u, blocks_only=True)))
    target, settings, career, mode, n_followers, n_following = need(query.one_or_none())
    mine = bool(u and target.id == u.id)
    show_network = mine or not settings or settings.network
    return dict(
        muted=mode == "mute",
        **(
            career_info(career, mine) if mine or not settings or settings.career else {}
        ),
        **person(target, None if mine else settings),
        network=show_network,
        followers=n_followers if show_network else None,
        following=n_following if show_network else None,
    )


@app.post("/api/follow/{uid}")
def follow(uid: int, db=DB, u=ME):
    need(db.get(User, uid))
    if blocked(db, u.id, uid):
        raise HTTPException(403, "Takip edilemiyor.")
    if uid == u.id:
        raise HTTPException(400)
    f = db.get(Follow, (u.id, uid))
    if f:
        db.delete(f)
    else:
        db.add(Follow(user=u.id, target=uid))
        alert(db, u, uid, u.name + " seni takip etmeye başladı.", kind="follows")
    return True


@app.get("/api/inbox")
def inbox(db=DB, u=ME):
    q = (
        db.query(Note)
        .filter_by(user=u.id, dm=False)
        .filter(Note.sender.not_in(excluded(u)))
    )
    notes = q.order_by(Note.created.desc(), Note.id.desc()).limit(200).all()
    return [
        dict(
            id=n.id,
            text=n.text,
            created=n.created,
            post=n.post,
            seen=n.seen,
        )
        for n in notes
    ]


@app.post("/api/read")
def read(note_id: int | None = None, db=DB, u=ME):
    notes = db.query(Note).filter_by(user=u.id, dm=False, seen=False)
    if note_id is not None:
        notes = notes.filter_by(id=note_id)
    notes.update({"seen": True})
    return True


@app.get("/api/live")
def live():
    # Frequent container probes should let the Neon compute suspend.
    return {"status": "ok"}


@app.get("/api/health")
def health(db=DB):
    db.execute(select(1))
    return {"status": "ok"}


@app.get("/robots.txt")
def robots():
    if not PROD or os.getenv("VERCEL_ENV") == "preview":
        return PlainTextResponse("User-agent: *\nDisallow: /\n")
    return PlainTextResponse(
        f"User-agent: *\nDisallow: /api/\nDisallow: /*?gonderi=\nSitemap: {ORIGIN}/sitemap.xml\n"
    )


@app.get("/sitemap.xml")
def sitemap():
    return Response(
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>{html.escape(ORIGIN)}/</loc></url></urlset>',
        media_type="application/xml",
    )


def link_preview(gonderi, db):
    title = "İşsizler Kulübü"
    description = "İş arama, mülakatlar ve çalışma hayatı üzerine Türkçe topluluk."
    url = ORIGIN + "/"
    if gonderi.isascii() and gonderi.isdigit() and len(gonderi) <= 16:
        pid = int(gonderi)
        if 0 < pid <= 2147483647:
            post = db.query(Post).filter_by(id=pid, hidden=False, anon=False).first()
            if post and post.user and not post.parent:
                title = (post.title or "Topluluk gönderisi")[:90] + " · İşsizler Kulübü"
                description = " ".join(post.body.split())[:160]
                url += f"?gonderi={post.id}"
    return dict(title=title, description=description, url=url, type="website")


@app.get("/internal/preview/{gonderi}", include_in_schema=False)
def preview(gonderi: str, db=DB):
    return JSONResponse(
        link_preview(gonderi, db), headers={"Cache-Control": "no-store"}
    )


if not HOSTED and os.getenv("SERVE_WEB") == "1":
    template = Path("out/index.html").read_text(encoding="utf8")

    @app.get("/", response_class=HTMLResponse)
    def landing(gonderi: str = "", db=DB):
        metadata = link_preview(gonderi, db)
        url = metadata["url"]
        tags = "".join(
            f'<meta property="og:{k}" content="{html.escape(v, quote=True)}"/>'
            for k, v in metadata.items()
        )
        tags += f'<link rel="canonical" href="{html.escape(url, quote=True)}"/>'
        if gonderi:
            tags += '<meta name="robots" content="noindex"/>'
        return HTMLResponse(
            template.replace("</head>", tags + "</head>", 1),
            headers={"Cache-Control": "no-cache"},
        )

    app.mount("/", StaticFiles(directory=Path("out"), html=True), name="web")
