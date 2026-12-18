"""Transactional schema setup, retention and local SQLite backups."""

import asyncio
import logging
import os
import shutil
import sqlite3
import threading
import time
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from sqlalchemy import text, inspect, select
from .models import SiteSettings, AppealPass, Appeal, User
from .models import (
    DATA,
    Base,
    Session,
    engine,
    now,
    RequestBucket,
    Login,
    Challenge,
    Note,
    Suspension,
)

log = logging.getLogger("uvicorn.error")
BACKUPS = Path(os.getenv("BACKUP_DIR", str(DATA / "backups")))
DAYS = max(1, int(os.getenv("BACKUP_RETENTION", "7")))
INDEXES = {
    "idx_feed": "posts(hidden,parent,created,id)",
    "idx_thread": "posts(root,hidden,created,id)",
    "idx_user_time": 'posts("user",created)',
    "idx_notifications": 'notes("user",dm,seen,created)',
    "idx_reaction_score": "reactions(post,vote)",
    "idx_report_queue": "reports(closed,id)",
    "idx_follower": 'follows(target,"user")',
    "idx_expiry": "logins(expires)",
}


def migrate():
    with engine.begin() as db:
        if db.dialect.name == "postgresql":
            # Serialize concurrent cold starts until all DDL is committed.
            db.execute(text("SELECT pg_advisory_xact_lock(1392150312)"))
        Base.metadata.create_all(db)
        db.execute(
            text(
                "CREATE TABLE IF NOT EXISTS schema_versions (version INTEGER PRIMARY KEY, applied INTEGER NOT NULL)"
            )
        )
        if not db.execute(
            text("SELECT 1 FROM schema_versions WHERE version=1")
        ).first():
            for name, table in INDEXES.items():
                db.execute(text(f"CREATE INDEX IF NOT EXISTS {name} ON {table}"))
            db.execute(
                text("INSERT INTO schema_versions(version,applied) VALUES(1,:applied)"),
                {"applied": now()},
            )

        if not db.execute(
            text("SELECT 1 FROM schema_versions WHERE version=2")
        ).first():
            from .membership import company_key

            if "working_on_entry" not in {
                col["name"] for col in inspect(db).get_columns("careers")
            }:
                db.execute(
                    text(
                        "ALTER TABLE careers ADD COLUMN working_on_entry BOOLEAN NOT NULL DEFAULT FALSE"
                    )
                )
            old = db.execute(
                text("""
                SELECT p.id, p.title, p."user" FROM posts p
                JOIN boards b ON b.post=p.id LEFT JOIN post_details d ON d.post=p.id
                WHERE b.kind='review' AND d.post IS NULL ORDER BY p.id DESC
            """)
            ).all()
            for pid, title, uid in old:
                key = company_key(title or "")
                if (
                    key
                    and uid
                    and not db.execute(
                        text(
                            "SELECT 1 FROM post_details WHERE company=:k AND reviewer=:u"
                        ),
                        dict(k=key, u=uid),
                    ).first()
                ):
                    db.execute(
                        text(
                            "INSERT INTO post_details(post,company,reviewer) VALUES(:pid,:k,:u)"
                        ),
                        dict(pid=pid, k=key, u=uid),
                    )
            db.execute(
                text("INSERT INTO schema_versions(version,applied) VALUES(2,:t)"),
                dict(t=now()),
            )

        if not db.execute(
            text("SELECT 1 FROM schema_versions WHERE version=3")
        ).first():
            if "stage" not in {
                col["name"] for col in inspect(db).get_columns("careers")
            }:
                db.execute(
                    text(
                        "ALTER TABLE careers ADD COLUMN stage VARCHAR(12) NOT NULL DEFAULT ''"
                    )
                )
            db.execute(
                text("INSERT INTO schema_versions(version,applied) VALUES(3,:t)"),
                dict(t=now()),
            )

        if not db.execute(
            text("SELECT 1 FROM schema_versions WHERE version=4")
        ).first():
            if "staff_role" not in {
                col["name"] for col in inspect(db).get_columns("users")
            }:
                db.execute(text("ALTER TABLE users ADD COLUMN staff_role VARCHAR(16)"))
            db.execute(SiteSettings.__table__.insert().values(id=1))
            db.execute(
                text("INSERT INTO schema_versions(version,applied) VALUES(4,:t)"),
                dict(t=now()),
            )


