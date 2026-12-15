# İşsizler Kulübü · Beta kontrol listesi

15 Aralık 2026 · Tek sunucu, metin ağırlıklı arayüz, SQLite

## Yerelde tamamlananlar

- [x] E-posta kodu, giriş, şifre değiştirme ve kurtarma, e-posta değişimi, aktif oturumlar, profil görünürlüğü, bildirim tercihleri, veri indirme ve silme.
- [x] Yeni üyeye bir kez sunulan “Kaç aydır işsizsin?” sorusu, geçme ve çalışıyorum seçenekleri, özel sayaç ve isteğe bağlı rozetler. Mevcut üyelerin karşısına çıkmaz.
- [x] Ana akışta Sana Özel, takip ve zaman sıralamaları, gündem, arama, oylama, kaydetme, süreli gönderi anketleri ve günlük anket.
- [x] Takip listeleri ve öneriler, yorum geçmişi, sayfalama, düzenleme, etiket bildirimleri ve bildirilen yoruma gitme.
- [x] Mülakat, referans ve başarı yazısı şablonları, ret duvarı, şirket puanları, maaş kaydını geri çekme, sektör ve en az beş üyeli şehir özetleri, haftalık topluluk sayıları ve hedefe göre öneriler.
- [x] İçerik ve kullanıcı bildirimleri, yönetici araması, işlem geçmişi, uzaklaştırma, kaldırılan içeriği geri alma. Silme sırasında başkalarının yanıtlarını koruma.
- [x] Görünür sekmede bildirim sayacı, yerinde oy güncellemesi, sıkıştırma, statik dosya önbelleği, sayfalı cevaplar, site haritası ve anonim yazı metnini kullanmayan bağlantı önizlemesi.
- [x] Yerel günlük yedek ve geri yükleme denemesi, veri tabanı geçişleri, süreli kayıt temizliği, sağlık kontrolü, disk uyarısı, Docker günlük sınırı, sürümü sabitlenmiş Python bağımlılıkları.
- [x] TypeScript kontrolü, üretim derlemesi, 21 API testi, iki Chrome senaryosu ve geçici verilerle dört eşzamanlı istemci. Google girişi sağlayıcı taklidiyle sınandı.
- [x] GitHub Actions yapılandırmasına tarayıcı, karışık yük ve Docker kalıcılık adımları eklendi.

## Davetli beta öncesinde doğrulanacaklar

- [ ] İşletmeci ve itiraz adresini gir. Kullanım koşullarını, gizlilik metnini, veri işleme gerekçelerini, saklama sürelerini, aktarım ve başvuru süreçlerini uzmanla incele. Uygulamada gösterilen açıklama taslaktır.
- [ ] Sunucu, kalıcı disk ve bütçe seç. DNS, HTTPS, otomatik yenileme, güvenilen ters vekil, IP aktarımı, yeniden başlama, hata ve bütçe uyarılarını gerçek ortamda doğrula.
- [ ] Üretim ayarlarını ve boş veri dizinini hazırla. E-posta göndericisi, SPF, DKIM, DMARC, gelen kutusu, kota ve kesinti senaryolarını gerçek sağlayıcıda dene. İsteniyorsa Google istemcisini bağla ve iki gerçek hesapla doğrula.
- [ ] Yerel kaynak sürümünü gözden geçir. Özel depoda CI çalıştır. Docker imajını derle, yeniden başlat ve kalıcılığı doğrula. Yerel Docker motoru kapalıydı.
- [ ] Doğrulanmış ilk yönetici ve yedek sorumlu ata. İtiraz, şikâyet, kimlik doğrulama ve veri taleplerini işleyecek kişileri belirle.
- [ ] Sunucudan ayrı şifreli yedek ve kesinti uyarıları kur. Boş bir sunucuda geri yükleme ve sürüm geri dönüşü dene. Oturumları ve son silme taleplerini gözden geçir.

## Herkese açmadan önce

- [ ] Fiziksel Android ve iOS cihazları, ekran okuyucu, yavaş ağ, uzun konuşmalar ve hesap süresi dolma durumlarını dene. Tarayıcı testleri masaüstü Chrome ve farklı ekran genişlikleriyle sınırlı.
- [ ] Hedef sunucuda gerçekçi içerik hacmiyle gecikme, SQLite beklemeleri, bellek, CPU, ağ ve disk kullanımını ölç. Yerel 104 istek kapasite taahhüdü vermez.
- [ ] Spam kurallarını gerçek geri bildirimle ayarla. Etiket, şirket adı, telefon, ad ve imza kontrollerini insan incelemesiyle destekle. Dış güvenlik ve gizlilik değerlendirmesi yaptır.
- [ ] [X açılış taslağını](x-toplulugu.md) incele. Hesap, kullanıcı adı seçimi, paylaşım ve davetler henüz yapılmadı. Üye metinlerini izinsiz taşımayın.

## Kapsam dışında tutulanlar

Medya yükleme, yeniden paylaşma ve alıntılama, profilde gönderi sabitleme, görüntülenme sayacı, özel mesajlar, başvuru yönetimi, CV analizi, yapay zekâ, semantik arama, canlı bağlantı altyapısı ve ağır analiz sistemleri. Bunlar yayın için eksik sayılmıyor. İlk aşamada yeni ücretli AWS bileşeni planlanmıyor.
