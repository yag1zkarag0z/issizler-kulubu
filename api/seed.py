from .models import Post, Salary, Session, User, now

PEOPLE = [
    (
        "denizk",
        "Ürün Tasarımcısı",
        "Tasarım",
        "Küçük şeyleri tasarlamayı seviyorum.",
        "3-5 yıl",
    ),
    (
        "kodlamacivan",
        "Frontend Geliştirici",
        "Yazılım",
        "React, kahve ve bolca mülakat.",
        "1-3 yıl",
    ),
    (
        "merve.png",
        "Grafik Tasarımcı",
        "Tasarım",
        "Yeni mezun, portfolyo hazırlıyor.",
        "Yeni mezun",
    ),
    (
        "umutvar",
        "Veri Analisti",
        "Teknoloji",
        "Verinin hikâyesini arıyorum.",
        "1-3 yıl",
    ),
    (
        "selinhr",
        "İK Uzmanı",
        "İnsan Kaynakları",
        "İşe alım deneyimlerimi paylaşıyorum.",
        "5+ yıl",
    ),
    ("birgaripmuhendis", "Makine Mühendisi", "Sanayi", "", "Yeni mezun"),
    ("kahvesizolmaz", "İçerik Editörü", "Medya", "", "3-5 yıl"),
    ("elif.dev", "Backend Geliştirici", "Yazılım", "", "1-3 yıl"),
    ("rotasiz", "Mimar", "Mimarlık", "", "1-3 yıl"),
    ("mertcan", "Mobil Geliştirici", "Yazılım", "", "3-5 yıl"),
    ("zeynep", "Psikolog", "Sağlık", "", "Yeni mezun"),
    ("ayse", "UX Araştırmacısı", "Tasarım", "", "1-3 yıl"),
]
POSTS = [
    (
        0,
        12,
        32,
        128,
        "6 ay sonra sonunda iş buldum!",
        "147 başvuru, 23 mülakat, sayısız ret maili… Bugün sonunda o beklediğim telefonu aldım. Bu süreçte burada yazdıklarınızı okumak bana çok iyi geldi. Darısı hepinizin başına!",
    ),
    (
        1,
        2,
        76,
        86,
        "Mülakatta “Neden sizi işe almalıyız?” sorusu",
        "Bugün yine bu soruyla karşılaştım ve yine saçmaladım sanırım. Siz bu soruya nasıl cevap veriyorsunuz? Ezber cevaplar dışında gerçekten işe yarayan bir yaklaşım var mı?",
    ),
    (
        2,
        3,
        125,
        64,
        "Yeni mezun CV’me bir göz atar mısınız?",
        "Bu yaz mezun oldum. Henüz iş deneyimim yok, sadece iki stajım ve okul projelerim var. CV’yi tek sayfada tutmak için projelerden mi yoksa staj detaylarından mı kısmalıyım?",
    ),
    (
        3,
        1,
        191,
        55,
        "Başvuru yapıp hiç dönüş alamayanlar burada mı?",
        "İki haftada 34 başvuru yaptım. Otomatik mailler dışında ses yok. Siz başvurularınızı nasıl takip ediyorsunuz?",
    ),
    (
        4,
        7,
        233,
        46,
        "Ekibimize uzaktan çalışacak bir geliştirici arıyoruz",
        "Python ve SQL bilen, öğrenmeye meraklı bir ekip arkadaşı arıyoruz. Yeni mezunlara da açığız. Detaylar için mesaj atabilirsiniz.",
    ),
    (
        5,
        4,
        284,
        39,
        "Staj ararken keşke daha önce bilseydim dediğiniz şeyler",
        "Bu yaz ilk zorunlu stajımı yapacağım. Nereden başlamalıyım?",
    ),
    (
        6,
        0,
        350,
        32,
        "İşsizken günlük rutininiz nasıl?",
        "Bugün kütüphaneden başvuru yaptım. Evden çıkmak iyi geldi. Küçük rutinlerimizi paylaşalım mı?",
    ),
    (
        7,
        5,
        440,
        29,
        "Maaş beklentisini ilk görüşmede paylaşmak",
        "Önce şirketin bütçesini sormayı denedim, bu kez net bir aralık söylediler. Sizin deneyiminiz nasıl?",
    ),
    (
        8,
        9,
        560,
        26,
        "Yurt dışına başvururken portfolyo hazırlığı",
        "İngilizce portfolyo hazırlıyorum. Avrupa’daki mimarlık ofislerine başvuranlarla deneyim paylaşmak isterim.",
    ),
    (
        9,
        10,
        630,
        24,
        "Hafta sonu açık kaynak bir proje yapalım mı?",
        "Gönüllüler için bir etkinlik takvimi fikrim var. Tasarım ve mobil geliştirme tarafında birlikte çalışmak isteyen var mı?",
    ),
    (
        10,
        11,
        736,
        21,
        "Akrabaların iş soruları",
        "Her buluşmada aynı sorulara cevap vermekten çok yoruldum. Bazen sadece dinlenmek istiyorum.",
    ),
    (
        11,
        8,
        860,
        19,
        "Freelance işlerde revizyon sınırı koyuyor musunuz?",
        "Tasarım işlerinde kapsamı baştan nasıl netleştiriyorsunuz?",
    ),
    (
        0,
        6,
        900,
        12,
        "Küçük ekip mi, büyük şirket mi?",
        "İkisinde de çalışanlardan ilk yıllar için öneriler duymayı çok isterim.",
    ),
]
REPLIES = [
    [
        "Çok sevindim, tebrikler! İlk günün nasıl geçtiğini de yaz lütfen.",
        "Darısı hepimizin başına",
        "Bunu bugün okumaya ihtiyacım vardı.",
        "Tebrikler! En çok hangi başvuru kanalı işe yaradı?",
        "Doğrudan şirketin kariyer sayfasından başvurmuştum.",
        "Harika bir haber, yeni işinde başarılar!",
        "Pes etmediğin için kendinle gurur duymalısın.",
    ],
    [
        "İlandaki iki ihtiyacı seçip daha önce onları nasıl çözdüğümü anlatıyorum.",
        "Somut bir proje örneği çok işe yarıyor.",
        "Ben de bir keresinde 'bunu siz söyleyin' dedim",
        "Prova yapıp kendi sesini dinlemek iyi gelebilir.",
        "Teşekkürler, bir sonraki görüşmede deneyeceğim.",
    ],
    [
        "İlana en uygun iki projeyi seçerdim.",
        "Stajda hangi işleri üstlendiğini yazmayı unutma.",
        "Portfolyo bağlantısı eklemeyi deneyebilirsin.",
    ],
    ["Bir tablo tutuyorum. Tarih ve aşama bilgisi işimi görüyor."],
]


