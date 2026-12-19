import os
import tempfile

from fastapi.testclient import TestClient

temp = tempfile.TemporaryDirectory()
os.environ.update(
    DEMO="0",
    ENVIRONMENT="test",
    DATA_DIR=temp.name,
    COGNITO_DOMAIN="",
    GOOGLE_CLIENT_ID="\n123-test.apps.googleusercontent.com \r\n",
    GOOGLE_CLIENT_SECRET=" test-secret\n",
    SMTP_HOST="",
    RESEND_API_KEY="",
    TURNSTILE_SITE_KEY="",
    TURNSTILE_SECRET_KEY="",
    S3_BUCKET="",
    REDIS_URL="",
    AI_URL="",
    DATABASE_URL=os.getenv("TEST_DATABASE_URL", f"sqlite:///{temp.name}/test.db"),
)

import pytest

from api import mail
from api.main import app, limits
from api.models import Session, User, engine


@pytest.fixture(scope="session", autouse=True)
def setup():
    with TestClient(app):
        yield
    engine.dispose()
    temp.cleanup()


@pytest.fixture(autouse=True)
def reset_rate_limits():
    limits.clear()


def member(name):
    client = TestClient(app)
    credentials = dict(email=name + "@example.com", name=name, password="Test12345!")
    first = client.post("/api/auth/register", json=credentials)
    assert first.is_success and first.json()["pending"]
    code = mail.mailbox(credentials["email"], "verify").read_text()
    response = client.post("/api/auth/register", json={**credentials, "code": code})
    assert response.is_success, response.text
    return client, response.json()["id"]


