from collections import Counter, defaultdict
from datetime import date
from statistics import median

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field

from .community import excluded, today
from .daily import visible_careers
from .models import Preference, Board, Career, Post, PostDetail, now
from sqlalchemy import func, select
from datetime import timedelta
from .auth import DB, ME, OPTIONAL
from .models import Application, Salary, User

router = APIRouter()


class Wage(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    sector: str = Field(min_length=2, max_length=60)
    job: str = Field(min_length=2, max_length=80)
    amount: int = Field(ge=1, le=10000000)


@router.post("/salaries")
def salary(data: Wage, db=DB, u=ME):
    db.query(Salary).filter_by(user=u.id).delete()
    db.add(Salary(user=u.id, **data.model_dump()))
    return True


@router.get("/insights")
def insights(db=DB, u=OPTIONAL):
    times = defaultdict(dict)
    for a in db.query(Application).filter(Application.reply != ""):
        times[a.company.strip().lower()][a.user] = (
            date.fromisoformat(a.reply) - date.fromisoformat(a.date)
        ).days
    reviews = [
        dict(name=name, rating=round(float(rating), 1), count=count)
        for name, rating, count in db.query(
            func.min(Post.title), func.avg(Board.rating), func.count(Post.id)
        )
        .join(Board, Board.post == Post.id)
        .outerjoin(PostDetail, PostDetail.post == Post.id)
        .filter(Post.hidden == False, Board.kind == "review")
        .group_by(func.coalesce(PostDetail.company, Post.title))
        .order_by(func.count(Post.id).desc())
        .limit(100)
    ]
    visible = select(Preference.user).where(Preference.details == False)
    week = now() - 7 * 86400
    found = visible_careers(db.query(Career)).filter(
        Career.found != None, Career.working_on_entry == False
    )
    mine = db.get(Preference, u.id) if u else None
    goal = mine.goal if mine else ""
    peers = []
    if u and (u.job or u.sector or goal):
        entries = db.query(User).filter(
            User.id.not_in(excluded(u)),
            User.id.not_in(visible),
            User.id != u.id,
            User.banned == False,
        )
        entries = entries.filter(
            ((User.job == u.job) & (User.job != ""))
            | ((User.sector == u.sector) & (User.sector != ""))
            | User.id.in_(
                select(Preference.user).where(
                    Preference.goal == goal, Preference.goal != ""
                )
            )
        )
        peers = [
            dict(id=x.id, name=x.name, avatar=x.avatar, job=x.job)
            for x in entries.limit(10)
        ]
    return dict(
        reviews=reviews,
        summary=dict(
            found=found.count(),
            jobs=found.filter(
                Career.found >= (today() - timedelta(days=6)).isoformat()
            ).count(),
            members=db.query(User)
            .filter(User.created >= week, User.banned == False)
            .count(),
            posts=db.query(Post)
            .filter(
                Post.created >= week,
                Post.hidden == False,
                Post.parent == None,
                Post.user != None,
            )
            .count(),
        ),
        cities={
            city: n
            for city, n in db.query(Preference.city, func.count())
            .join(User, User.id == Preference.user)
            .filter(Preference.city != "", User.banned.is_(False))
            .group_by(Preference.city)
            .having(func.count() >= 5)
        },
        hasSalary=bool(u and db.query(Salary).filter_by(user=u.id).first()),
        times={k: median(v.values()) for k, v in times.items() if len(v) >= 3},
        sectors=Counter(
            x[0]
            for x in db.query(User.sector).filter(
                User.sector != "", User.banned == False, User.id.not_in(visible)
            )
        ),
        salaries=[
            dict(job=x.job, sector=x.sector, amount=x.amount)
            for x in db.query(Salary).order_by(Salary.created.desc()).limit(100)
        ],
        peers=peers,
    )