def seed():
    with Session.begin() as db:
        if db.query(User).first():
            return
        users = [
            User(
                name=n,
                avatar=str(i + 1),
                email=f"sample{i}@example.invalid",
                job=j,
                sector=s,
                bio=b,
                level=l,
                seeking="3-6 ay",
                active=now() - i * 100,
            )
            for i, (n, j, s, b, l) in enumerate(PEOPLE)
        ]
        db.add_all(users)
        db.flush()
        for i, (a, c, minutes, score, title, body) in enumerate(POSTS):
            p = Post(
                user=users[a].id,
                category=c,
                title=title,
                body=body,
                created=now() - minutes * 60,
                base_score=score,
                anon=c == 11,
            )
            db.add(p)
            db.flush()
            prev = p
            for k, content in enumerate(REPLIES[i] if i < len(REPLIES) else []):
                r = Post(
                    user=users[a if k == 4 else (a + k + 1) % 12].id,
                    parent=prev.id if k == 4 else p.id,
                    root=p.id,
                    body=content,
                    category=c,
                    created=p.created + 120 * (k + 1),
                    base_score=10 - k,
                )
                db.add(r)
                db.flush()
                prev = r
        for i, u in enumerate(users[:6]):
            db.add(
                Salary(user=u.id, sector=u.sector, job=u.job, amount=42000 + 6500 * i)
            )


