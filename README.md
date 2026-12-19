# İşsizler Kulübü

İşsizlik Günlüğü'nde metin, emoji ve etiket paylaşılabilir. Anonim paylaşım, yanıtlar, oylar, gündem, takip, şikâyet ve baş harfli profil simgeleri kullanılabilir. Gönderilere en fazla 60 karakterlik 2–4 seçenekten oluşan anket eklenebilir. Her üye bir kez oy verebilir. Yeniden paylaşma, sabitleme, görüntülenme sayacı ve dosya yükleme yoktur.

[Yayın için manuel adımlar](docs/manuel-kurulum.md) · Alan adı, giriş, yönetici, gizlilik, yedek ve canlı kontroller.

## Bugün kulüpte

Akışta **Günün sorusu** ile sohbete, **Diğerleri** düğmesiyle günlük seçkiye ulaşılır. Soru Türkiye saatiyle gece yarısı, mülakat sorusu pazartesileri değişir. Eski yanıtlar gönderi olarak kalır. İtiraflarda ve ret maillerinde kullanıcı adı gizlenir. Günün ret maili önceki günün ilk uygun paylaşımıdır. O gün paylaşım yoksa bugünkü ilk uygun mail kullanılır. İş bulanlar bölümü başarı hikâyelerini bir araya getirir.

**Topluluk** toplam üye ve son beş dakikada aktif olan üye sayısını gösterir. Bu hafta iş bulanlar pazartesiden itibaren hesaplanır. Kariyer sayıları için yalnızca herkese açık durumlar kullanılır. Ortalama süre için en az beş açık ve devam eden sayaç gerekir. Freelance çalışanlar ortalamaya girmez. Keşfet’teki son yedi gün özeti ayrı bir zaman aralığını kapsar.

Taslaklar sekmenin oturum deposunda tutulur. Aynı hesap ve aynı yazma alanında geri yüklenir. Tarayıcı bu depolamayı engellerse yalnızca açık editörde kalır. Başarılı paylaşım ilgili taslağı, bu sekmeden çıkış yapmak ise sekmedeki tüm taslakları siler.

## Beta sürümü

Yeni üyeler ilk girişte işsizlik süresini ay olarak seçebilir. Yanıt ya da geçme tercihi hesapta saklanır. Başlangıç günü Türkiye takviminden hesaplanır ve profil üzerinden düzeltilebilir. Paylaşım isteğe bağlıdır. Zaten çalışan bir üye haftalık işe girenler sayacına eklenmez. Özet son durumları sayar. Yeniden iş aramaya başlayanlar mevcut çalışan sayısından çıkar.

**Hesabım → Güvenlik ve gizlilik** üzerinden oturumları, görünürlüğü ve bildirimleri yönetin, e-posta adresini doğrulayarak değiştirin ve verilerinizi indirin. **Sana Özel** akışı takip, beğeni, kayıt, kategori, oy ve zamana göre sıralanır. Keşfet bölümünde şirket puanları ve topluluk özetleri bulunur. İsim normalleştirmesi büyük harf, boşluk ve noktalama farklarını azaltır. Her üye aynı şirkete tek değerlendirme bırakabilir.

Gönderi düzenlendiğinde işaretlenir. Oy alan anketler kilitlenir. İçerik silindiğinde başkasının yanıtı varsa boş bir işaret kalır. Moderasyonla kaldırılan içerik ve o işlemle gizlenen yanıtlar, yönetici panelinde **Kaldırılanlar** bölümünden geri alınabilir. Hesap cezası ayrı yönetilir.

[Kontrol listesi](docs/yayin-kontrol-listesi.md) ve [işletim adımları](docs/isletim.md) yayından önce gözden geçirilmelidir.

## Yerel kurulum