def verified(path):
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        if (
            db.execute("PRAGMA quick_check").fetchone() != ("ok",)
            or db.execute("PRAGMA foreign_key_check").fetchone()
        ):
            raise RuntimeError("Yedek doğrulanamadı.")
        return {
            table: db.execute("SELECT COUNT(*) FROM " + table).fetchone()[0]
            for table in ("users", "posts")
        }


def backup(force=False):
    if engine.dialect.name != "sqlite":
        return None
    if BACKUPS.resolve().is_relative_to(Path("out").resolve()):
        raise RuntimeError("Yedekler web dizininde tutulamaz.")
    BACKUPS.mkdir(parents=True, exist_ok=True, mode=0o700)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d")
    target = BACKUPS / f"forum-{stamp}.sqlite3"
    if target.exists() and not force:
        return target
    temp = target.with_suffix(".partial")
    with (
        closing(engine.raw_connection()) as source,
        closing(sqlite3.connect(temp)) as dest,
    ):
        source.driver_connection.backup(dest, pages=128, sleep=0.05)
    temp.chmod(0o600)
    verified(temp)
    temp.replace(target)
    for old in sorted(BACKUPS.glob("forum-????????.sqlite3"), reverse=True)[DAYS:]:
        if old.stem[6:].isdigit():
            old.unlink()
    return target


def restore_new(source, dest):
    # Never overwrite a working database.
    counts = verified(source)
    with source.open("rb") as src, dest.open("xb") as out:
        shutil.copyfileobj(src, out)
    dest.chmod(0o600)
    if verified(dest) != counts:
        raise RuntimeError("Geri yükleme başarısız.")
    return counts


def clean():
    clock = now()
    from . import mail

    if mail.LOCAL:
        import re

        for path in (DATA / "mailbox").glob("*.txt"):
            if (
                re.fullmatch(r"(verify|reset|e[0-9]+)-[0-9a-f]{64}\.txt", path.name)
                and path.is_file()
                and path.stat().st_mtime <= clock - 600
            ):
                path.unlink(missing_ok=True)
    with Session.begin() as db:
        db.query(AppealPass).filter(AppealPass.expires <= clock).delete()
        db.query(RequestBucket).filter(RequestBucket.expires <= clock).delete()
        db.query(Login).filter(Login.expires <= clock).delete()
        db.query(Challenge).filter(Challenge.created <= clock - 600).delete()
        db.query(Note).filter(Note.created < clock - 90 * 86400).delete()
        expired = (
            select(Suspension.user)
            .join(User, User.id == Suspension.user)
            .where(Suspension.until <= clock, User.banned.is_(False))
        )
        db.query(Appeal).filter(Appeal.user.in_(expired)).delete(
            synchronize_session=False
        )
        db.query(Suspension).filter(Suspension.until <= clock).delete()


_startup_lock = threading.Lock()
_ready = False
_next_cleanup = 0.0


def prepare_function():
    """Do not depend on an always-running asyncio task in a serverless worker."""
    global _ready, _next_cleanup
    if _ready and time.monotonic() < _next_cleanup:
        return
    with _startup_lock:
        if not _ready:
            migrate()
            _ready = True
        if time.monotonic() >= _next_cleanup:
            _next_cleanup = time.monotonic() + 3600
            try:
                clean()
            except Exception:
                log.exception("Süreli kayıtların temizlenmesi başarısız")


async def schedule():
    while True:
        try:
            await asyncio.to_thread(clean)
            if os.getenv("AUTO_BACKUP", "1") == "1":
                await asyncio.to_thread(backup)
            if shutil.disk_usage(DATA).free < 500 * 1024 * 1024:
                log.warning("Veri diski için kalan alan 500 MB altında.")
        except Exception:
            log.exception("Yedekleme veya bakım başarısız")
        await asyncio.sleep(3600)


if __name__ == "__main__":
    import argparse

    cli = argparse.ArgumentParser()
    cli.add_argument("--restore", nargs=2, type=Path, metavar=("SOURCE", "NEW_PATH"))
    args = cli.parse_args()
    if engine.dialect.name != "sqlite":
        cli.error(
            "Bu yedekleme aracı SQLite içindir. PostgreSQL için sağlayıcı yedeğini veya pg_dump kullan."
        )
    if args.restore:
        print(restore_new(*args.restore))
    else:
        print(backup(force=True))
