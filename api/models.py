import os
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import (
    Boolean,
    Column,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
    create_engine,
    event,
    false,
)
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.engine import make_url

load_dotenv()
HOSTED = os.getenv("VERCEL") == "1" and os.getenv("VERCEL_ENV") != "development"
PROD = HOSTED or os.getenv("ENVIRONMENT") == "production"
DATA = Path("/tmp/club") if HOSTED else Path(os.getenv("DATA_DIR", "data"))
if not HOSTED:
    DATA.mkdir(exist_ok=True, parents=True)


def database_url(raw):
    url = make_url(raw.strip() or f"sqlite:///{DATA}/forum.db")
    if url.drivername in ("postgres", "postgresql", "postgresql+psycopg"):
        url = url.set(drivername="postgresql+psycopg")
        if (url.host or "").endswith(".neon.tech") or PROD:
            mode = url.query.get("sslmode", "require")
            if mode not in ("require", "verify-ca", "verify-full"):
                raise RuntimeError("PostgreSQL bağlantısı TLS gerektiriyor.")
            url = url.update_query_dict({"sslmode": mode})
    elif url.get_backend_name() != "sqlite":
        raise RuntimeError("SQLite veya PostgreSQL bağlantısı bekleniyor.")
    return url


DB = database_url(os.getenv("DATABASE_URL", ""))
POSTGRES = DB.get_backend_name() == "postgresql"
if HOSTED and not POSTGRES:
    raise RuntimeError("Vercel için PostgreSQL DATABASE_URL gerekli.")
DEMO = not PROD and os.getenv("DEMO", "0" if POSTGRES else "1") == "1"
options = {}
if POSTGRES:
    options = dict(
        pool_size=3,
        max_overflow=2,
        pool_timeout=12,
        pool_use_lifo=True,
        connect_args={"connect_timeout": 10, "prepare_threshold": None},
    )
engine = create_engine(DB, pool_pre_ping=True, hide_parameters=True, **options)
if engine.dialect.name == "sqlite":

    @event.listens_for(engine, "connect")
    def sqlite_setup(connection, _):
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 8000")


Session = sessionmaker(engine, expire_on_commit=False)
Base = declarative_base()


def now():
    return int(datetime.now(timezone.utc).timestamp())


def link(table="users", **kwargs):
    return Column(Integer, ForeignKey(table + ".id", ondelete="CASCADE"), **kwargs)


class Record:
    id = Column(Integer, primary_key=True)
    created = Column(Integer, default=now, index=True)


class User(Record, Base):
    __tablename__ = "users"
    email = Column(String(320), unique=True, nullable=False)
    password = Column(Text)
    subject = Column(String(128), unique=True)
    name = Column(String(32), unique=True, nullable=False)
    avatar = Column(String, default="1")
    bio = Column(Text, default="")
    job = Column(String, default="")
    sector = Column(String, default="")
    level = Column(String, default="")
    seeking = Column(String, default="")
    mod = Column(Boolean, default=False)
    staff_role = Column(String(16))

    @property
    def role(self):
        if not self.mod:
            return "member"
        return (
            self.staff_role if self.staff_role in ("admin", "founder") else "moderator"
        )

    banned = Column(Boolean, default=False)
    active = Column(Integer, default=now)


class Login(Base):
    __tablename__ = "logins"
    digest = Column(String(64), primary_key=True)
    user = link(index=True)
    expires = Column(Integer)


class Post(Record, Base):
    __tablename__ = "posts"
    user = link(index=True)
    parent = link("posts", index=True)
    root = link("posts", index=True)
    category = Column(Integer, index=True)
    title = Column(String(160))
    body = Column(Text)
    anon = Column(Boolean, default=False)
    hidden = Column(Boolean, default=False)
    base_score = Column(Integer, default=0)


class PostPoll(Base):
    __tablename__ = "post_polls"
    post = link("posts", primary_key=True)
    options = Column(JSON, nullable=False)


class PostBallot(Base):
    __tablename__ = "post_ballots"
    post = Column(
        Integer, ForeignKey("post_polls.post", ondelete="CASCADE"), primary_key=True
    )
    user = link(primary_key=True, index=True)
    choice = Column(Integer, nullable=False)


class Reaction(Base):
    __tablename__ = "reactions"
    user = link(primary_key=True)
    post = link("posts", primary_key=True)
    vote = Column(Integer, default=0)
    saved = Column(Boolean, default=False)


class Follow(Base):
    __tablename__ = "follows"
    user = link(primary_key=True)
    target = link(primary_key=True)


class Report(Record, Base):
    __tablename__ = "reports"
    user = link()
    post = link("posts")
    reason = Column(Text)
    closed = Column(Boolean, default=False)
    __table_args__ = (UniqueConstraint("user", "post"),)


class Note(Record, Base):
    __tablename__ = "notes"
    user = link(index=True)
    sender = link()
    post = link("posts")
    text = Column(Text)
    dm = Column(Boolean, default=False)
    seen = Column(Boolean, default=False)


