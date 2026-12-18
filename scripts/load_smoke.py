"""Small, offline mixed workload on a disposable SQLite database."""

from concurrent.futures import ThreadPoolExecutor
import os
import statistics
import tempfile
import time
from fastapi.testclient import TestClient


def run():
    with tempfile.TemporaryDirectory() as data:
        os.environ.update(
            ENVIRONMENT="test",
            DEMO="1",
            DATA_DIR=data,
            DATABASE_URL=f"sqlite:///{data}/load.db",
            SMTP_HOST="",
            RESEND_API_KEY="",
            TURNSTILE_SITE_KEY="",
            TURNSTILE_SECRET_KEY="",
            COGNITO_DOMAIN="",
            S3_BUCKET="",
            AUTO_BACKUP="0",
        )
        from api.main import app
        from api.models import engine
        from api.mail import mailbox

        def visit(index):
            samples = []
            with_client = TestClient(app)

            def request(method, route, body=None):
                started = time.perf_counter()
                response = with_client.request(method, "/api/" + route, json=body)
                response.raise_for_status()
                samples.append(
                    (
                        (time.perf_counter() - started) * 1000,
                        response.num_bytes_downloaded or len(response.content),
                    )
                )
                return response.json()

            try:
                name = f"deneme{index}"
                creds = dict(
                    email=f"{name}@example.com", name=name, password="Test123456!"
                )
                request("POST", "auth/register", creds)
                creds["code"] = mailbox(creds["email"], "verify").read_text()
                request("POST", "auth/register", creds)
                request("POST", "welcome", dict(action="search", months=index))
                post = request("POST", "posts", dict(body=f"Merhaba {index}"))
                request("POST", "posts", dict(body=f"Yanıt {index}", parent=post))
                request("PUT", f"posts/{post}", dict(vote=1))
                for _ in range(4):
                    for path in (
                        "home",
                        "posts?sort=personal",
                        "posts?q=mülakat",
                        f"posts/{post}",
                        "pulse",
                    ):
                        request("GET", path)
                return samples
            finally:
                with_client.close()

        start = time.perf_counter()
        cpu = time.process_time()
        try:
            with TestClient(app), ThreadPoolExecutor(max_workers=4) as pool:
                results = [row for task in pool.map(visit, range(4)) for row in task]
            times = [row[0] for row in results]
            print(
                f"{len(times)} requests OK, 4 clients, p50 {statistics.median(times):.0f} ms, "
                f"p95 {statistics.quantiles(times, n=100)[94]:.0f} ms, "
                f"elapsed {time.perf_counter() - start:.1f}s, CPU {time.process_time() - cpu:.1f}s, "
                f"{sum(row[1] for row in results)} response bytes"
            )
        finally:
            engine.dispose()


if __name__ == "__main__":
    run()
