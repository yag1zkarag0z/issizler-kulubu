"""Offline configuration review. Never prints credentials or contacts providers."""

from os import getenv
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import load_dotenv


def missing():
    load_dotenv()
    hosted = getenv("VERCEL_ENV") == "production"
    origin = urlsplit(
        getenv("PUBLIC_URL")
        or ("https://" + getenv("VERCEL_PROJECT_PRODUCTION_URL", "") if hosted else "")
    )

    issues = []
    if not hosted and getenv("ENVIRONMENT") != "production":
        issues.append("ENVIRONMENT=production")
    if not hosted and getenv("DEMO") != "0":
        issues.append("DEMO=0")
    if (
        origin.scheme != "https"
        or not origin.hostname
        or origin.hostname in ("localhost", "127.0.0.1")
        or origin.path not in ("", "/")
        or origin.query
        or origin.fragment
        or origin.username
    ):
        issues.append("PUBLIC_URL (HTTPS alan adı)")
    if hosted and not getenv("DATABASE_URL", "").startswith(
        ("postgres://", "postgresql://", "postgresql+psycopg://")
    ):
        issues.append("DATABASE_URL")
    if not getenv("RESEND_API_KEY", "").strip() and not getenv("SMTP_HOST", "").strip():
        issues.append("RESEND_API_KEY veya SMTP_HOST")
    for name in ("SITE_OPERATOR", "CONTACT_EMAIL", "PRIVACY_DETAILS", "SMTP_FROM"):
        if not getenv(name, "").strip() or (
            name in ["CONTACT_EMAIL", "SMTP_FROM"] and "@" not in getenv(name, "")
        ):
            issues.append(name)
    for a, b in [
        ("SMTP_USER", "SMTP_PASSWORD"),
        ("TURNSTILE_SITE_KEY", "TURNSTILE_SECRET_KEY"),
        ("GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET"),
    ]:
        if bool(getenv(a)) != bool(getenv(b)):
            issues.append(f"{a} + {b}")
    for key, default in [
        ("SMTP_PORT", "587"),
        ("SMTP_DAILY_LIMIT", "80"),
        ("BACKUP_RETENTION", "7"),
    ]:
        val = getenv(key, default)
        if not val.isdecimal() or not 1 <= int(val) <= 65535:
            issues.append(key)
    if not hosted and getenv("AUTO_BACKUP", "1") != "1":
        issues.append("AUTO_BACKUP=1 veya harici yedek planı")
    if not hosted and not Path("out/index.html").is_file():
        issues.append("npm run build")
    return issues


if __name__ == "__main__":
    errors = missing()
    for key in errors:
        print("Kontrol et ·", key)
    if errors:
        raise SystemExit(1)
    print(
        "Yerel ayar denetimi geçti. Dış bağlantıları ve geri yüklemeyi ayrıca doğrula."
    )
