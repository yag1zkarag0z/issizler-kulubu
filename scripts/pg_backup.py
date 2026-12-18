"""Encrypted offline PostgreSQL backup and isolated recovery rehearsal."""

import argparse
import os
import re
import subprocess
import sys
from getpass import getpass
from pathlib import Path

import psycopg
from psycopg.conninfo import conninfo_to_dict

EXCLUDE = (
    "appeal_passes",
    "logins",
    "session_details",
    "email_challenges",
    "request_buckets",
)


def connection(raw):
    info = conninfo_to_dict(raw)
    host = info.get("host", "")
    if (
        not host.endswith(".neon.tech")
        or "-pooler." in host
        or "," in host
        or not info.get("password")
        or not re.fullmatch(r"[A-Za-z0-9_-]+", info.get("dbname", ""))
        or info.get("sslmode") not in ("require", "verify-ca", "verify-full")
        or set(info)
        - {"host", "port", "dbname", "user", "password", "sslmode", "channel_binding"}
    ):
        raise ValueError("Neon panelinden havuzsuz, TLS etkin bağlantı adresini seç.")
    return info


def run_pipe(first, second, env, output=None):
    with subprocess.Popen(first, stdout=subprocess.PIPE, env=env) as source:
        try:
            subprocess.run(
                second, stdin=source.stdout, stdout=output, env=env, check=True
            )
        finally:
            source.stdout.close()
        if source.wait():
            raise RuntimeError("Kaynak okunamadı.")


def backup(path, env, gpg_flags=()):
    if path.suffix != ".gpg":
        raise ValueError("Şifreli dosyanın uzantısı .gpg olmalı.")
    with path.open("xb") as dest:
        try:
            run_pipe(
                [
                    "pg_dump",
                    "--no-password",
                    "--dbname",
                    env["PGDATABASE"],
                    "--format=custom",
                    "--schema=public",
                    *["--exclude-table-data=public." + t for t in EXCLUDE],
                ],
                ["gpg", *gpg_flags, "--symmetric", "--output", "-"],
                env,
                dest,
            )
        except BaseException:
            dest.close()
            path.unlink(missing_ok=True)
            raise


def restore(path, env, gpg_flags=()):
    if not re.fullmatch(r"club_restore_[a-z0-9_]+", env["PGDATABASE"]):
        raise ValueError("Yeni deneme veritabanının adı club_restore_ ile başlamalı.")
    # Authenticate the entire encrypted archive before any SQL is executed.
    decrypt = ["gpg", *gpg_flags, "--decrypt", str(path)]
    subprocess.run(decrypt, env=env, stdout=subprocess.DEVNULL, check=True)
    params = {
        k: env["PG" + k.upper()]
        for k in ("host", "port", "user", "password", "sslmode", "channel_binding")
        if "PG" + k.upper() in env
    }
    with psycopg.connect(dbname=env["PGDATABASE"], **params) as db:
        if db.execute(
            "SELECT EXISTS (SELECT 1 FROM pg_class WHERE relnamespace='public'::regnamespace)"
        ).fetchone()[0]:
            raise ValueError("Hedef boş değil.")
    run_pipe(
        decrypt,
        [
            "pg_restore",
            "--no-password",
            # A new database already has a public schema. Restore its contents only.
            "--schema=public",
            "--no-owner",
            "--no-acl",
            "--single-transaction",
            "--exit-on-error",
            "--dbname",
            env["PGDATABASE"],
        ],
        env,
    )


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("action", choices=["backup", "restore"])
    cli.add_argument("path", type=Path)
    args = cli.parse_args()
    info = connection(getpass("Neon bağlantısı (gizli) · ").strip())
    env = {k: v for k, v in os.environ.items() if not k.startswith("PG")}
    env.update(
        {"PG" + k.upper(): v for k, v in info.items() if k != "dbname"},
        PGDATABASE=info["dbname"],
    )
    print(args.action, info["host"], info["dbname"])
    if input("Hedef doğruysa ONAY yaz · ") != "ONAY":
        raise SystemExit("İptal edildi.")
    (backup if args.action == "backup" else restore)(args.path.resolve(), env)
    print("İşlem tamamlandı.")


if __name__ == "__main__":
    try:
        main()
    except ValueError as exc:
        sys.exit(str(exc))
    except (OSError, subprocess.SubprocessError, psycopg.Error, RuntimeError):
        sys.exit(
            "İşlem başarısız. Hedefi, dosyayı ve PostgreSQL ile GnuPG araçlarını kontrol et."
        )
