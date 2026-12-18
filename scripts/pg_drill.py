"""Only exercise the disposable GitHub Actions database."""

import os
import secrets
import tempfile
from pathlib import Path

import psycopg
from psycopg import sql

from .pg_backup import EXCLUDE, backup, restore


def counts(database):
    with psycopg.connect(dbname=database) as conn:
        tables = conn.execute(
            "SELECT tablename FROM pg_tables WHERE schemaname='public'"
        ).fetchall()
        return {
            name: conn.execute(
                sql.SQL("SELECT count(*) FROM {}").format(sql.Identifier(name))
            ).fetchone()[0]
            for (name,) in tables
        }


def main():
    if not (
        os.getenv("GITHUB_ACTIONS") == "true"
        and os.getenv("PGHOST") == "127.0.0.1"
        and os.getenv("PGDATABASE") == "club_test"
    ):
        raise SystemExit("Sadece geçici CI veritabanı kullanılabilir.")
    with tempfile.TemporaryDirectory() as d:
        env = dict(os.environ, GNUPGHOME=d)
        path = Path(d) / "test.gpg"
        password = Path(d) / "pass"
        password.write_text(secrets.token_urlsafe(32))
        flags = [
            "--batch",
            "--pinentry-mode",
            "loopback",
            "--passphrase-file",
            str(password),
        ]
        expected = counts("club_test")
        assert expected["users"] > 0 and expected["posts"] > 0
        backup(path, env, flags)
        env["PGDATABASE"] = "club_restore_ci"
        restore(path, env, flags)
        assert counts("club_restore_ci") == {**expected, **dict.fromkeys(EXCLUDE, 0)}
        try:
            restore(path, env, flags)
        except ValueError as err:
            assert "boş değil" in str(err)
        else:
            raise AssertionError("Non-empty restore target should be rejected")
        print(
            "Encrypted restore OK. All table counts matched, sessions and challenges excluded."
        )


if __name__ == "__main__":
    main()
