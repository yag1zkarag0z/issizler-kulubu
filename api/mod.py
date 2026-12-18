"""Grant/revoke moderator privileges from a trusted operator terminal."""

import argparse
import os
from getpass import getpass

from sqlalchemy.engine import make_url
from sqlalchemy.exc import SQLAlchemyError


def set_role(db, name, grant, email=None):
    from .models import POSTGRES, PROD, Challenge, LinkGoogle, Login, User, Verified

    user = db.query(User).filter_by(name=name).with_for_update().one_or_none()
    if (
        not user
        or ((PROD or POSTGRES) and not email)
        or (email and user.email != email)
    ):
        raise ValueError("Takma ad ve e-posta eşleşmedi.")
    if grant and (
        user.banned
        or not (
            db.get(Verified, user.id)
            or db.query(LinkGoogle).filter_by(user=user.id).first()
            or user.subject
        )
    ):
        raise ValueError("Aktif ve doğrulanmış bir hesap gerekli.")
    user.mod = grant
    db.query(Login).filter_by(user=user.id).delete()
    db.query(Challenge).filter_by(email=user.email).delete()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("username")
    parser.add_argument("--revoke", action="store_true")
    parser.add_argument("--neon", action="store_true")
    args = parser.parse_args()
    if args.neon:
        raw = getpass("Neon Production bağlantı adresi (gizli) · ").strip()
        try:
            url = make_url(raw)
        except (SQLAlchemyError, ValueError):
            raise SystemExit("Bağlantı adresi okunamadı.") from None
        if (
            url.drivername not in ("postgres", "postgresql", "postgresql+psycopg")
            or not (url.host or "").endswith(".neon.tech")
            or not url.database
            or not url.password
            or url.query.get("sslmode") not in ("require", "verify-full", "verify-ca")
            or not set(url.query).issubset({"sslmode", "channel_binding"})
        ):
            raise SystemExit(
                "Neon panelinden TLS etkin standart PostgreSQL adresini al."
            )
        os.environ.update(DATABASE_URL=raw, ENVIRONMENT="production")
    from .models import DB, POSTGRES, PROD, Session

    name = args.username.strip().lower()
    email = None
    if PROD or POSTGRES:
        print(
            "Hedef",
            DB.host,
            DB.database,
            "·",
            name,
            "·",
            "Yetkiyi kaldır" if args.revoke else "Yönetici yap",
        )
        email = getpass("Bu hesaba kayıtlı e-posta · ").strip().lower()
        if not email or input("Hedef doğruysa ONAY yaz · ") != "ONAY":
            raise SystemExit("İşlem iptal edildi.")
    try:
        with Session.begin() as db:
            set_role(db, name, not args.revoke, email)
    except ValueError as exc:
        raise SystemExit(str(exc)) from None
    except SQLAlchemyError:
        raise SystemExit("Bağlantı ve tablo erişimini kontrol et.") from None
    print("Yetki kaldırıldı" if args.revoke else "Yetki verildi", name)


if __name__ == "__main__":
    main()
