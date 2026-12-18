# İşsizler Kulübü · Vercel Services

[Manuel kurulum ve yayın provası](manuel-kurulum.md)

GitHub'da `main` dalını seçin. Vercel'in proje içe aktarma ekranında **Root Directory** alanını `./`, **Application Preset** alanını **Services** bırakın. İki uygulamayı aynı projeye alın. Kök dizindeki `vercel.json` dosyasının algılandığını kontrol edin. Derleme komutunu ve çıktı klasörünü varsayılan ayarlarında bırakın.

## İsteklerin yönü

| Kaynak | Hedef | Kullanım |
| --- | --- | --- |
| Tarayıcı | `api` (FastAPI) | `/api/*`, `/robots.txt`, `/sitemap.xml` |
| Tarayıcı | `app` (Next.js) | Diğer yollar ve statik dosyalar |
| Next.js sunucusu | `api` | `/?gonderi=…` için `/internal/preview/{id}` |

Vercel, `API_INTERNAL_URL` değerini çalışma anında yalnızca çağıran `app` servisine verir. Bu değeri elle tanımlamayın. Tarayıcı aynı alan adındaki `/api/` yollarını kullanır. FastAPI bağlanmış istekte oturum çerezi almaz. Anonim gönderiler, yorumlar ve kaldırılmış içerikler için genel kulüp açıklaması kullanılır.

## Ortam ayarları

- **DATABASE_URL** için Neon entegrasyonunun havuzlu PostgreSQL adresini TLS parametreleriyle kullanın. Entegrasyon zaten eklediyse ikinci bir değer girmeyin. Production ile Preview için farklı veritabanı dalları seçin. Vercel'de bağlantı eksikse API durur. Geçici SQLite dosyası açılmaz.
- **PUBLIC_URL** değerini üretimde kullanıcıların ziyaret edeceği `https://` adresine ayarlayın. Adres belli olana kadar Vercel'in otomatik sistem değişkenleri açıksa `VERCEL_PROJECT_PRODUCTION_URL` kullanılır. Preview kendi `VERCEL_URL` adresini kullanır. Yazma işlemlerini ve giriş dönüşlerini bu adres üzerinden deneyin.
- Üretimde `ENVIRONMENT=production`, `DEMO=0` kullanın. Vercel ortamında üretim ve önizleme otomatik olarak örnek verileri kapatır. `SERVE_WEB` ayarlamayın. Kullanım ve iletişim metinleri için `SITE_OPERATOR`, `CONTACT_EMAIL` ve `PRIVACY_DETAILS` girin.
- E-posta kodları için `SMTP_HOST`, `SMTP_PORT`, `SMTP_FROM` ve sağlayıcının istediği `SMTP_USER`, `SMTP_PASSWORD` bilgilerini girin. Alternatif olarak Resend HTTPS için yalnızca RESEND_API_KEY ve SMTP_FROM girin. Vercel Preview ortamında e-posta gönderimi kapalıdır. Google girişi isteğe bağlıdır. Etkinleştirmek için `GOOGLE_CLIENT_ID` ve `GOOGLE_CLIENT_SECRET` ile Google tarafında üretim alan adının `/api/google/callback` dönüş adresi gerekir.
- Sırları Vercel ortam ayarlarında saklayın. Anahtarlara `NEXT_PUBLIC_` ön eki eklemeyin. Ayar değişikliklerinden sonra yeniden dağıtın.

## Doğrulama

Yerel Python 3.12 ortamını etkinleştirin. Depo kökünde `npm ci` ve `python -m pip install -r api/requirements.txt` komutlarını çalıştırın. Vercel CLI ile projenizi buluta bağlamadan denemek için PowerShell'de aşağıdaki komutları kullanın.

```powershell
$env:PUBLIC_URL="http://127.0.0.1:3145"
$env:DATA_DIR="$PWD\.cache\vc-test"
$env:DEMO="1"
vercel dev --local --listen 127.0.0.1:3145
```

Bu örneği yalnızca yerel SQLite ile kullanın. Çalışma ortamında ve .env dosyalarında gerçek bir DATABASE_URL tanımlı olmadığını kontrol edin. Ayrı terminalde yönlendirmeleri ve önizleme bağlantısını sınayın.

```powershell
$env:TEST_URL="http://127.0.0.1:3145"
node scripts/vercel-smoke.mjs
```

Dağıtımda önce `/api/live`, sonra `/api/health` adreslerini açın. İkisi de `{"status":"ok"}` döndürmelidir. İlk veritabanı isteği şemayı günceller. Daha sonra kayıt, e-posta doğrulama, anonim paylaşım ve oturum kapatmayı deneyin.

Vercel'de süresi dolan kayıtlar veritabanı isteği geldiğinde temizlenir. Trafik yokken zamanlanmış temizlik çalışmaz. Kalıcı yedekleri ve geri yükleme sürecini PostgreSQL sağlayıcısında yapılandırın. Üretimde yazma isteklerinin dakikalık sayacı PostgreSQL üzerinden paylaşılır. Herkese açık beta öncesinde dış trafik sınırlarını ve kullanım uyarılarını kontrol edin.