def post(c, **kw):
    response = c.post(
        "/api/posts", json={"title": "İş ararken", "body": "Bir görüşme yaptım.", **kw}
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_auth_and_profile():
    c, uid = member("deneme")
    credentials = {"email": "deneme@example.com", "password": "Test12345!"}
    assert (
        c.post("/api/auth/register", json={**credentials, "name": "deneme"}).status_code
        == 409
    )
    assert c.put(
        "/api/profile",
        json=dict(
            name="deneme",
            bio="Üye",
            sector="Sağlık",
            job="Uzman",
            seeking="1 ay",
            level="",
            avatar="3",
        ),
    ).is_success
    public = c.get(f"/api/users/{uid}").json()
    assert public["bio"] == "Üye" and "email" not in public
    assert c.post("/api/logout").is_success
    assert (
        c.post("/api/posts", json={"title": "Demo", "body": "Deneme"}).status_code
        == 401
    )
    assert (
        c.post(
            "/api/auth/login", json={**credentials, "password": "Wrong1234"}
        ).status_code
        == 401
    )
    assert c.post("/api/auth/login", json=credentials).is_success
    assert (
        c.delete(
            "/api/account", headers={"origin": "https://other.invalid"}
        ).status_code
        == 403
    )
    assert c.delete("/api/account").is_success
    assert c.get(f"/api/users/{uid}").status_code == 404


def test_anonymous_and_interactions():
    a, uid = member("anonbir")
    b, bid = member("anoniki")
    pid = post(a, anon=True, category=7, body="Merhaba @anoniki")
    url = f"/api/posts/{pid}"
    assert b.get(url).json()[0]["user"] is None
    assert not b.get(f"/api/posts?author={uid}").json()["posts"]
    assert b.get("/api/posts?category=7&q=İş").json()["posts"][0]["id"] == pid
    assert b.get("/api/posts?category=8").json()["posts"] == []
    assert "anonbir" not in b.get("/api/inbox").text
    assert b.delete(url).status_code == 403
    assert b.put(url, json={"vote": 1, "saved": True}).is_success
    assert b.get("/api/posts?scope=saved").json()["posts"][0]["score"] == 1
    assert b.put(url, json={"vote": -1}).is_success
    assert a.get(url).json()[0]["score"] == -1
    reply = post(b, parent=pid)
    child = post(a, parent=reply, body="Bu da yanıtım.")
    content = b.get(url).json()
    assert content[0]["count"] == 2 and content[2]["parent"] == reply
    assert a.delete("/api/account").is_success
    assert (
        b.get(url).json()[0]["deleted"]
        and b.get(url).json()[1]["id"] == reply
        and b.get(f"/api/posts/{child}").status_code == 404
    )


def test_moderation():
    mod, mid = member("yetkili")
    a, _ = member("yazar")
    b, _ = member("okur")
    with Session.begin() as db:
        db.get(User, mid).mod = True
        db.get(User, mid).staff_role = "admin"
    pid = post(a)
    reply = post(b, parent=pid)
    assert b.post(f"/api/report/{pid}", json={"text": "Spam"}).is_success
    assert a.get("/api/reports").status_code == 403
    rid = mod.get("/api/reports").json()[0]["id"]
    assert b.post(f"/api/reports/{rid}?action=ban").status_code == 403
    assert mod.post(f"/api/reports/{rid}?action=ban").is_success
    assert a.get("/api/home").json()["me"] is None
    assert b.get(f"/api/posts/{reply}").status_code == 404
    assert mod.get("/api/reports").json() == []
    assert mod.get("/api/admin?q=yazar").json()["history"]
    assert mod.get("/api/admin").json()["removed"][0]["id"] == pid
    assert b.post(f"/api/admin/restore/{pid}").status_code == 403
    assert mod.post(f"/api/admin/restore/{pid}").is_success
    assert b.get(f"/api/posts/{reply}").is_success
    assert mod.get("/api/admin").json()["removed"] == []
    assert a.get("/api/home").json()["me"] is None


def test_poll_and_private_data():
    a, uid = member("kariyer")
    b, bid = member("ziyaretci")
    assert a.post(f"/api/follow/{bid}").is_success
    assert a.post(f"/api/message/{bid}", json={"text": "Selam!"}).status_code == 404
    assert b.get("/api/inbox").json()[0]["text"] == "kariyer seni takip etmeye başladı."
    day = a.get("/api/home").json()["poll"]["day"]
    url = f"/api/poll?day_id={day}&choice=1"
    assert a.post(url).is_success and a.post(url).status_code == 409
    assert a.get("/api/applications").status_code == 404
    assert a.post(
        "/api/salaries", json={"sector": "Tasarım", "job": "UX", "amount": 50000}
    ).is_success
    data = b.get("/api/insights").json()
    assert data["times"] == {} and "user" not in data["salaries"][0]


def test_timeline():
    a, aid = member("gunluk")
    b, bid = member("yeniden")
    c, _ = member("takipci")
    pid = post(a, title="", body="İş arıyorum #İşsizlikGünlüğü", anon=True)
    url = f"/api/posts/{pid}"
    assert "sticker" not in c.get(url).json()[0]
    assert (
        c.post("/api/posts", json={"body": "test", "sticker": "mesai"}).status_code
        == 422
    )
    assert c.put("/api/photo").status_code == 404
    assert c.post("/api/ai").status_code == 404
    assert ["#İşsizlikGünlüğü", 1] in c.get("/api/home").json()["trends"]
    assert (
        c.get("/api/posts", params={"q": "#işsizlikgünlüğü"}).json()["posts"][0]["id"]
        == pid
    )
    assert a.put(url, json={"repost": True}).status_code == 422

    assert b.put(url, json={"repost": True}).status_code == 422
    assert c.post(f"/api/follow/{bid}").is_success
    assert not c.get("/api/posts?scope=following&sort=new").json()["posts"]
    assert not c.get(f"/api/posts?author={aid}").json()["posts"]
    assert not c.get(f"/api/posts?author={bid}").json()["posts"]
    other = post(b, body="Bugün iş buldum")
    posts = c.get("/api/posts?scope=following").json()["posts"]
    assert (
        posts[0]["id"] == other and "reposts" not in posts[0] and "poll" not in posts[0]
    )


def test_post_poll():
    from api.models import PostPoll, PostBallot

    a, uid = member("anketci")
    b, bid = member("oyveren")
    for options in [
        ["tek"],
        ["evet", " "],
        ["EVET", "evet"],
        ["İyi", "iyi"],
        ["x" * 61, "y"],
        list("abcde"),
    ]:
        assert (
            a.post(
                "/api/posts",
                json={"body": "Bu ay mülakata girdin mi?", "poll": options},
            ).status_code
            == 422
        )
    pid = post(a, body="Bu ay mülakata girdin mi?", poll=[" Evet ", "Hayır"], anon=True)
    url = f"/api/posts/{pid}"
    vote = url + "/poll?choice="
    assert TestClient(app).post(vote + "0").status_code == 401
    assert (
        a.post(
            "/api/posts", json={"body": "cevap", "parent": pid, "poll": ["a", "b"]}
        ).status_code
        == 422
    )
    assert b.post(vote + "2").status_code == 422
    assert b.post(vote + "1").json() == {
        "choice": 1,
        "options": ["Evet", "Hayır"],
        "counts": [0, 1],
    }
    assert b.post(vote + "0").status_code == 409
    assert a.get(url).json()[0]["poll"]["choice"] is None
    assert a.post(vote + "0").json()["counts"] == [1, 1]
    item = b.get("/api/posts?sort=new").json()["posts"][0]
    assert item["user"] is None and item["poll"]["choice"] == 1
    assert b.delete("/api/account").is_success
    assert a.get(url).json()[0]["poll"]["counts"] == [1, 0]
    assert a.delete(url).is_success
    with Session() as db:
        assert not db.get(PostPoll, pid)
        assert db.query(PostBallot).filter_by(post=pid).count() == 0


def test_account_security():
    name = "mailtest"
    email = name + "@example.com"
    c = TestClient(app)
    creds = dict(name=name, email=email, password="Test12345!")
    assert (
        c.post("/api/auth/register", json={**creds, "website": "bot"}).status_code
        == 422
    )
    assert c.post("/api/auth/register", json=creds).json()["pending"]
    assert c.get("/api/home").json()["me"] is None
    code = mail.mailbox(email, "verify").read_text()
    assert (
        c.post("/api/auth/register", json={**creds, "code": "bad"}).status_code == 400
    )
    assert c.post("/api/auth/register", json={**creds, "code": code}).is_success
    other = TestClient(app)
    assert other.post("/api/auth/login", json=creds).is_success
    assert (
        c.post(
            "/api/access/change", json={"current": "wrong", "password": "newPassword"}
        ).status_code
        == 400
    )
    assert c.post(
        "/api/access/change",
        json={"current": creds["password"], "password": "newPassword"},
    ).is_success
    assert other.get("/api/home").json()["me"] is None
    assert c.get("/api/home").json()["me"]["name"] == name
    assert (
        other.post("/api/access/forgot", json={"email": email}).json()
        == other.post("/api/access/forgot", json={"email": "nobody@example.com"}).json()
    )
    code = mail.mailbox(email, "reset").read_text()
    data = dict(email=email, password="AfterReset123", code=code)
    assert other.post("/api/access/reset", json=data).is_success
    assert other.post("/api/access/reset", json=data).status_code == 400
    assert c.get("/api/home").json()["me"] is None
    assert (
        c.post("/api/auth/login", json={**creds, "password": "newPassword"}).status_code
        == 401
    )
    assert c.post("/api/auth/login", json=data).is_success


def test_safety_filters():
    a, aid = member("engelbir")
    b, bid = member("engeliki")
    assert a.post(f"/api/follow/{bid}").is_success
    pid = post(b, body="Merhaba @engelbir şimdi iş arıyorum.")
    url = f"/api/filters/{bid}?mode="
    assert a.put(url + "mute").is_success
    assert a.get("/api/inbox").json() == []
    assert not a.get("/api/posts?scope=following").json()["posts"]
    assert b.get(f"/api/users/{aid}").is_success
    assert a.get("/api/filters").json()[0]["mode"] == "mute"
    assert a.put(url + "clear").is_success
    assert a.get("/api/posts?scope=following").json()["posts"][0]["id"] == pid
    assert a.put(url + "block").is_success
    assert b.get(f"/api/users/{aid}").status_code == 404
    assert b.post(f"/api/follow/{aid}").status_code == 403
    assert a.get(f"/api/posts/{pid}").status_code == 404
    assert a.post("/api/posts", json=dict(parent=pid, body="hey")).status_code == 404
    assert not b.get("/api/posts?q=engelbir").json()["users"]
    assert a.get("/api/home").json()["following"] == []
    assert a.put(url + "clear").is_success


def test_club_features():
    from api.community import today, timedelta

    a, aid = member("kulupbir")
    b = TestClient(app)
    start = today() - timedelta(days=104)
    url = f"/api/users/{aid}"
    assert a.put("/api/career", json={"start": "2999-01-01"}).status_code == 422
    assert a.put(
        "/api/career", json={"start": str(start), "graduate": True, "interviews": 10}
    ).is_success
    user = b.get(url).json()
    assert user["days"] == 104 and len(user["badges"]) == 3 and "start" not in user
    assert a.post("/api/career/found").json()["employed"]
    assert b.get(url).json()["days"] == 104
    assert a.post("/api/career/restart").json()["days"] == 0
    pid = post(
        a, board="review", rating=4, title="Örnek şirket", body="Mülakat iyi geçti."
    )
    post(a, board="rejection", body="Başvurun için teşekkürler.")
    item = b.get("/api/posts?board=review&q=örnek").json()["posts"][0]
    assert item["id"] == pid and item["user"] is None and item["board"]["rating"] == 4
    assert b.get("/api/posts?board=rejection").json()["posts"][0]["user"] is None
    assert b.get("/api/posts?author=" + str(aid)).json()["posts"] == []
    assert (
        a.post(
            "/api/posts", json=dict(body="test", rating=9, board="review")
        ).status_code
        == 422
    )


def test_panel_and_rate_limit():
    from api.models import Suspension, now

    a, aid = member("panelmod")
    b, bid = member("paneluye")
    with Session.begin() as db:
        db.get(User, aid).mod = True
    assert b.get("/api/admin").status_code == 403
    assert a.get("/api/admin?q=paneluye").json()["members"][0]["id"] == bid
    reason = dict(days=1, reason="Aşırı spam")
    assert a.post(f"/api/admin/{aid}", json=reason).status_code == 400
    assert a.post(f"/api/admin/{bid}", json=reason).is_success
    assert b.get("/api/home").json()["me"] is None
    creds = {"email": "paneluye@example.com", "password": "Test12345!"}
    assert b.post("/api/auth/login", json=creds).status_code == 403
    with Session.begin() as db:
        db.get(Suspension, bid).until = now() - 1
    assert b.post("/api/auth/login", json=creds).is_success
    assert a.get("/api/admin").json()["history"][0]["target"] == "paneluye"
    for i in range(7):
        post(b, body=f"metin {i}")
    assert b.post("/api/posts", json={"body": "sınır"}).status_code == 429


def test_timeline_batches_and_new_post_signal():
    from api.models import Post

    reader, _ = member("batchreader")
    writer, uid = member("batchwriter")
    with Session.begin() as db:
        db.add_all(
            Post(user=uid, body=f"Akış {i}", base_score=50 if i < 20 else 0)
            for i in range(23)
        )
    path = f"/api/posts?q=batchwriter"
    first = reader.get(path).json()
    mark = first["latest"]
    assert first["more"] and mark > max(p["id"] for p in first["posts"])
    pulse = f"/api/pulse?after={mark}"
    assert not reader.get(pulse).json()["fresh"]
    post(writer, parent=mark, body="Bu bir yorum.")
    assert not reader.get(pulse).json()["fresh"]
    with Session.begin() as db:
        db.add_all(Post(user=uid, body=f"Yeni {i}") for i in range(22))
    assert reader.get(pulse).json()["fresh"]
    new = reader.get(path + f"&after={mark}").json()
    assert new["more"] and len(new["posts"]) == 20
    rest = reader.get(path + "&after=" + str(new["posts"][0]["id"])).json()
    assert not rest["more"] and len(rest["posts"]) == 2
    old = reader.get(path + f"&through={mark}&offset=20").json()
    assert not old["more"] and len(old["posts"]) == 3
    assert (
        len({p["id"] for part in (first, new, rest, old) for p in part["posts"]}) == 45
    )
    assert reader.put(f"/api/filters/{uid}?mode=mute").is_success
    assert not reader.get(pulse).json()["fresh"]
    assert not reader.get(path + f"&after={mark}").json()["posts"]


def test_rolling_post_limit_includes_deleted_posts_and_comments(monkeypatch):
    from api.models import RequestBucket, now
    from api.protection import post_slots

    c, uid = member("postlimit")
    clock = now()
    monkeypatch.setattr("api.main.now", lambda: clock)
    pid = post(c)
    assert c.post("/api/posts", json={"body": "Bir görüşme yaptım."}).status_code == 409
    for i in range(6):
        reply = post(c, parent=pid, body=f"Yanıt {i}")
        assert c.delete(f"/api/posts/{reply}").is_success
    clock += 59
    assert c.post("/api/posts", json={"body": "Sınır"}).status_code == 429
    clock += 1
    assert post(c, body="Yeni hak")
    assert c.delete("/api/account").is_success
    with Session() as db:
        assert (
            not db.query(RequestBucket)
            .filter(RequestBucket.key.in_(post_slots(uid)))
            .first()
        )


def test_code_expiry_and_attempts(monkeypatch):
    clock = mail.now()
    monkeypatch.setattr(mail, "now", lambda: clock)
    c = TestClient(app)
    email = "expire@example.com"
    d = dict(email=email, password="testpass", name="expire")
    r = c.post("/api/auth/register", json=d)
    assert r.json()["pending"]
    code = mail.mailbox(email, "verify").read_text()
    for _ in range(5):
        assert (
            c.post("/api/auth/register", json={**d, "code": "wrong"}).status_code == 400
        )
    assert c.post("/api/auth/register", json={**d, "code": code}).status_code == 400
    clock += 61
    c.post("/api/auth/register", json=d)
    code = mail.mailbox(email, "verify").read_text()
    clock += 601
    assert c.post("/api/auth/register", json={**d, "code": code}).status_code == 400


def test_smtp_and_limit(monkeypatch):
    from unittest.mock import MagicMock

    smtp = MagicMock()
    monkeypatch.setattr(mail, "LOCAL", False)
    monkeypatch.setattr(mail, "HOST", "smtp.example.com")
    monkeypatch.setattr(mail, "SENDER", "club@example.com")
    monkeypatch.setattr(mail, "DAILY_LIMIT", 1)
    monkeypatch.setenv("SMTP_PORT", "587")
    monkeypatch.setattr(mail.smtplib, "SMTP", smtp)
    c = TestClient(app)
    data = dict(name="smtpuser", email="smtp@example.com", password="testpass")
    assert c.post("/api/auth/register", json=data).json()["pending"]
    assert c.post("/api/auth/register", json=data).is_success
    connection = smtp.return_value.__enter__.return_value
    connection.starttls.assert_called_once()
    connection.send_message.assert_called_once()
    assert str(connection.send_message.call_args.args[0]["To"]) == data["email"]
    data["email"] = "capped@example.com"
    assert c.post("/api/auth/register", json=data).status_code == 429


def test_welcome_network_and_settings():

    a, uid = member("surveyuser")
    b, bid = member("surveyother")
    assert a.get("/api/home").json()["welcome"]
    assert (
        a.post("/api/welcome", json=dict(action="search", months=-1)).status_code == 422
    )
    assert a.post(
        "/api/welcome", json=dict(action="search", months=6, graduate=True)
    ).json()["saved"]
    assert not a.post("/api/welcome", json=dict(action="search", months=1)).json()[
        "saved"
    ]
    home = a.get("/api/home").json()
    assert not home["welcome"] and 180 <= home["me"]["days"] <= 185
    assert "days" not in b.get(f"/api/users/{uid}").json()
    assert b.post("/api/welcome", json={"action": "skip"}).is_success
    assert not b.get("/api/home").json()["welcome"]
    assert a.put(
        "/api/settings",
        json=dict(career=True, details=False, network=False, follows=False),
    ).is_success
    assert b.get(f"/api/users/{uid}").json()["days"] == home["me"]["days"]
    assert b.post(f"/api/follow/{uid}").is_success
    assert a.get("/api/pulse").json()["alerts"] == 0
    assert a.get(f"/api/network/{uid}?kind=followers").json()[0]["id"] == bid
    assert b.get(f"/api/network/{uid}?kind=followers").status_code == 403
    assert a.get(f"/api/network/{uid}?kind=suggestions").is_success
    total = b.get("/api/insights").json()["summary"]["found"]
    assert b.post("/api/career/found").is_success
    assert b.get("/api/insights").json()["summary"]["found"] == total


def test_sessions_and_email():
    a, uid = member("sessionuser")
    c = TestClient(app)
    auth = dict(email="sessionuser@example.com", password="Test12345!")
    assert c.post("/api/auth/login", json=auth).is_success
    sessions = a.get("/api/sessions").json()
    old = next(x for x in sessions if not x["current"])
    assert a.delete("/api/sessions/" + old["id"]).is_success
    assert c.get("/api/home").json()["me"] is None
    data = dict(email="freshmail@example.com", password=auth["password"])
    assert a.post("/api/access/email", json=data).json()["pending"]
    code = mail.mailbox(data["email"], f"e{uid}").read_text()
    assert a.post("/api/access/email", json={**data, "code": code}).is_success
    assert a.get("/api/export").json()["profile"]["email"] == data["email"]
    assert c.post("/api/auth/login", json=auth).status_code == 401
    assert c.post("/api/auth/login", json=data).is_success


def test_revision_timed_poll_and_deletion():
    from api.models import PostDetail, now

    a, uid = member("editfirst")
    b, bid = member("editreply")
    pid = post(a, body="Anket sorusu", poll=["a", "b"], duration=1)
    path = f"/api/posts/{pid}"
    assert b.patch(path, json={"body": "Ekle"}).status_code == 403
    assert a.patch(path, json={"body": "Değiştir"}).is_success
    assert b.post(path + "/poll?choice=1").json()["deadline"] > now()
    assert a.patch(path, json={"body": "Yeni soru"}).status_code == 409
    with Session.begin() as db:
        db.get(PostDetail, pid).deadline = now() - 1
    assert a.post(path + "/poll?choice=0").status_code == 409
    rid = post(b, parent=pid, body="Yanıtım")
    assert b.patch(f"/api/posts/{rid}", json={"body": "Son hal"}).is_success
    assert a.get(f"/api/posts?scope=comments&author={bid}").json()["posts"][0]["edited"]
    assert a.delete(path).is_success
    thread = b.get(path).json()
    assert (
        thread[0]["deleted"]
        and "poll" not in thread[0]
        and thread[1]["body"] == "Son hal"
    )


def test_user_ticket_and_aggregates():
    a, uid = member("reportmember")
    b, bid = member("badmember")
    m, mid = member("moderateit")
    with Session.begin() as db:
        db.get(User, mid).mod = True
    assert a.post(f"/api/complaints/{bid}", json={"reason": "Hakaret"}).is_success
    tid = m.get("/api/admin").json()["tickets"][0]["id"]
    assert b.post(f"/api/tickets/{tid}?action=warn").status_code == 403
    assert m.post(f"/api/tickets/{tid}?action=warn").is_success
    assert a.get("/api/pulse").json()["alerts"] == 1
    for client, rating, name in [(a, 3, "Test Firma"), (b, 5, "test firma")]:
        post(
            client,
            board="review",
            title=name,
            rating=rating,
            body="Görüşme güzel geçti.",
        )
    assert (
        a.post(
            "/api/posts",
            json={
                "board": "review",
                "rating": 1,
                "title": "TEST FİRMA",
                "body": "ikinci defa",
            },
        ).status_code
        == 409
    )
    assert (
        a.post(
            "/api/posts", json={"board": "rejection", "body": "name@example.com"}
        ).status_code
        == 422
    )
    assert any(
        x["rating"] == 4 and x["count"] == 2
        for x in a.get("/api/insights").json()["reviews"]
    )
    assert a.get("/api/posts?sort=personal").is_success


@pytest.mark.skipif(engine.dialect.name != "sqlite", reason="Local SQLite snapshot")
def test_snapshot_round_trip(tmp_path, monkeypatch):
    from api import maintenance

    monkeypatch.setattr(maintenance, "BACKUPS", tmp_path / "backup")
    path = maintenance.backup()
    assert maintenance.restore_new(path, tmp_path / "new.db") == maintenance.verified(
        path
    )
    with pytest.raises(FileExistsError):
        maintenance.restore_new(path, tmp_path / "new.db")
    assert TestClient(app).get("/api/health").is_success


def test_neon_connection_config():
    from api.models import database_url

    url = database_url(
        "postgresql://example:a%40b@db-pooler.eu-central-1.aws.neon.tech/forum?channel_binding=require"
    )
    assert url.drivername == "postgresql+psycopg"
    assert url.password == "a@b"
    assert url.query == {"channel_binding": "require", "sslmode": "require"}
    with pytest.raises(RuntimeError):
        database_url("postgresql://example@db.neon.tech/db?sslmode=disable")


def test_database_restart_and_admin_post():
    from api.maintenance import migrate
    from sqlalchemy import inspect
    from api.models import Base

    a, uid = member("forumoperator")
    with Session.begin() as db:
        db.get(User, uid).mod = True
    assert a.get("/api/admin").is_success
    pid = post(a, body="Yönetici gönderisi")
    engine.dispose()
    migrate()
    assert set(Base.metadata.tables).issubset(inspect(engine).get_table_names())
    entry = TestClient(app).get(f"/api/posts/{pid}").json()[0]
    assert entry["user"]["mod"] and entry["body"] == "Yönetici gönderisi"
    assert a.delete("/api/account").is_success
    assert a.get("/api/live").is_success and a.get("/api/health").is_success


def test_already_working_does_not_inflate_jobs():
    a, _ = member("workinguser")

    def jobs():
        return a.get("/api/insights").json()["summary"]["jobs"]

    before = jobs()
    assert a.post("/api/welcome", json={"action": "working", "share": True}).is_success
    assert a.get("/api/home").json()["me"]["workingOnEntry"]
    assert jobs() == before
    assert a.post("/api/career/restart").is_success
    assert a.post("/api/career/found").is_success
    assert jobs() == before + 1


def test_google_mock_and_conflict(monkeypatch):
    import jwt
    import httpx
    from types import SimpleNamespace
    from urllib.parse import parse_qs, urlsplit

    requester = TestClient(app, follow_redirects=False)
    initial = requester.get("/api/google")
    params = parse_qs(urlsplit(initial.headers["location"]).query)
    assert params["client_id"] == ["123-test.apps.googleusercontent.com"]
    assert "client_secret" not in params
    assert params["code_challenge_method"] == ["S256"]
    claims = dict(
        sub="google-test-1",
        email="google_user@example.com",
        email_verified=True,
        nonce=params["nonce"][0],
    )

    def token(*args, **kwargs):
        assert kwargs["data"]["client_id"] == params["client_id"][0]
        assert kwargs["data"]["client_secret"] == "test-secret"
        return httpx.Response(
            200, json={"id_token": "test"}, request=httpx.Request("POST", args[0])
        )

    monkeypatch.setattr(httpx, "post", token)
    monkeypatch.setattr(
        jwt,
        "PyJWKClient",
        lambda *a, **kw: SimpleNamespace(
            get_signing_key_from_jwt=lambda tok: SimpleNamespace(key="test")
        ),
    )
    monkeypatch.setattr(jwt, "decode", lambda *a, **kw: claims)
    callback = "/api/google/callback?code=code&state="
    assert requester.get(callback + "bad").headers["location"] == "/?login=failed"
    assert requester.get(callback + params["state"][0]).headers["location"] == "/"
    assert requester.get("/api/home").json()["welcome"]
    requester.post("/api/logout")
    initial = requester.get("/api/google")
    params = parse_qs(urlsplit(initial.headers["location"]).query)
    claims.update(sub="google-test-2", nonce=params["nonce"][0])
    assert (
        requester.get(callback + params["state"][0]).headers["location"]
        == "/?login=existing"
    )
    assert requester.get("/api/home").json()["me"] is None

    from api.mod import set_role
    from api.models import SiteSettings

    def google_return():
        uri = requester.get("/api/google").headers["location"]
        p = parse_qs(urlsplit(uri).query)
        claims.update(nonce=p["nonce"][0])
        return requester.get(callback + p["state"][0]).headers["location"]

    with Session.begin() as db:
        db.get(SiteSettings, 1).registrations = False
        name = db.query(User).filter_by(email=claims["email"]).one().name
        set_role(db, name, True, claims["email"], "founder")
    try:
        claims.update(email="newgoogle@example.com")
        assert google_return() == "/?login=closed"
        claims.update(sub="google-test-1", email="google_user@example.com")
        assert google_return() == "/"
        assert requester.get("/api/home").json()["me"]["role"] == "founder"
        with Session.begin() as db:
            set_role(db, name, False, claims["email"], "founder")
            db.query(User).filter_by(name=name).one().banned = True
        assert google_return() == "/?itiraz"
        assert requester.get("/api/appeal").is_success
        assert requester.get("/api/admin").status_code == 401
    finally:
        with Session.begin() as db:
            db.get(SiteSettings, 1).registrations = True
            db.query(User).filter_by(name=name).delete()


def test_long_thread_and_anonymous_filters():
    from api.models import Post

    a, uid = member("threadmember")
    b, bid = member("threadreader")
    root = post(b, body="Yorum zinciri")
    ids = []
    with Session.begin() as db:
        parent = root
        for i in range(48):
            item = Post(
                user=uid,
                parent=parent,
                root=root,
                category=1,
                body=f"Yanıt {i}",
                anon=True,
            )
            db.add(item)
            db.flush()
            parent = item.id
            ids.append(parent)
    assert len(b.get(f"/api/posts/{root}").json()) == 41
    assert len(b.get(f"/api/posts/{root}?offset=40").json()) == 9
    assert b.get(f"/api/posts/{parent}").json()[-1]["id"] == parent
    assert b.put(f"/api/filters/{uid}?mode=block").is_success
    assert b.get(f"/api/posts/{parent}").json()[-1]["user"] is None
    assert not b.get(f"/api/posts?author={uid}&scope=comments").json()["posts"]


def test_daily_boards_and_anonymous_spotlight(monkeypatch):
    from api import main, daily
    from api.models import Post

    a, _ = member("gununsorusu")
    b, _ = member("kulupokuru")
    d = main.day()
    club = a.get("/api/home").json()["club"]
    assert club["discussion"]["period"] == d
    monday = club["interview"]["period"]
    assert monday <= d < monday + 7
    assert daily.prompt("interview", monday + 6) == club["interview"]
    assert daily.prompt("interview", monday + 7)["text"] != club["interview"]["text"]
    for kind in ("discussion", "interview"):
        prompt = club[kind]
        data = dict(board=kind, body="Yanıt " + kind, prompt_period=prompt["period"])
        assert (
            a.post(
                "/api/posts", json={**data, "prompt_period": prompt["period"] - 1}
            ).status_code
            == 409
        )
        pid = post(a, **data)
        item = b.get("/api/posts?board=" + kind).json()["posts"][0]
        assert item["title"] == prompt["text"] and item["id"] == pid
        assert item["user"]["name"] == "gununsorusu"
    pid = post(a, board="confession", anon=False, body="Bir itirafım var.")
    confession = b.get(f"/api/posts/{pid}").json()[0]
    assert confession["user"] is None and confession["category"] == 11
    assert (
        a.post(
            "/api/posts", json=dict(board="confession", body="a@example.com")
        ).status_code
        == 422
    )
    pid = post(a, board="rejection", body="Pozisyonumuz doldu.")
    with Session() as db:
        db.get(Post, pid).created = daily.midnight(d) - 1
        db.commit()
    assert b.get("/api/home").json()["club"]["rejection"] == dict(
        id=pid, text="Pozisyonumuz doldu."
    )
    assert a.delete(f"/api/posts/{pid}").is_success
    assert (b.get("/api/home").json()["club"]["rejection"] or {}).get("id") != pid
    monkeypatch.setattr(main, "day", lambda: d + 7)
    for kind in ("discussion", "interview"):
        assert not b.get("/api/posts?board=" + kind).json()["posts"]


def test_club_pulse_privacy_and_stage():
    from api.models import Career
    from api.community import today
    from datetime import timedelta

    a, uid = member("asamatesti")
    b, _ = member("asamaokuru")
    assert a.post("/api/welcome", json=dict(action="search", months=3)).is_success
    data = dict(stage="interview", start=str(today() - timedelta(days=70)))
    assert a.put("/api/career", json=data).is_success
    pid = post(a)

    def author():
        return b.get(f"/api/posts/{pid}").json()[0]["user"]

    assert "stage" not in author() and "days" not in author()
    assert a.put("/api/settings", json=dict(career=True)).is_success
    assert author()["stage"] == "interview" and author()["days"] == 70

    def jobs():
        return b.get("/api/home").json()["club"]["jobs"]

    def insights():
        data = b.get("/api/insights").json()["summary"]
        return data["found"], data["jobs"]

    before = jobs()
    total, week = insights()
    assert a.post("/api/career/found").json()["stage"] == ""
    assert jobs() == before + 1
    assert insights() == (total + 1, week + 1)
    with Session.begin() as db:
        db.get(User, uid).banned = True
    assert insights() == (total, week) and jobs() == before
    with Session.begin() as db:
        db.get(User, uid).banned = False
    assert a.put("/api/settings", json=dict(career=False)).is_success
    assert insights() == (total, week)
    assert jobs() == before
    assert a.post("/api/career/restart").json()["stage"] == ""
    assert a.put("/api/career", json=dict(stage="fake")).status_code == 422
    with Session() as db:
        from api import daily, main

        # Isolate the sample within an uncommitted transaction.
        db.query(Career).delete()
        for i in range(5):
            u = User(name=f"pulse{i}", email=f"pulse{i}@example.com")
            db.add(u)
            db.flush()
            db.add(Career(user=u.id, start=str(today() - timedelta(days=10 + i))))
            db.flush()
            mean = daily.summary(db, main.day())["average"]
            assert mean == (12 if i == 4 else None)
        db.rollback()


def test_notifications_read_individually():
    a, _ = member("notalan")
    b, _ = member("notyazan")
    pid = post(a)
    post(b, parent=pid, body="İlk yanıt.")
    post(b, parent=pid, body="İkinci yanıt.")
    first, second = a.get("/api/inbox").json()
    assert not first["seen"] and not second["seen"]
    path = "/api/read?note_id=" + str(first["id"])
    assert b.post(path).is_success
    assert a.get("/api/pulse").json()["alerts"] == 2
    assert a.post(path).is_success
    assert a.get("/api/pulse").json()["alerts"] == 1
    assert a.get("/api/inbox").json()[0]["seen"]
    assert a.post("/api/read").is_success
    assert a.get("/api/pulse").json()["alerts"] == 0


def test_private_link_preview():
    client, _ = member("onizleme")
    guest = TestClient(app)
    public = post(client, body="Açık gönderi")
    secret = post(client, body="Anonim metin", anon=True)
    reply = post(client, parent=public, body="Yanıt metni")

    def preview(pid):
        result = guest.get(f"/internal/preview/{pid}")
        assert result.headers["Cache-Control"] == "no-store"
        return result.json()

    assert preview(public)["description"] == "Açık gönderi"
    assert preview(public)["url"].endswith(f"?gonderi={public}")
    fallback = preview(0)
    assert preview(secret) == preview(reply) == preview(9999999999999999) == fallback
    assert client.delete(f"/api/posts/{public}").is_success
    assert preview(public) == fallback
    assert guest.get(f"/api/internal/preview/{secret}").status_code == 404


def test_function_startup_is_lazy_and_retention_repeats(monkeypatch):
    from api import maintenance

    calls = []
    monkeypatch.setattr(maintenance, "_ready", False)
    monkeypatch.setattr(maintenance, "_next_cleanup", 0)
    monkeypatch.setattr(maintenance, "migrate", lambda: calls.append("schema"))
    monkeypatch.setattr(maintenance, "clean", lambda: calls.append("cleanup"))
    maintenance.prepare_function()
    maintenance.prepare_function()
    assert calls == ["schema", "cleanup"]
    monkeypatch.setattr(maintenance, "_next_cleanup", 0)
    maintenance.prepare_function()
    assert calls == ["schema", "cleanup", "cleanup"]


def test_moderator_verification_and_second_factor(monkeypatch):
    from api.mod import set_role
    from api import auth
    from api.models import Verified

    name = "ownercheck"
    email = name + "@example.com"
    c, uid = member(name)
    with Session.begin() as db:
        with pytest.raises(ValueError):
            set_role(db, name, True, "wrong@example.com")
        set_role(db, name, True, email)
    assert c.get("/api/home").json()["me"] is None
    monkeypatch.setattr(auth, "PROD", True)
    c = TestClient(app, base_url="https://testserver")
    data = {"email": email, "password": "Test12345!"}
    assert c.post("/api/auth/login", json=data).json()["pending"]
    assert c.get("/api/admin").status_code == 401
    code = mail.mailbox(email, "verify").read_text()
    assert c.post("/api/auth/login", json={**data, "code": code}).is_success
    assert c.get("/api/admin").is_success
    with Session.begin() as db:
        set_role(db, name, False, email)
        db.query(Verified).filter_by(user=uid).delete()
        with pytest.raises(ValueError):
            set_role(db, name, True, email)
    assert c.get("/api/admin").status_code == 401


def test_resend_budget_preview_and_failure(monkeypatch):
    import httpx
    from unittest.mock import Mock
    from api.models import Challenge, MailBudget

    with Session.begin() as db:
        db.query(MailBudget).delete()
    monkeypatch.setattr(mail, "LOCAL", False)
    monkeypatch.setattr(mail, "SENDER", "test@example.com")
    monkeypatch.setattr(mail, "RESEND_KEY", "test-key")
    monkeypatch.setattr(mail, "DAILY_LIMIT", 8)
    send = Mock(
        return_value=httpx.Response(
            200, request=httpx.Request("POST", "https://api.resend.com/emails")
        )
    )
    monkeypatch.setattr(httpx, "post", send)
    c = TestClient(app)
    data = dict(name="resenduser", email="resenduser@example.com", password="Password1")
    monkeypatch.setattr(mail, "PREVIEW", True)
    assert c.post("/api/auth/register", json=data).status_code == 503
    send.assert_not_called()
    monkeypatch.setattr(mail, "PREVIEW", False)
    send.side_effect = httpx.TimeoutException("private-provider-message")
    assert c.post("/api/auth/register", json=data).status_code == 503
    with Session() as db:
        assert not db.get(Challenge, (data["email"], "verify"))
    send.side_effect = None
    response = c.post("/api/auth/register", json=data)
    assert response.json() == dict(pending=True, local=False)
    assert send.call_args.args[0] == "https://api.resend.com/emails"
    assert send.call_args.kwargs["headers"]["Authorization"] == "Bearer test-key"
    assert send.call_args.kwargs["json"]["to"] == [data["email"]]
    assert c.post("/api/auth/register", json=data).is_success and send.call_count == 2
    with Session.begin() as db:
        db.query(MailBudget).update({"attempts": 7})
    assert (
        c.post(
            "/api/auth/register", json={**data, "email": "other@example.com"}
        ).status_code
        == 429
    )
    with Session.begin() as db:
        mail.reserve_mail(db, mail.now(), priority=True)
        from fastapi import HTTPException

        with pytest.raises(HTTPException) as exc:
            mail.reserve_mail(db, mail.now(), priority=True)
        assert exc.value.status_code == 429
        db.query(MailBudget).delete()


def test_bot_protection(monkeypatch):
    from api import auth, protection
    from urllib.parse import urlsplit
    from unittest.mock import Mock
    import httpx

    c, _ = member("botcheck")
    monkeypatch.setattr(protection, "SITE_KEY", "public")
    monkeypatch.setattr(protection, "SECRET", "private-credential")
    home = c.get("/api/home")
    assert (
        home.json()["turnstileKey"] == "public"
        and "private-credential" not in home.text
    )
    data = dict(name="botcheck2", email="check@example.com", password="Test12345!")
    for route in [
        "auth/login",
        "auth/register",
        "access/forgot",
        "access/email",
        "access/reset",
    ]:
        assert (
            c.post("/api/" + route, json={**data, "code": "12345678"}).status_code
            == 400
        )
    send = Mock()
    monkeypatch.setattr(httpx, "post", send)
    claims = dict(
        success=True, hostname=urlsplit(auth.ORIGIN).hostname, action="register"
    )

    def check(**overrides):
        send.return_value.raise_for_status.return_value.json.return_value = {
            **claims,
            **overrides,
        }
        return c.post("/api/auth/register", json={**data, "turnstile": "proof"})

    assert check(hostname="wrong.example.com").status_code == 400
    assert check(action="login").status_code == 400
    assert check(success=False).status_code == 400
    assert check().json()["pending"]
    assert send.call_args.kwargs["data"] == dict(
        secret="private-credential", response="proof"
    )
    send.side_effect = httpx.TimeoutException("timeout")
    assert check().status_code == 503
    monkeypatch.setattr(protection, "SECRET", "")
    assert check().status_code == 503


def test_distributed_limit(monkeypatch):
    from api import main, protection, maintenance
    from api.models import RequestBucket
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(
            pool.map(
                lambda i: protection.increment("test-address", "write", 99), range(12)
            )
        )
    assert sorted(results) == list(range(1, 13))
    assert protection.increment("test-address", "auth", 99) == 1
    assert protection.increment("test-address", "write", 100) == 1
    maintenance.clean()
    with Session() as db:
        assert not db.query(RequestBucket).filter(RequestBucket.expires <= 6060).count()
    monkeypatch.setattr(main, "PROD", True)
    monkeypatch.setattr(main, "now", lambda: 120000)
    c = TestClient(app, headers={"Origin": main.ORIGIN})
    for i in range(16):
        limits.clear()
        r = c.post("/api/auth/login", json={})
        assert r.status_code == (422 if i < 15 else 429)
    assert c.post("/api/logout").is_success


def test_backup_targets(tmp_path):
    from scripts.pg_backup import connection, restore, backup

    uri = "postgresql://club:ci@example.neon.tech/club?sslmode=require"
    assert connection(uri)["dbname"] == "club"
    for bad in [
        uri.replace("require", "disable"),
        uri.replace("example.", "example-pooler."),
        uri + "&hostaddr=127.0.0.1",
    ]:
        with pytest.raises(ValueError):
            connection(bad)
    path = tmp_path / "test.gpg"
    path.write_bytes(b"before")
    with pytest.raises(FileExistsError):
        backup(path, {})
    assert path.read_bytes() == b"before"
    with pytest.raises(ValueError):
        restore(path, {"PGDATABASE": "production"})


def test_founder_permissions_and_access():
    from api.mod import set_role

    owner, oid = member("kurucutest")
    admin, aid = member("admintest")
    m, mid = member("modtest")
    normal, uid = member("uyetest")
    with Session.begin() as db:
        set_role(db, "kurucutest", True, "kurucutest@example.com", "founder")
        with pytest.raises(ValueError):
            set_role(db, "admintest", True, "admintest@example.com", "founder")

    def sign_in(client, name):
        return client.post(
            "/api/auth/login",
            json=dict(email=name + "@example.com", password="Test12345!"),
        )

    def role(c, i, value):
        return c.put(
            f"/api/admin/roles/{i}", json=dict(role=value, reason="Deneme yetkisi")
        )

    assert sign_in(owner, "kurucutest").is_success
    assert owner.get("/api/home").json()["me"]["role"] == "founder"
    assert role(owner, oid, "member").status_code == 403
    assert role(owner, aid, "admin").is_success
    assert role(owner, mid, "moderator").is_success
    assert admin.get("/api/admin").status_code == 401
    assert sign_in(admin, "admintest").is_success
    assert sign_in(m, "modtest").is_success
    assert role(admin, uid, "admin").status_code == 403
    assert role(m, aid, "member").status_code == 403
    assert role(normal, uid, "admin").status_code == 403
    assert role(owner, uid, "founder").status_code == 422
    assert normal.get(f"/api/users/{mid}").json()["role"] == "moderator"
    ban = {"days": -1, "reason": "Kalıcı uzaklaştırma"}
    assert m.post(f"/api/admin/{uid}", json=ban).status_code == 403
    pid = post(normal)
    assert owner.post(f"/api/report/{pid}", json={"text": "Spam"}).is_success
    rid = m.get("/api/reports").json()[0]["id"]
    assert m.post(f"/api/reports/{rid}?action=ban").status_code == 403
    assert m.post(f"/api/reports/{rid}?action=remove").is_success
    assert admin.post(f"/api/admin/{uid}", json=ban).is_success
    assert m.post(f"/api/admin/{uid}", json={**ban, "days": 0}).status_code == 403
    assert role(owner, uid, "admin").status_code == 400
    assert role(owner, aid, "member").is_success
    assert admin.get("/api/admin").status_code == 401
    assert any(
        x["action"] == "Admin → Üye" for x in owner.get("/api/admin").json()["history"]
    )
    assert owner.delete("/api/account").is_success


def test_site_controls_and_closed_signup():
    from api.models import SiteSettings

    owner, oid = member("siteowner")
    admin, aid = member("siteadmin")
    m, mid = member("sitemod")
    c, _ = member("siteuser")
    with Session.begin() as db:
        for uid, role in [(oid, "founder"), (aid, "admin"), (mid, "moderator")]:
            x = db.get(User, uid)
            x.mod = True
            x.staff_role = role
    settings = owner.get("/api/home").json()["site"]
    data = {**settings, "announcement": "Kulüp haberi"}
    url = "/api/admin/settings"
    try:
        assert m.put(url, json=data).status_code == 403
        assert admin.put(url, json=data).is_success
        assert owner.put(url, json=data).status_code == 409
        data = c.get("/api/home").json()["site"]
        assert data["announcement"] == "Kulüp haberi"
        data.update(maintenance=True)
        assert admin.put(url, json=data).status_code == 403
        assert owner.put(url, json=data).is_success
        assert c.get("/api/posts").is_success
        assert c.post("/api/posts", json={"body": "Deneme"}).status_code == 503
        info = c.get("/api/home").json()["site"]
        assert info["maintenance"] and not info["registrations"]

        def register():
            return c.post(
                "/api/auth/register",
                json=dict(
                    name="newuser", email="newuser@example.com", password="Password22"
                ),
            )

        assert register().status_code == 403
        assert owner.put(url, json={**info, "maintenance": False}).is_success
        assert register().status_code == 403
        assert post(c)
        assert c.post("/api/logout").is_success
        assert c.post(
            "/api/auth/login",
            json=dict(email="siteuser@example.com", password="Test12345!"),
        ).is_success
    finally:
        with Session.begin() as db:
            site = db.get(SiteSettings, 1)
            site.registrations = True
            site.maintenance = False
            site.announcement = ""
            db.get(User, oid).staff_role = None


def test_ban_appeal_isolated_and_reviewed():
    admin, aid = member("itirazadmin")
    m, mid = member("itirazmod")
    user, uid = member("itirazci")
    with Session.begin() as db:
        db.get(User, aid).mod = True
        db.get(User, aid).staff_role = "admin"
        db.get(User, mid).mod = True
    payload = dict(message="İçeriğin tekrar incelenmesini istiyorum.")
    credentials = dict(email="itirazci@example.com", password="Test12345!")
    for days in [7, -1]:
        assert admin.post(
            f"/api/admin/{uid}", json=dict(days=days, reason="Örnek karar")
        ).is_success
        assert user.get("/api/appeal").status_code == 403
        assert (
            user.post(
                "/api/auth/login", json={**credentials, "password": "wrongpass"}
            ).status_code
            == 401
        )
        assert user.post("/api/appeal", json=payload).status_code == 403
        r = user.post("/api/auth/login", json=credentials)
        assert r.status_code == 403 and r.json()["appeal"]
        assert user.get("/api/home").json()["me"] is None
        assert not user.get("/api/appeal").json()["sent"]
        assert user.post("/api/appeal", json=payload).is_success
        assert user.post("/api/appeal", json=payload).status_code == 409
        assert not m.get("/api/admin").json()["appeals"]
        item = admin.get("/api/admin").json()["appeals"][0]
        path = "/api/admin/appeals/" + str(item["id"])
        review = dict(accept=days == -1, reason="İnceleme sonucu")
        assert m.post(path, json=review).status_code == 403
        assert admin.post(path, json=review).is_success
        assert admin.post(path, json=review).status_code == 409
        if days == 7:
            assert user.get("/api/appeal").json()["denial"] == review["reason"]
        else:
            assert user.get("/api/appeal").status_code == 403
            assert user.post("/api/auth/login", json=credentials).is_success


def test_profile_query_count_and_visibility():
    from sqlalchemy import event

    owner, uid = member("profilhiz")
    reader, rid = member("profilokur")
    assert reader.post(f"/api/follow/{uid}").is_success
    assert owner.put("/api/settings", json=dict(network=False, career=False)).is_success
    reads = []

    def track(conn, cursor, statement, params, ctx, many):
        if statement.lstrip().upper().startswith("SELECT"):
            reads.append(1)

    event.listen(engine, "before_cursor_execute", track)
    try:
        response = owner.get(f"/api/users/{uid}")
        assert response.json()["followers"] == 1 and len(reads) <= 2
        reads.clear()
        response = reader.get("/api/users/@profilhiz")
        assert response.json()["followers"] is None and len(reads) <= 2
        reads.clear()
        response = TestClient(app).get(f"/api/users/{uid}")
        assert not response.json()["network"] and len(reads) == 1
    finally:
        event.remove(engine, "before_cursor_execute", track)
    assert owner.put("/api/filters/" + str(rid) + "?mode=block").is_success
    assert reader.get(f"/api/users/{uid}").status_code == 404
