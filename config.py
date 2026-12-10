"""Kullanıcı profili ve ilan filtreleme yapılandırması."""

USER_PROFILE = {
    "telegram_username": "@hamza07a",
    "age": 26,
    "height_cm": 180,
    "weight_kg": 81,
    "kpss_score": 68.1,
    "kpss_type": "Ön Lisans (P93)",
    "city": "Tüm Türkiye (Şehir fark etmez)",
    "education": [
        "Ön Lisans: Biyomedikal Cihaz Teknolojisi",
        "Ön Lisans: Raylı Sistemler Elektrik-Elektronik",
        "Lise: Elektrik-Elektronik Teknolojisi (Endüstriyel Bakım Onarım)",
    ],
    "certificates": [
        "Silahlı Özel Güvenlik Görevlisi (ÖGG) Kimlik Kartı",
    ],
}

# Kategorilere göre doğrudan eşleşen anahtar kelimeler (Türkçe küçük harfe normalize edilir)
CATEGORY_KEYWORDS = {
    "🏥 Biyomedikal": [
        "biyomedikal",
        "tıbbi cihaz",
        "tibbi cihaz",
        "medikal cihaz",
        "biyomedikal cihaz",
        "biyomedikal teknikeri",
        "sağlık teknikeri",
        "saglik teknikeri",
    ],
    "🚆 Raylı Sistemler": [
        "raylı sistem",
        "rayli sistem",
        "tcdd",
        "türasaş",
        "turasas",
        "tren teşkil",
        "tren teskil",
        "demiryolu",
        "sinyalizasyon",
        "katener",
        "elektrifikasyon",
        "metro",
        "tramvay",
    ],
    "⚡ Elektrik-Elektronik / Bakım Onarım": [
        "elektrik-elektronik",
        "elektrik elektronik",
        "elektrik teknikeri",
        "elektronik teknikeri",
        "elektrik teknisyeni",
        "elektronik teknisyeni",
        "endüstriyel bakım",
        "endustriyel bakim",
        "bakım onarım",
        "bakim onarim",
        "bakım ve onarım",
        "bakim ve onarim",
        "elektrikçi",
        "elektrikci",
        "otomasyon tekniker",
        "otomasyon teknisyen",
        "mekatronik tekniker",
    ],
    "🛡️ Silahlı Özel Güvenlik": [
        "koruma ve güvenlik",
        "koruma ve guvenlik",
        "özel güvenlik",
        "ozel guvenlik",
        "silahlı güvenlik",
        "silahli guvenlik",
        "güvenlik görevlisi",
        "guvenlik gorevlisi",
        "silahlı koruma",
        "bekçi alımı",
        "bekci alimi",
        "çarşı ve mahalle bekçisi",
        "carsi ve mahalle bekcisi",
        "infaz ve koruma",
    ],
}

# Genel kamu personel alımı başlıklarında detay incelemesini tetikleyen ifadeler
GENERAL_PUBLIC_HINTS = [
    "sözleşmeli personel",
    "sozlesmeli personel",
    "4/b",
    "kamu işçisi",
    "kamu iscisi",
    "sürekli işçi",
    "surekli isci",
    "işçi alımı",
    "isci alimi",
    "destek personeli",
    "tekniker",
    "teknisyen",
    "personel alımı",
    "personel alimi",
    "personel alacak",
    "memur alımı",
    "memur alimi",
    "işkur",
    "iskur",
]

# Sadece lisans/akademik kadrolara yönelik ilanları elemek için dışlama ifadeleri
# (Eğer ilanda kullanıcının doğrudan bölüm/güvenlik anahtar kelimeleri yoksa elenir)
EXCLUDE_ONLY_KEYWORDS = [
    "öğretim üyesi",
    "ogretim uyesi",
    "öğretim görevlisi",
    "ogretim gorevlisi",
    "araştırma görevlisi",
    "arastirma gorevlisi",
    "profesör",
    "profesor",
    "doçent",
    "docent",
    "doktor öğretim",
    "müfettiş yardımcısı",
    "mufettis yardimcisi",
    "uzman yardımcısı",
    "uzman yardimcisi",
    "kaymakam adaylığı",
    "kaymakam adayligi",
    "hakim ve savcı",
    "avukat alımı",
    "görevde yükselme",
    "gorevde yukselme",
    "unvan değişikliği",
    "unvan degisikligi",
    "sözlü sınav sonuç",
    "sozlu sinav sonuc",
    "sınav sonuç listesi",
    "sinav sonuc listesi",
    "sonuç duyurusu",
    "sonuc duyurusu",
    "yerleştirme sonuç",
    "yerlestirme sonuc",
    "bilişim personeli",
    "bilisim personeli",
]

# Özel sektör aramaları için eleman.net kategori/arama slug'ları
PRIVATE_SECTOR_SEARCHES = [
    ("🏥 Biyomedikal", "https://www.eleman.net/is-ilanlari/biyomedikal"),
    ("⚡ Elektrik-Elektronik", "https://www.eleman.net/is-ilanlari/elektrik-elektronik"),
    ("🛡️ Güvenlik Görevlisi", "https://www.eleman.net/is-ilanlari/guvenlik-gorevlisi"),
    ("🔧 Bakım Onarım", "https://www.eleman.net/is-ilanlari/bakim-onarim"),
]

REQUEST_TIMEOUT = 15
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)
