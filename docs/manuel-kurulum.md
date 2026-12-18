# İşsizler Kulübü · Manuel yayın adımları

Sadece hesap sahibinin yapacağı işlemler burada. Sırları sohbet, ekran görüntüsü veya Git ile paylaşma. Anahtarları Vercel projesindeki **Settings → Environment Variables → Production** alanına ekle. Önizleme için ayrı ve gerçek üye verisi içermeyen bir veritabanı kullan.

**Önce Google hesabıyla kurucu olabilirsin.** Bunun için 4. bölüme geç. E-posta alan adı ve Resend ayarları Google hesabıyla giriş için zorunlu değil.

## 1. E-posta için alan adını doğrula

- [ ] [Resend → Domains](https://resend.com/domains) içinde kontrol ettiğin alan adını veya bir alt alanını ekle. Alan adının DNS paneline Resend’in gösterdiği SPF ve DKIM kayıtlarını adlarıyla birlikte gir. **Verified** durumunu bekle. Mevcut mail hizmetinin kayıtlarını silme. [Alan adı doğrulama rehberi](https://resend.com/docs/dashboard/domains/introduction)
- [ ] Resend’de yalnız o alan adına gönderim yetkili bir API anahtarı oluştur. `RESEND_API_KEY` değerini gizli ekle. `SMTP_FROM` için doğruladığın alan adında gerçek gönderici adresini yaz. Resend kullanıyorsan başka SMTP alanı gerekmiyor. Mevcut bir SMTP sağlayıcın varsa onu kullanmak da mümkün. [SMTP seçeneği](vercel.md)
- [ ] `SMTP_DAILY_LIMIT` boş bırakılacaksa değişkeni ekleme. Varsayılan 80 deneme, son 10 hak giriş ve şifre sıfırlama için. Başarısız gönderimler de sayılır. [Sağlayıcı kotasını](https://resend.com/pricing) panelde ayrıca izle.

Site `issizler-kulubu.vercel.app` adresinde kalabilir. Bu adresi gönderici alan adı olarak doğrulayamazsın. İlk denemeyi sadece kendi adresinle yapmak, diğer üyelere teslimatı kanıtlamaz.

## 2. Bot koruması ve Google

- [ ] [Cloudflare Turnstile](https://dash.cloudflare.com/?to=/:account/turnstile) panelinden **Managed** widget oluştur. Hostname alanına `issizler-kulubu.vercel.app` ekle. `TURNSTILE_SITE_KEY` ile `TURNSTILE_SECRET_KEY` değerlerini birlikte gir. İkincisi gizlidir. İki değer yoksa ek kontrol kapanır, tek değer eksikse istekler reddedilir. [Sunucu doğrulaması](https://developers.cloudflare.com/turnstile/get-started/server-side-validation/)
- [ ] [Google Auth Platform](https://console.cloud.google.com/auth/clients) içinde uygulama bilgilerini ve hedef kitleyi ayarla. **Web application** istemcisi oluştur. **Authorized redirect URIs** alanına tam olarak `https://issizler-kulubu.vercel.app/api/google/callback` yaz. `GOOGLE_CLIENT_ID` ve gizli `GOOGLE_CLIENT_SECRET` değerlerini ekle. Test modunda kendi Google hesabını test kullanıcılarına ekle. Herkese açmadan önce Google’ın yayın ve alan adı koşullarını kontrol et. [Google OAuth rehberi](https://developers.google.com/identity/protocols/oauth2/web-server)
- [ ] Alan adı değişirse `PUBLIC_URL`, Google dönüş adresi, Turnstile hostname ve aşağıdaki test adresini birlikte güncelle. `API_INTERNAL_URL` değerini elle ekleme. Mevcut Neon `DATABASE_URL` değerini değiştirme.

## 3. İletişim ve gizlilik

Bu üç değer herkese açık görünür. Metni gerçek işleyişe göre incelet. Kod tek başına hukuki uygunluk sağlamaz.

- [ ] `SITE_OPERATOR` alanına veri sorumlusunun gerçek adını veya unvanını yaz. `CONTACT_EMAIL` için takip edilen ve posta alabilen bir adres gir. Dışarıdan bir deneme e-postasıyla kontrol et.
- [ ] `PRIVACY_DETAILS` alanına gözden geçirilmiş ek açıklamayı düz metin olarak gir. İşleme amaçlarına göre hukuki sebepleri, aktarılan veri ve alıcı gruplarını, aktarım amaçlarını, kullanılan servisleri, varsa yurt dışı aktarım koşullarını, saklama ve yedek sürelerini ve geçerli başvuru yollarını belirt. Hosting, veritabanı, e-posta, bot kontrolü ve Google için gerçek bölgeleri ve sözleşmeleri kontrol et. [KVKK aydınlatma](https://www.kvkk.gov.tr/Icerik/2033/Aydinlatma-Yukumlulugu-) · [Haklar](https://www.kvkk.gov.tr/Icerik/2036/Ilgili-Kisinin-Haklari) · [Yurt dışına aktarım](https://www.kvkk.gov.tr/Icerik/8143/Kisisel-Verilerin-Yurt-Disina-Aktarilmasi-Rehberi)
- [ ] Ayarları kaydedince **Vercel → Deployments → güncel Production → Redeploy** yap. Gizli pencerede [Kurallar ve gizlilik](https://issizler-kulubu.vercel.app/?kurallar) ekranını kontrol et. Taslak uyarısı kalkmalı.

## 4. Kurucu hesabı ve gerçek teslimat

- [ ] Google ile devam et düğmesini kullan. Profilinde görünen takma adı not al veya kendi adını seç. Sonraki girişlerinde de aynı Google hesabını kullan.
- [ ] E-posta hizmeti açılınca farklı bir adresle e-posta ve şifre kaydını dene. Sekiz haneli kodu gir. Şifremi unuttum adımını dene, yeni şifreyle giriş yap. İkinci bir adresle de teslimatı ve adres değişimini dene. Google denemesi için farklı bir e-posta kullan. Aynı adresli hesaplar otomatik birleştirilmez.
- [ ] Neon panelinde **Production → Connect** üzerinden standart TLS bağlantı adresini kopyala. Proje klasöründe PowerShell aç. `takma_ad` yerine kayıtlı adını yaz.

```powershell
.\.venv\Scripts\python.exe -m api.mod takma_ad --neon --founder
```

- [ ] Bağlantı adresini ve kayıtlı e-postayı yalnız gizli terminal istemlerine yapıştır. Gösterilen sunucu, veritabanı ve kullanıcı doğruysa `ONAY` yaz. Oturumlar kapanır. Aynı Google hesabıyla tekrar giriş yap. Şifreyle kayıtlı yetkililer ise girişte e-posta kodu alır. **Hesabım → Yönetici paneli** görünmeli. Normal üyeye görünmemeli. Panelde **Üyeler** sekmesinden bir kişi seçerek admin veya moderatör rolü ver. Rol değişimi tüm oturumlarını kapatır. İlk kayıt kendiliğinden kurucu olmaz. İkinci kurucu atanamaz. Kurucu rolünü kaldırmak için aynı komutun sonuna `--revoke` ekle.
- [ ] Yedek sorumluyu ve itirazları kimin yanıtlayacağını seç. Test ortamında iki hesapla şikâyet, içeriği kaldırma ve geri alma, geçici uzaklaştırma ve itiraz bildirimi provası yap. Test kullanıcısının verilerini indir ve hesabını sil.

## 5. Canlı kontrol, yedek ve geri dönüş

```powershell
$env:TEST_URL="https://issizler-kulubu.vercel.app"
node scripts/vercel-smoke.mjs --launch
```

Bu komut kayıt açmadan yönlendirmeleri, veritabanı erişimini ve herkese açık ayar göstergelerini kontrol eder. Anahtarın geçerli olduğunu veya e-postanın ulaştığını kanıtlamaz.

- [ ] [Neon Backups](https://neon.com/docs/manage/backups) içinde bölgeyi, mevcut planı ve geri dönüş süresini kontrol et. Kritik değişiklikten önce kurtarma noktası al. Bağımsız kopya için bilgisayarda sunucuyla uyumlu PostgreSQL araçları (`pg_dump`, `pg_restore`) ve GnuPG (`gpg`) kurulu olmalı.
- [ ] Proje dışında, erişimi sınırlı bir konuma yedek al. Yeni bir dosya adı seç. Komut sorunca Production için **Connection pooling kapalı** Neon adresini gir. Güçlü GnuPG parolasını ayrı bir parola yöneticisinde sakla.

```powershell
$dosya = Join-Path $HOME ("kulup-" + (Get-Date -Format "yyyyMMdd-HHmmss") + ".dump.gpg")
.\.venv\Scripts\python.exe -m scripts.pg_backup backup $dosya
```

- [ ] İzole bir Neon test dalında `club_restore_prova` adlı yeni, boş bir veritabanı oluştur. Sadece kendi güvendiğin yedeği kullan. Aşağıdaki komuta **yeni boş hedefin** havuzsuz adresini gir. Canlı uygulamayı bu kopyaya bağlama.

```powershell
.\.venv\Scripts\python.exe -m scripts.pg_backup restore $dosya
```

- [ ] Üye ve gönderi sayılarını karşılaştır. Oturumlar, oturum ayrıntıları, doğrulama kodları ve kısa süreli istek sayaçları kopyalanmaz. Test kopyasını güvenle kaldır. Yedek sıklığını, silme takvimini ve geri dönüşte sonradan gelen silme taleplerini yeniden uygulama sürecini belirle. Bu araç elle çalışır. CI yalnız geçici verilerle prova yapar.
- [ ] Vercel ve Neon kullanım bildirimlerini, GitHub Actions hata bildirimlerini ve sorumlu e-posta adresini kontrol et. Sık erişilebilirlik kontrolünde `/api/live` kullan. `/api/health` veritabanını da uyandırabilir. Kesinti uyarısının ulaştığını doğrula.
- [ ] Son çalışan dağıtımı işaretle. Test projesinde önceki sürüme geçip tekrar güncel sürüme dönmeyi dene. Kodun geri alınması veritabanını eski haline getirmez. Kritik şema değişimlerinde ayrı kurtarma planı uygula.

## 6. X hesabı ve ilk paylaşımlar

- [ ] Hesap adını İşsizler Kulübü seç. Kullanıcı adı önerileri **issizlerkulubu** ve **issizlerkulubutr**. Müsaitliği kayıt ekranında kontrol et. İki adımlı doğrulamayı aç.
- [ ] Profilde mor kulüp amblemini kullan. Açıklama önerisi aşağıda.

> İş arayanların, yeni mezunların ve “size döneceğiz” cümlesini ezberleyenlerin buluşma yeri. Mülakatlar, ret mailleri ve iş bulma hikâyeleri.

- [ ] Özel alan adın hazır olana kadar profil bağlantısında mevcut Vercel adresini kullan. Kayıt ve gizlilik kontrolünden sonra ilk gönderi önerisi aşağıda.

> “En geç cuma günü döneriz” dediler. Hangi cuma olduğunu sormayı unuttum. Siz en uzun ne kadar beklediniz? İşsizler Kulübü’nde takma adla ya da anonim anlatabilirsiniz. https://issizler-kulubu.vercel.app/

- [ ] Kulüpte kurucu hesabından ilk anketi aç. “İş ararken en çok hangi aşama yoruyor?” seçenekleri ilan bulmak, başvuru formu, mülakat, dönüş beklemek.
- [ ] Mülakat deneyimleri başlığına “Son görüşmende keşke ben de şunu sorsaydım dediğin bir soru var mı?” yaz. Ret maili paylaşırken kişisel bilgilerin çıkarılması gerektiğini hatırlat.