class Application(Record, Base):
    __tablename__ = "applications"
    user = link(index=True)
    company = Column(String)
    job = Column(String)
    date = Column(String)
    reply = Column(String)
    status = Column(String)
    notes = Column(Text)


class Salary(Record, Base):
    __tablename__ = "salaries"
    user = link(index=True)
    job = Column(String)
    sector = Column(String)
    amount = Column(Integer)


class Ballot(Base):
    __tablename__ = "ballots"
    user = link(primary_key=True)
    day = Column(Integer, primary_key=True)
    choice = Column(Integer)


class Verified(Base):
    __tablename__ = "verified"
    user = link(primary_key=True)
    created = Column(Integer, default=now)


class Challenge(Base):
    __tablename__ = "email_challenges"
    email = Column(String(320), primary_key=True)
    purpose = Column(String(12), primary_key=True)
    created = Column(Integer, default=now, index=True)
    key = Column(String(64), nullable=False)
    attempts = Column(Integer, default=0)


class Filter(Base):
    __tablename__ = "user_filters"
    user = link(primary_key=True)
    target = link(primary_key=True, index=True)
    mode = Column(String(8), nullable=False)


class Career(Base):
    __tablename__ = "careers"
    user = link(primary_key=True)
    start = Column(String(10))
    found = Column(String(10))
    stage = Column(String(12), nullable=False, default="", server_default="")
    working_on_entry = Column(
        Boolean, nullable=False, default=False, server_default=false()
    )
    graduate = Column(Boolean, default=False)
    interviews = Column(Integer, default=0)


class Board(Base):
    __tablename__ = "boards"
    post = link("posts", primary_key=True)
    kind = Column(String(12), index=True, nullable=False)
    rating = Column(Integer)


class Suspension(Base):
    __tablename__ = "suspensions"
    user = link(primary_key=True)
    until = Column(Integer, nullable=False)


class ModEvent(Record, Base):
    __tablename__ = "mod_events"
    actor = link()
    target = link()
    action = Column(String(40))
    reason = Column(String(250))


class RequestBucket(Base):
    __tablename__ = "request_buckets"
    key = Column(String(64), primary_key=True)
    expires = Column(Integer, index=True, nullable=False)
    attempts = Column(Integer, nullable=False)


class MailBudget(Base):
    __tablename__ = "mail_budget"
    day = Column(Integer, primary_key=True)
    attempts = Column(Integer, default=0, nullable=False)


class Preference(Base):
    __tablename__ = "preferences"
    user = link(primary_key=True)
    welcome = Column(Boolean, default=False, nullable=False)
    career = Column(Boolean, default=True, nullable=False)
    details = Column(Boolean, default=True, nullable=False)
    network = Column(Boolean, default=True, nullable=False)
    replies = Column(Boolean, default=True, nullable=False)
    mentions = Column(Boolean, default=True, nullable=False)
    follows = Column(Boolean, default=True, nullable=False)
    goal = Column(String(80), default="")
    city = Column(String(50), default="")


class SessionInfo(Base):
    __tablename__ = "session_details"
    digest = Column(
        String(64), ForeignKey("logins.digest", ondelete="CASCADE"), primary_key=True
    )
    device = Column(String(60))
    created = Column(Integer, default=now)


class PostDetail(Base):
    __tablename__ = "post_details"
    post = link("posts", primary_key=True)
    edited = Column(Integer)
    deadline = Column(Integer)
    company = Column(String(80), index=True)
    reviewer = link()
    __table_args__ = (UniqueConstraint("company", "reviewer"),)


class Ticket(Record, Base):
    __tablename__ = "tickets"
    user = link(index=True)
    target = link(index=True)
    reason = Column(String(1000), nullable=False)
    closed = Column(Boolean, default=False, index=True)


class LinkGoogle(Base):
    __tablename__ = "google_logins"
    user = link(primary_key=True)
    subject = Column(String(255), unique=True, nullable=False)


class Removal(Base):
    __tablename__ = "moderated_posts"
    post = link("posts", primary_key=True)
    origin = link("posts", nullable=False, index=True)
    created = Column(Integer, default=now)


class SiteSettings(Base):
    __tablename__ = "site_settings"
    id = Column(Integer, primary_key=True)
    announcement = Column(String(500), default="", nullable=False)
    maintenance = Column(Boolean, default=False, nullable=False)
    registrations = Column(Boolean, default=True, nullable=False)
    version = Column(Integer, default=1, nullable=False)

    def public(self):
        return dict(
            announcement=self.announcement,
            maintenance=self.maintenance,
            registrations=self.registrations and not self.maintenance,
            version=self.version,
        )


class Appeal(Record, Base):
    __tablename__ = "appeals"
    user = link(unique=True, nullable=False)
    message = Column(String(1000), nullable=False)
    denial = Column(String(250))


class AppealPass(Base):
    __tablename__ = "appeal_passes"
    digest = Column(String(64), primary_key=True)
    user = link(nullable=False, index=True)
    expires = Column(Integer, nullable=False, index=True)
