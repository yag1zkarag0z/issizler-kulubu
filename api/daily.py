"""Club activities rotate at midnight in Türkiye, weeks start on Monday."""

from datetime import date, timedelta
from sqlalchemy import Date, cast, func, or_, case

from .models import Board, Career, Post, Preference, User

PLACEHOLDERS = (
    "Bugün kaç ilana başvurdun?",
    "Yine dönüş yapmadılar mı?",
    "Bugün içini dökmek ister misin?",
    "İş ararken bugün ne yaşadın?",
    "Son mülakatın nasıl geçti?",
    "Bu hafta seni ne umutlandırdı?",
    "İş arayan birine bugün ne önerirsin?",
)
QUESTIONS = {
    "discussion": (
        "Maaş aralığı yazmayan bir ilana başvuruyor musun?",
        "Mülakattan kaç gün sonra tekrar yazıyorsun?",
        "Yeni mezundan deneyim isteyen ilanlara ne diyorsun?",
        "Başvuru yaparken en çok hangi aşamada zorlanıyorsun?",
        "İş ararken çevrenden nasıl bir destek bekliyorsun?",
        "Ücretsiz deneme projesi istendiğinde ne yapıyorsun?",
        "Bir ilanda seni başvurmaktan vazgeçiren ilk şey ne?",
        "İş aramaya ara vermek istediğinde ne yapıyorsun?",
        "İşsiz geçen süreyi CV’de nasıl anlatıyorsun?",
        "Bir ret yanıtında neyi bilmek isterdin?",
    ),
    "interview": (
        "Kendini bir dakikada nasıl tanıtırsın?",
        "Bir hatanı nasıl fark ettin ve nasıl düzelttin?",
        "Bu pozisyona neden başvurdun?",
        "Bir ekip arkadaşıyla anlaşamadığında ne yaptın?",
        "Çalışmadığın dönemde neler yaptın?",
        "Maaş beklentini nasıl ifade edersin?",
        "Deneyimin olmayan bir göreve nasıl başlarsın?",
        "Önceki işinden neden ayrıldın?",
    ),
}


def midnight(d):
    return d * 86400 - 10800


def prompt(kind, d):
    period = d - (d + 3) % 7 if kind == "interview" else d
    index = period // 7 if kind == "interview" else period
    questions = QUESTIONS[kind]
    return dict(period=period, text=questions[index % len(questions)])


def visible_careers(query):
    return (
        query.select_from(Career)
        .join(User, User.id == Career.user)
        .outerjoin(Preference, Preference.user == Career.user)
        .filter(
            User.banned.is_(False),
            or_(Preference.user.is_(None), Preference.career.is_(True)),
        )
    )


def summary(db, d):
    today = date(1970, 1, 1) + timedelta(days=d)
    monday = today - timedelta(days=today.weekday())
    # Keep the aggregation in SQL even on large communities.
    if db.get_bind().dialect.name == "sqlite":
        days = func.julianday(today.isoformat()) - func.julianday(Career.start)
    else:
        days = cast(today, Date) - cast(Career.start, Date)
    searching = (
        (Career.found.is_(None))
        & (Career.start.is_not(None))
        & (Career.stage != "freelance")
    )
    found = (Career.working_on_entry.is_(False)) & Career.found.between(
        monday.isoformat(), today.isoformat()
    )
    count, avg, jobs = visible_careers(
        db.query(
            func.count().filter(searching),
            func.avg(days).filter(searching),
            func.count().filter(found),
        )
    ).one()
    # Prefer yesterday's first mail. Never expose its author.
    mail = (
        db.query(Post.id, Post.body)
        .join(Board, Board.post == Post.id)
        .join(User, User.id == Post.user)
        .filter(
            Board.kind == "rejection",
            Post.hidden.is_(False),
            Post.anon.is_(True),
            User.banned.is_(False),
            Post.created >= midnight(d - 1),
            Post.created < midnight(d + 1),
        )
        .order_by(case((Post.created < midnight(d), 0), else_=1), Post.id.asc())
        .first()
    )
    return dict(
        placeholder=PLACEHOLDERS[d % len(PLACEHOLDERS)],
        jobs=jobs,
        average=round(avg) if count >= 5 and avg is not None else None,
        rejection=dict(
            id=mail.id, text=mail.body[:120] + ("…" if len(mail.body) > 120 else "")
        )
        if mail
        else None,
        **{kind: prompt(kind, d) for kind in QUESTIONS},
    )
