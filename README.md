# 📢 Kamu & Özel Sektör İş İlanı Takip Botu

Bu bot, profiline uygun **kamu personel alımlarını** her gün otomatik olarak (günde 3 kez: **09:00, 14:00, 19:00**) tarar ve yeni bir uygun ilan çıktığında sana **Telegram** üzerinden mesaj gönderir.

Ayrıca Telegram'dan bota **`özel`** yazdığında sana uygun **özel sektör** ilanlarını da listeler.

> **%100 Ücretsizdir:** Yapay zeka API'si veya ücretli sunucu kullanmaz. GitHub Actions + Telegram Bot API üzerinde günlük token/kredi kesintisi olmadan çalışır.

---

## 👤 Kayıtlı Profil
- **Ön Lisans:** Biyomedikal Cihaz Teknolojisi & Raylı Sistemler Elektrik-Elektronik
- **Lise:** Elektrik-Elektronik Teknolojisi (Endüstriyel Bakım Onarım)
- **KPSS:** 68,1 (Ön Lisans P93) — *70+ barajlı ilanları otomatik eler, 60/65/KPSS şartsız alımları öne çıkarır*
- **Belge:** Silahlı Özel Güvenlik Görevlisi (ÖGG)
- **Yaş / Boy / Kilo:** 26 yaş, 180 cm, 81 kg
- **Şehir:** Tüm Türkiye (fark etmez)

## 🔍 Taranan Kaynaklar
- **Kariyer Kapısı / SBB Kamu İlan / İŞKUR Kamu** (`ilan.memurlar.net` üzerinden detaylı kadro & KPSS analizi)
- **T.C. İçişleri Bakanlığı** (`icisleri.gov.tr/duyurular`)
- **T.C. Resmî Gazete** (`resmigazete.gov.tr` — Çeşitli İlanlar PDF metin taraması)
- **T.C. Sağlık Bakanlığı (YHGM)** (`yhgm.saglik.gov.tr`)
- **Özel Sektör** (`eleman.net` — sadece Telegram'da `özel` yazdığında çalışır)

---

## 🚀 5 Dakikada Ücretsiz Kurulum (GitHub Actions + Telegram)

### 1. Telegram Botunu Oluştur (1 dk)
1. Telegram'da **[@BotFather](https://t.me/BotFather)** hesabını aç ve `/newbot` yaz.
2. Botuna bir isim ver (ör: `Hamza Kamu Bot`) ve sonu `bot` ile biten bir kullanıcı adı seç (ör: `hamza_kamu_ilan_bot`).
3. BotFather sana bir **HTTP API Token** verecek (ör: `123456789:ABCdef...`). Bunu kopyala -> bu senin **`TELEGRAM_BOT_TOKEN`** değerin.
4. Oluşturduğun yeni botu Telegram'da aç ve **`/start`** tuşuna bas (ilk mesajı senin başlatman gerekir).

### 2. Telegram Chat ID'ni Öğren (30 sn)
1. Telegram'da **[@userinfobot](https://t.me/userinfobot)** hesabına `/start` yaz.
2. Sana döndüğü **`Id`** numarasını (ör: `987654321`) kopyala -> bu senin **`TELEGRAM_CHAT_ID`** değerin.

### 3. GitHub'a Yükle ve Gizli Anahtarları (Secrets) Ekle (2 dk)
1. GitHub'da yeni bir repo oluştur (ör: `kamu-ilan-bot`) ve bu klasördeki tüm dosyaları yükle.
   - *İpucu:* Reponu **Public (Herkese Açık)** yaparsan GitHub Actions tamamen sınırsız ücretsizdir. (Bot token'ların `Secrets` içinde şifreli saklandığı için kimse göremez.)
2. Repoda **Settings → Secrets and variables → Actions → New repository secret** yolunu izle ve şu iki secret'ı ekle:
   - `TELEGRAM_BOT_TOKEN` = BotFather'dan aldığın token
   - `TELEGRAM_CHAT_ID` = Kendi sayısal Telegram ID'n
3. **Settings → Actions → General → Workflow permissions** kısmında **"Read and write permissions"** seçeneğini işaretle ve kaydet (botun gönderdiği ilanları hatırlaması için gerekli).
4. **Actions** sekmesine gir, **"Kamu İlan Kontrolü"** iş akışını seç ve **"Run workflow"** diyerek ilk testini hemen çalıştır!

---

## 💬 Telegram Komutları
Botun sohbet ekranına şunları yazabilirsin (15 dakika içinde otomatik yanıtlar):
- `özel` — Sana uygun güncel **özel sektör** ilanlarını listeler
- `kamu` — Güncel uygun **kamu** ilanlarını anında yeniden tarayıp gönderir
- `/profil` — Kayıtlı profilini ve komut listesini gösterir

*(Kriterlerini değiştirmek istersen sadece `config.py` dosyasını düzenlemen yeterlidir.)*
