"""Community topic ranking. No external posts or location tracking."""

import math
from functools import lru_cache
import re
from collections import defaultdict, Counter
from .models import Post, Follow, User, Reaction, now

# Group equivalent hashtags, including accents and common shorthand.
ALIASES = {
    "issizlikgunlugu": (
        "İşsizlik Günlüğü",
        ["işsizlik günlüğü", "işsizler günlüğü", "işsiz günlüğü"],
    ),
    "isariyorum": ("İş Arıyorum", ["iş arıyorum", "iş arıyoruz", "iş arayışı"]),
    "mulakat": ("Mülakat", ["mülakat", "iş görüşmesi", "iş mülakatı"]),
    "yenimezun": ("Yeni Mezun", ["yeni mezun", "yeni mezunlar"]),
    "issizmizahi": ("İşsiz Mizahı", ["işsiz mizahı", "işsizlik mizahı"]),
    "isbuldum": ("İş Buldum", ["iş buldum", "işe girdim"]),
    "cv": ("CV", ["cv", "özgeçmiş"]),
    "staj": ("Staj", ["staj", "stajyer"]),
    "maas": ("Maaş", ["maaş", "maaş beklentisi"]),
    "isdonusu": ("Geri Dönüş", ["geri dönüş", "dönüş yapacağız"]),
}


def fold(value):
    return value.translate(str.maketrans("İıÇçŞşÖöÜüĞğ", "iiCCSSOOUUGG")).lower()


def compact(value):
    return re.sub(r"[\s_#]", "", fold(value))


LOOKUP = {
    compact(alias): group
    for group, (_, aliases) in ALIASES.items()
    for alias in aliases
}
PHRASES = {
    group: re.compile(
        r"(?<!\w)(?:"
        + "|".join(map(lambda s: re.escape(fold(s)), aliases))
        + r")(?!\w)"
    )
    for group, (_, aliases) in ALIASES.items()
}
TAG = re.compile(r"(?<!\w)#[\w]{2,50}\b")


@lru_cache(maxsize=512)
def topics(content):
    result = {}
    for tag in TAG.findall(content):
        key = compact(tag)
        if key:
            result.setdefault(LOOKUP.get(key, key), tag)
        if len(result) >= 6:
            break
    plain = fold(TAG.sub(" ", content))
    for group, pattern in PHRASES.items():
        if pattern.search(plain):
            result.setdefault(group, ALIASES[group][0])
    return result


def candidates(db, city="", exclude=()):
    # A user-chosen city matches public text only. No IP or GPS is used.
    location = (
        re.compile(r"(?<!\w)" + re.escape(fold(city.strip()[:50])) + r"(?!\w)")
        if city.strip()
        else None
    )
    rows = (
        db.query(
            Post.id,
            Post.created,
            Post.title,
            Post.body,
            Post.anon,
            Post.user,
            Post.category,
        )
        .join(User, User.id == Post.user)
        .filter(
            User.banned == False,
            (Post.anon == True) | Post.user.not_in(exclude),
            Post.hidden == False,
            Post.parent == None,
            Post.created >= now() - 7 * 86400,
        )
        .order_by(Post.created.desc(), Post.id.desc())
        .limit(3000)
    )
    for row in rows:
        content = (row.title or "") + " " + row.body
        if not location or location.search(fold(content)):
            yield row, topics(content)


def matching(db, topic, city):
    key = LOOKUP.get(compact(topic), compact(topic))
    return [row.id for row, tags in candidates(db, city) if key in tags]


def rank(db, viewer=None, city="", exclude=(), *, following=None):
    clock = now()
    followed = set()
    interests = set()
    if viewer:
        followed = (
            set(following)
            if following is not None
            else {f.target for f in db.query(Follow.target).filter_by(user=viewer.id)}
        )
        interests = {
            p.category
            for p in db.query(Post.category)
            .join(Reaction, Reaction.post == Post.id)
            .filter(
                Reaction.user == viewer.id,
                (Reaction.vote > 0) | (Reaction.saved == True),
                Post.hidden == False,
            )
            .distinct()
        }
    by_topic = defaultdict(list)
    for p, tags in candidates(db, city, exclude):
        for key, label in tags.items():
            by_topic[key].append((p, label))
    ranked = []
    for key, posts in by_topic.items():
        # Each author contributes at most once per window.
        recent = set()
        baseline = set()
        active = set()
        labels = Counter()
        friends = set()
        affinity = False
        for p, label in posts:
            age = max(0, clock - p.created) / 3600
            if age < 2:
                recent.add(p.user)
            elif age < 24:
                baseline.add(p.user)
            if not p.anon and p.user in followed:
                friends.add(p.user)
            if p.category in interests:
                affinity = True
            if p.user not in active and label.startswith("#"):
                labels[label] += 1
            active.add(p.user)
        newest = max(0, clock - posts[0][0].created) / 3600
        surge = math.log1p(len(recent) / (1 + len(baseline) / 11))
        breadth = math.log1p(len(active))
        freshness = 2 ** (-newest / 8)
        boost = 1 + 0.20 * min(2, len(friends)) + 0.17 * affinity
        score = (surge * 2.2 + breadth) * freshness * boost
        name = labels.most_common(1)[0][0] if labels else posts[0][1]
        ranked.append((score, name, len(posts)))
    ranked.sort(key=lambda item: item[0], reverse=True)
    return [[label, count] for _, label, count in ranked[:5]]