Windows PowerShell'de Python 3.12 ve Node.js 24 ile proje klasöründen çalıştırın.

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r api/requirements.txt
npm.cmd ci
npm.cmd run build
.venv\Scripts\python.exe -m api.serve
```

[Uygulamayı aç](http://127.0.0.1:3000). Derlenmiş arayüz ve API tek FastAPI sürecinde çalışır. Geliştirme sırasında bunun yerine `scripts/dev.ps1` ile Next.js ve API'yi ayrı çalıştırabilirsiniz.

Yerel varsayılan veritabanı SQLite dosyası `data/forum.db`. Yeni veritabanını örneksiz başlatmak için önce `.env.example` dosyasını `.env` olarak kopyalayın. DEMO=0 mevcut kayıtları temizlemez. Moderatör atamak için `.venv\Scripts\python.exe -m api.mod takma_ad` çalıştırın.

## Vercel Services

GitHub içe aktarımında kök dizini `./`, uygulama türünü **Services** seçin. [Vercel kurulum ve test adımları](docs/vercel.md) ortam değişkenlerini ve iki hizmetin nasıl doğrulanacağını açıklar. Tek alan adında tarayıcı isteklerini `vercel.json` yönlendirir.

## PostgreSQL ve Neon

- Vercel üzerinden yönetilen Neon için **Storage → issizler-kulubu → Open in Neon** bölümünde Postgres veritabanını doğrulayın. Uygulamanın çalıştığı **FastAPI sunucusuna** gizli ortam değişkeni olarak `DATABASE_URL` tanımlayın. Neon'un havuzlu PostgreSQL bağlantısını TLS seçenekleriyle birlikte kullanın. Bu değer tarayıcıya, Git deposuna veya günlük dosyasına yazılmamalıdır.
- Yerel geliştirmede `DATABASE_URL` boşsa SQLite kullanılır. PostgreSQL için `postgresql://` ve `postgresql+psycopg://` desteklenir. Canlıda `DEMO=0` seçin. Sunucu başlarken eksik tablolar ve indeksler otomatik oluşturulur. SQLite kayıtları aktarılmaz.
- Uygulamayı yeniden başlattıktan sonra `/api/health` veritabanını da sınar. Sık kontrollerde `/api/live` yalnızca uygulamanın yanıt verdiğini kontrol eder. PostgreSQL yedekleri için sağlayıcının geri yükleme ayarlarını ve ayrı bir `pg_dump` planını doğrulayın. Yerel günlük yedekleme sadece SQLite içindir.
- GitHub Actions geçici PostgreSQL 17 üzerinde de API testlerini çalıştırır. Yerelde testler için `TEST_DATABASE_URL` sadece boş ve atılabilir bir test veritabanına yönlendirilmelidir. Testler kullanıcı oluşturur ve veri değiştirir.

## Hesap güvenliği

Kayıt için e-posta doğrulaması gerekir. Doğrulanmamış eski yerel hesaplarda ilk girişte kod sorulur. Kod 10 dakika geçerlidir. Beş başarısız denemede geçersizleşir. Yeniden kod isteme aralığı 60 saniyedir. Şifre sıfırlama bütün oturumları, şifre değişikliği diğer oturumları sonlandırır.

E-posta sağlayıcısı ayarlanmayan yerel geliştirmede kodlar `data/mailbox` içindeki `verify-…txt` veya `reset-…txt` dosyalarına gider. Dosya adında e-posta adresinin SHA-256 özeti bulunur. Doğru kod kullanıldığında dosya silinir. Bu klasörü web sunucusunda yayınlamayın.

Resend HTTPS için yalnızca `RESEND_API_KEY` ve `SMTP_FROM` girin. Resend anahtarı varsa önceliklidir. SMTP için `.env` içinde `SMTP_HOST`, `SMTP_PORT`, `SMTP_FROM`, `SMTP_USER` ve `SMTP_PASSWORD` alanlarını doldurun. Port 465 doğrudan TLS, diğer portlar STARTTLS kullanır. Canlı modda sağlayıcı olmadan e-posta işlemleri durur. `SMTP_DAILY_LIMIT` varsayılan olarak İstanbul saatiyle günde 80 gönderim denemesidir. Son 10 hak giriş ve şifre kurtarmaya ayrılır. Vercel Preview ortamında e-posta gönderilmez. Başarısız gönderimler bu sayıya dahildir. Kodlar API yanıtlarına eklenmez.

Engelleme karşılıklı takibi kaldırır, oturum açan iki hesabın profillerini ve isimli paylaşımlarını birbirinden gizler. Anonim yazılar, sahibini filtre yoluyla belli etmemek için istisnadır. Sessize alma tek taraflıdır. Filtreler hesap menüsündeki **Güvenlik ve gizlilik** ekranından kaldırılır. Gönderiler oturum açmadan okunabilir.

