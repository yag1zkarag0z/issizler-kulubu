from tests.test_forum import setup as setup
from api import trends
from api.models import Session, User, Post, Follow, Reaction


def test_trend_signals():
    clock = trends.now()
    with Session() as db:

        def member(i):
            u = User(name=f"gundem{i}", email=f"gundem{i}@example.test")
            db.add(u)
            db.flush()
            return u

        members = [member(i) for i in range(7)]

        def publish(i, body, hours=0, category=0, anon=False):
            p = Post(
                user=members[i].id,
                body=body,
                category=category,
                created=clock - int(hours * 3600),
                title="",
                anon=anon,
            )
            db.add(p)
            db.flush()
            return p

        for i in range(5):
            publish(i, "Bursa #Eski", hours=6)
        publish(2, "Bursa #YeniMezun", hours=0.3)
        publish(3, "Bursa #YeniMezunlar", hours=0.5)
        publish(2, "Bursa yeni mezun", hours=0.8)
        for i in range(6):
            publish(1, "Bursa #Tekrarlanan", hours=0.2)
        assert trends.rank(db, city="Bursa")[0] == ["#YeniMezun", 3]
        assert len(trends.matching(db, "#YeniMezun", "Bursa")) == 3
        assert trends.rank(db, city="Trabzon") == []
        fav = publish(1, "Edirne #Tasarım", 0.1, 3)
        publish(2, "Edirne #Yazılım", 0, 2)
        assert trends.rank(db, city="Edirne")[0][0] == "#Yazılım"
        db.add(Follow(user=members[0].id, target=members[1].id))
        assert trends.rank(db, members[0], "Edirne")[0][0] == "#Tasarım"
        fav.anon = True
        assert trends.rank(db, members[0], "Edirne")[0][0] == "#Yazılım"
        db.add(Reaction(user=members[0].id, post=fav.id, saved=True))
        assert trends.rank(db, members[0], "Edirne")[0][0] == "#Tasarım"
        fav.hidden = True
        assert trends.rank(db, members[0], "Edirne") == [["#Yazılım", 1]]