DIARY = [
    (
        2,
        0,
        5,
        214,
        "İşsizliğimin 87. günü. Sabah 9’da bilgisayarın başına geçip akşam 6’ya kadar iş arıyorum. Sanırım tam zamanlı işim iş aramak oldu.\n\n#İşsizlikGünlüğü",
        [
            "Öğle molasında da ilanlara bakıyorum, o kadar mesaimiz var.",
            "En azından cuma günü kendine erken çıkış ver",
            "Sabah iki saat ayırıp sonra yürüyüşe çıkıyorum. Biraz iyi geldi.",
            "Yıllık izin hakkımız ne zaman başlıyor?",
            "Aynı durumdayım. Yalnız değilsin.",
            "Ben de 63. gündeyim. Birlikte CV bakmak istersen yaz.",
        ],
    ),
    (
        1,
        1,
        18,
        173,
        "“Olumlu ya da olumsuz mutlaka dönüş yapacağız.”\n\nBen, 3 haftadır mail kutusunu yenilerken:",
        [
            "Gereksiz klasörünü bile ezberledim.",
            "Her bildirimde kalbim hızlanıyor, sonra bir bakıyorum indirim kuponu.",
            "Ben de aynı masada aynı kupayla bekliyorum.",
            "Dördüncü hafta kısa bir takip maili attım, ertesi gün aradılar.",
        ],
    ),
    (
        7,
        2,
        37,
        150,
        "Bugün 4 ay sonra ilk defa mülakata çağrıldım. Daha işi almadım ama annem şimdiden akşama en sevdiğim yemeği yapıyormuş. #Mülakat",
        [
            "Annenin heyecanı çok tatlı. Bol şans!",
            "Haberlerini bekliyoruz",
            "Hadi bakalım, kolay gelsin!",
        ],
    ),
    (
        5,
        4,
        52,
        131,
        "Yeni mezun ilanında 3 yıl deneyim istiyorlar. Üniversitenin ilk günü derse değil işe başlamam gerekiyormuş. #YeniMezun",
        ["Yine de başvur, ben öyle görüşmeye çağrıldım."],
    ),
    (
        10,
        11,
        85,
        118,
        "İşsiz kalınca en çok arkadaşlarımla öğle yemeğine çıkmayı özleyeceğimi hiç düşünmezdim. Siz en çok neyi özlüyorsunuz? #İşsizlikGünlüğü",
        ["Birlikte kahve molası vermeyi."],
    ),
    (
        8,
        1,
        145,
        78,
        "Bir başvurudan ilk kez neden elendiğimi anlatan bir mail geldi. İki cümlelik geri bildirim bile o kadar kıymetli ki. #İşArıyorum #Mülakat",
        [],
    ),
    (
        3,
        0,
        190,
        49,
        "Kütüphanede iş arayanlar burada mı? Bu hafta Ankara’da birlikte çalışmak isteyen varsa yazsın #İşsizlikGünlüğü #İşArıyorum",
        [],
    ),
    (
        6,
        11,
        286,
        30,
        "Pazar akşamı yarın işe gitmiyorum diye sevinip sonra neden gitmediğimi hatırladım. #İşsizMizahı",
        [],
    ),
]


def seed_diary():
    # Only extend the built-in sample community. Never rewrite existing posts.
    with Session.begin() as db:
        users = [
            db.query(User)
            .filter_by(email=f"sample{i}@example.invalid", password=None, subject=None)
            .first()
            for i in range(len(PEOPLE))
        ]
        if not all(users):
            return
        for user, duration in zip(
            users,
            [
                "",
                "5 ay",
                "87 gün",
                "2 ay",
                "",
                "1 ay",
                "8 ay",
                "4 ay",
                "2 ay",
                "",
                "6 ay",
                "3 ay",
            ],
        ):
            if user.seeking == "3-6 ay":
                user.seeking = duration
        if (
            db.query(Post)
            .filter(
                Post.user == users[2].id,
                Post.body.startswith(DIARY[0][4].split(".")[0] + "."),
            )
            .first()
        ):
            return
        for a, c, age, score, body, replies in DIARY:
            created = now() - age * 60
            p = Post(
                user=users[a].id,
                category=c,
                body=body,
                title="",
                created=created,
                base_score=score,
            )
            db.add(p)
            db.flush()
            for j, reply in enumerate(replies):
                user = users[(a + j + 1) % len(users)]
                db.add(
                    Post(
                        user=user.id,
                        parent=p.id,
                        root=p.id,
                        body=reply,
                        category=c,
                        created=created + 30 * (j + 1),
                    )
                )