Bot önlemleri gizli form alanları, e-posta doğrulaması, istek ve gönderi sıklığı sınırları, yinelenen metin ve toplu etiket denetiminden oluşur. Üretimde IP başına dakikalık sınırlama veritabanı üzerinden paylaşılır. Giriş, kayıt ve erişim işlemleri için 15, diğer yazma işlemleri için 90 istek sınırı bulunur. Turnstile anahtarları birlikte girildiğinde sunucu ayrıca doğrulama yapar. Ters vekil kullanıyorsanız gerçek istemci IP adresini uygulamaya yalnızca güvenilen vekilden iletin.

## Yönetim ve kulüp

**Hesabım → Yönetici paneli** içinde yetkiler hem ekranda hem sunucuda denetlenir. İlk kurucunun kimliği [manuel olarak doğrulanır](docs/manuel-kurulum.md). Eski moderatör hesapları moderatör olarak kalır.

| Rol | Yetkiler |
| --- | --- |
| Üye | Paylaşım, anket, bildirim ve şikâyet |
| Moderatör | Şikâyet yönetimi, içerik kaldırma ve geri alma, işlem geçmişi, 1/7/30 günlük uzaklaştırma |
| Admin | Moderatör işlemleri, kalıcı uzaklaştırma, itiraz kararı ve duyuru |
| Kurucu | Admin işlemleri, üye rolleri, kayıt ve bakım ayarları |

Yetkili hesaplara ceza vermeden önce kurucunun rolü geri alması gerekir. Rol değişince açık oturumlar sonlanır. Uzaklaştırılan üye girişini doğruladığında 15 dakika geçerli bir itiraz ekranı açılır. Her uzaklaştırma için tek başvuru yapılabilir. Ret gerekçesi sonraki giriş denemesinde görülür. Kabulde üye yeniden giriş yapabilir.

Bakım sırasında üyeler akışı okuyabilir. Yeni kayıtlar ve normal üyelerin içerik yazması durur. Gizlilik, güvenlik ve şikâyet araçları kullanılabilir. Kayıt tercihi bakım bitince yeniden uygulanır. Duyuru metnini boş kaydetmek duyuruyu kaldırır.

**Profilim → Sayaç ve rozetler** ile tarih, yeni mezun durumu ve mülakat sayısı girilir. Gün hesabı Türkiye saatine göredir. 100. günde ve 10. mülakatta rozetler açılır. **İş buldum** sayacı durdurur. Yeniden aramaya başlamak başlangıç tarihini bugüne, mülakat sayısını sıfıra ayarlar.

**Ret maili duvarı** ve **Şirket yorumları** metin tabanlıdır. Sunucu bu gönderilerde yazarı gizler. Şirket puanı 1–5 yıldız arasındadır. E-posta, bağlantı ve telefon biçimleri için temel kontroller vardır. Özel adları, imzaları ve diğer kişisel bilgileri paylaşmadan önce kendiniz çıkarın. Hesap bağlantısı moderasyon ve hesap silme için korunur.

## Docker

Yerel sunucuları kapattıktan sonra `docker compose up --build` çalıştırın. Kalıcı SQLite dosyası ayrı bir Docker birimindedir. İlk kurulumda örnek kayıtlar kapalıdır. Canlı kullanım için HTTPS sağlayan bir ters vekil, ENVIRONMENT=production, doğru PUBLIC_URL ve düzenli veritabanı yedeği gerekir. Varsayılan kurulum AWS veya Redis kullanmaz.

## Test

```powershell
.venv\Scripts\python.exe -m pip install -r api/requirements-test.txt
.venv\Scripts\python.exe -m pytest -q tests
npm.cmd run check
```

Yalnızca ayrılmış geçici bir demo sunucusu açıkken Chrome ile `node scripts/smoke.mjs --write` geçici bir hesapla paylaşım akışını sınar.


Kulüp tarayıcı testi için `DATA_DIR=.cache/club-test` ve `DEMO=1` ile hem sunucuyu hem `node scripts/club-smoke.mjs` komutunu aynı test ortamında çalıştırın. `DATABASE_URL` ile e-posta ve Turnstile değişkenleri boş olmalıdır. Bu test yerel bir geçici hesap oluşturup ona kurucu rolü verir ve sonunda hesabı siler.

Çevrimdışı karışık işlem denemesi için `.venv\Scripts\python.exe -m scripts.load_smoke` çalıştırın. Kendi geçici veritabanını oluşturur. Normal geliştirmede tarayıcı yazma testlerini canlı veritabanına karşı çalıştırmayın.
