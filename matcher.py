"""Kullanıcı profiline (bölüm, KPSS 68.1, Silahlı ÖGG, yaş 26) göre ilan eşleştirme motoru."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from config import (
    CATEGORY_KEYWORDS,
    EXCLUDE_ONLY_KEYWORDS,
    USER_PROFILE,
)


def tr_lower(text: str) -> str:
    """Türkçe karakterleri bozmadan küçük harfe çevirir."""
    if not text:
        return ""
    text = text.replace("İ", "i").replace("I", "ı")
    text = text.lower()
    # Combining dot temizliği (i\u0307 -> i)
    text = text.replace("\u0307", "")
    return text


def ascii_fold(text: str) -> str:
    """Türkçe harfleri ASCII karşılıklarına dönüştürür (ekstra eşleşme güvenliği için)."""
    t = tr_lower(text)
    table = str.maketrans("çğıöşü", "cgiosu")
    return t.translate(table)


@dataclass
class JobListing:
    job_id: str
    title: str
    url: str
    source: str
    institution: str = ""
    date_text: str = ""
    body_text: str = ""
    is_private: bool = False
    matched_categories: list[str] = field(default_factory=list)
    positions: list[str] = field(default_factory=list)
    kpss_note: str = ""
    score: int = 0


# İlan metninden alınacak kadro / pozisyon adlarını çıkarmak için kurallar
ROLE_PATTERNS: list[tuple[str, list[str]]] = [
    ("Biyomedikal Teknikeri", ["biyomedikal teknikeri", "biyomedikal cihaz", "biyomedikal"]),
    ("Sağlık Teknikeri", ["sağlık teknikeri", "saglik teknikeri"]),
    ("Raylı Sistemler Teknikeri / Personeli", ["raylı sistem", "rayli sistem", "tren teşkil", "tren teskil", "sinyalizasyon", "katener"]),
    ("Elektrik-Elektronik Teknikeri", ["elektrik-elektronik tekniker", "elektrik elektronik tekniker", "elektrik teknikeri", "elektronik teknikeri"]),
    ("Elektrik-Elektronik Teknisyeni", ["elektrik-elektronik teknisyen", "elektrik elektronik teknisyen", "elektrik teknisyeni", "elektronik teknisyeni"]),
    ("Bakım Onarım Personeli", ["bakım onarım", "bakim onarim", "bakım ve onarım", "endüstriyel bakım", "elektrikçi", "elektrikci"]),
    ("Koruma ve Güvenlik Görevlisi (Silahlı)", ["silahlı güvenlik", "silahli guvenlik", "silahlı özel güvenlik", "silahlı koruma"]),
    ("Koruma ve Güvenlik Görevlisi", ["koruma ve güvenlik", "koruma ve guvenlik", "güvenlik görevlisi", "guvenlik gorevlisi", "özel güvenlik"]),
    ("İnfaz ve Koruma Memuru", ["infaz ve koruma"]),
    ("Çarşı ve Mahalle Bekçisi", ["çarşı ve mahalle bekçisi", "bekçi alımı", "bekci alimi"]),
    ("Zabıta Memuru", ["zabıta memuru", "zabita memuru"]),
    ("Büro Personeli", ["büro personeli", "buro personeli"]),
    ("Destek Personeli", ["destek personeli"]),
    ("Veri Hazırlama ve Kontrol İşletmeni", ["veri hazırlama", "vhki"]),
    ("Bilgisayar İşletmeni", ["bilgisayar işletmeni", "bilgisayar isletmeni"]),
    ("Sürekli İşçi / Kamu İşçisi", ["sürekli işçi", "surekli isci", "kamu işçisi", "kamu iscisi"]),
    ("Tekniker", ["tekniker"]),
    ("Teknisyen", ["teknisyen"]),
]


def extract_positions(text: str, max_items: int = 4) -> list[str]:
    """İlan metninde geçen spesifik kadro/pozisyon isimlerini çıkarır."""
    t = tr_lower(text)
    found: list[str] = []
    for label, keywords in ROLE_PATTERNS:
        # Daha spesifik bir versiyonu zaten eklendiyse genel olanı atla
        if label == "Koruma ve Güvenlik Görevlisi" and "Koruma ve Güvenlik Görevlisi (Silahlı)" in found:
            continue
        if label == "Tekniker" and any("Tekniker" in x for x in found):
            continue
        if label == "Teknisyen" and any("Teknisyen" in x for x in found):
            continue
        if any(tr_lower(kw) in t for kw in keywords):
            found.append(label)
            if len(found) >= max_items:
                break
    return found


def is_kpss_free_posting(text: str) -> bool:
    """İlanın KPSS şartsız / noter kurası ile olup olmadığını kontrol eder."""
    t = tr_lower(text)
    return any(
        phrase in t
        for phrase in [
            "kpss şartı aranma",
            "kpss sarti aranma",
            "kpss şartsız",
            "kpss sartsiz",
            "noter kurası",
            "noter kurasi",
            "kura ile",
            "kura çekimi",
        ]
    )


def check_kpss_type_eligibility(text: str) -> tuple[bool, str]:
    """
    Kullanıcı Ön Lisans mezunu olduğu için sadece KPSS P93 puanına sahiptir.
    - KPSS şartsız / kura ilanları: UYGUN
    - P93 / Ön Lisans içeren ilanlar: UYGUN
    - Sadece Ortaöğretim (P94) veya sadece Lisans (P3) KPSS isteyen ilanlar: UYGUN DEĞİL
    """
    t = tr_lower(text)
    if is_kpss_free_posting(t):
        return True, "KPSS şartsız"

    has_p93 = any(
        k in t
        for k in [
            "p93",
            "kpssp93",
            "ön lisans",
            "önlisans",
            "on lisans",
            "onlisans",
            "meslek yüksekokul",
            "meslek yuksekokul",
            "2 yıllık",
            "iki yıllık",
        ]
    )
    has_p94 = any(
        k in t
        for k in [
            "p94",
            "kpssp94",
            "ortaöğretim",
            "ortaogretim",
            "lise mezunu",
            "lise ve dengi",
        ]
    )
    has_p3 = bool(re.search(r"\b(?:kpss)?p3\b", t)) or bool(
        re.search(r"(?<!ön\s)(?<!ön)(?<!on\s)(?<!on)\blisans\s+mezunu", t)
    )

    if has_p93:
        return True, "P93"

    # P93 / Ön lisans hiç geçmiyor ama Ortaöğretim (P94) veya Lisans (P3) geçiyorsa ele
    if has_p94:
        return False, "Sadece Ortaöğretim (P94)"
    if has_p3:
        return False, "Sadece Lisans (P3)"

    # Metinde eğitim düzeyi açıkça belirtilmemişse (kısa duyuru vb.) kaçırmamak için izin ver
    return True, "Belirsiz"


def has_any_associate_degree_opportunity(text: str) -> bool:
    """'Herhangi bir ön lisans programından mezun' gibi genel ön lisans (P93) fırsatlarını yakalar."""
    t = tr_lower(text)
    explicit_phrases = [
        "herhangi bir ön lisans",
        "herhangi bir önlisans",
        "herhangi bir on lisans",
        "herhangi bir onlisans",
        "ön lisans programlarının herhangi",
        "önlisans programlarının herhangi",
        "ön lisans bölümlerinin herhangi",
        "önlisans bölümlerinin herhangi",
        "yüksekokulların herhangi bir",
        "yuksekokullarin herhangi bir",
        "ön lisans mezunu olmak",
        "önlisans mezunu olmak",
        "herhangi bir meslek yüksekokul",
    ]
    if any(p in t for p in explicit_phrases):
        return True

    # Ayrıca P93 ile genel büro/destek/memur/koruma alımı varsa
    has_p93 = any(k in t for k in ["p93", "kpssp93", "ön lisans", "önlisans", "on lisans", "onlisans"])
    has_general_role = any(
        r in t
        for r in [
            "büro personeli",
            "buro personeli",
            "destek personeli",
            "koruma ve güvenlik",
            "memur",
            "veri hazırlama",
            "bilgisayar işletmeni",
            "infaz ve koruma",
        ]
    )
    return has_p93 and has_general_role


def analyze_kpss_requirement(text: str, user_kpss: float = USER_PROFILE["kpss_score"]) -> tuple[bool, str]:
    """
    Metindeki KPSS taban puan şartını analiz eder.
    Dönüş: (uygun_mu, aciklama_notu)
    """
    t = tr_lower(text)

    if is_kpss_free_posting(t):
        return True, "✅ KPSS şartsız / Kura ile"

    # Metinde geçen KPSS taban puanlarını bul (ör: "en az 60 puan", "65 ve üzeri", "P93 puan türünden 60")
    patterns = [
        r"(?:en\s+az|asgari|taban)\s*(?<!p)(\d{2})\s*(?:puan|ve\s+üzeri|ve\s+uzeri|\+)",
        r"kpss[^\.\n]{0,60}?(?<!p)(\d{2})\s*(?:puan|ve\s+üzeri|ve\s+uzeri)",
        r"p93[^\.\n]{0,40}?(?<!p)(\d{2})\s*(?:puan|ve\s+üzeri|ve\s+uzeri)",
        r"(?<!p)(\d{2})\s*(?:ve\s+üzeri|ve\s+uzeri)\s*puan",
    ]
    found_scores: list[int] = []
    for pat in patterns:
        for m in re.finditer(pat, t):
            val = int(m.group(1))
            if 50 <= val <= 90:
                found_scores.append(val)

    if not found_scores:
        return True, "ℹ️ KPSS P93 barajı detayda kontrol edilmeli"

    min_req = min(found_scores)
    max_req = max(found_scores)

    if min_req <= user_kpss:
        if max_req > user_kpss:
            return True, f"✅ KPSS P93 {min_req}+ kadro mevcut (bazı kadrolar {max_req}+)"
        return True, f"✅ KPSS P93 {min_req}+ (Puanın: {user_kpss})"

    # Tüm bulunan barajlar kullanıcının puanından (68.1) yüksekse
    return False, f"❌ KPSS barajı {min_req}+ (Puanın: {user_kpss})"


def check_age_requirement(text: str, user_age: int = USER_PROFILE["age"]) -> bool:
    """Yaş şartı açıkça 26'dan küçükse (ör. 25 yaşını doldurmamış) False döner."""
    t = tr_lower(text)
    for m in re.finditer(r"(\d{2})\s*yaşını\s*(?:doldurmamış|bitirmemiş|aşmamış)", t):
        limit = int(m.group(1))
        if 18 <= limit < user_age:
            return False
    return True


def evaluate_job(job: JobListing) -> bool:
    """
    İlanı kullanıcının profiline göre değerlendirir.
    Uygunsa job.matched_categories, job.kpss_note, job.score alanlarını doldurup True döner.
    """
    title_low = tr_lower(job.title)
    title_fold = ascii_fold(job.title)
    full_text = f"{job.title}\n{job.institution}\n{job.body_text}"
    full_low = tr_lower(full_text)
    full_fold = ascii_fold(full_text)

    # 1. Sonuç duyurusu / görevde yükselme / sadece akademik vb. kesin dışlamalar
    hard_title_excludes = [
        "sonuç", "sonuc", "görevde yükselme", "gorevde yukselme",
        "unvan değişikliği", "unvan degisikligi", "öğretim üyesi",
        "ogretim uyesi", "profesör", "profesor", "doçent", "docent",
        "araştırma görevlisi", "arastirma gorevlisi", "kaymakam",
        "müfettiş yardımcısı", "mufettis yardimcisi", "uzman yardımcısı",
        "uzman yardimcisi", "sınav giriş belgesi", "sinav giris belgesi",
    ]
    if any(ex in title_low or ex in title_fold for ex in hard_title_excludes):
        return False

    # 2. Kategori anahtar kelime eşleşmeleri
    matched: list[str] = []
    score = 0
    for cat_name, keywords in CATEGORY_KEYWORDS.items():
        cat_hit = False
        for kw in keywords:
            kw_low = tr_lower(kw)
            kw_fold = ascii_fold(kw)
            if kw_low in title_low or kw_fold in title_fold:
                cat_hit = True
                score += 5
            elif kw_low in full_low or kw_fold in full_fold:
                cat_hit = True
                score += 2
        if cat_hit:
            matched.append(cat_name)

    # 3. Eğer özel sektör ilanıysa mutlaka kullanıcının alanlarından biriyle eşleşmeli
    if job.is_private:
        if not matched:
            return False
        job.matched_categories = matched
        job.positions = extract_positions(full_text)
        job.score = score
        return True

    # 4. Kamu ilanında KPSS türü kontrolü: Sadece Ortaöğretim (P94) veya sadece Lisans (P3) ise ELE
    kpss_type_ok, _ = check_kpss_type_eligibility(full_text)
    if not kpss_type_ok:
        return False

    # 5. "Herhangi bir ön lisans mezunu" (KPSS P93) fırsatı varsa ekle
    if has_any_associate_degree_opportunity(full_text):
        matched.append("🎓 Genel Ön Lisans (P93)")
        score += 3

    # 6. Hâlâ eşleşme yoksa genel ön lisans tekniker/işçi kontrolü
    if not matched:
        if any(ex in full_low or ex in full_fold for ex in EXCLUDE_ONLY_KEYWORDS):
            return False

        has_p93_level = any(
            lv in full_low
            for lv in ["p93", "kpssp93", "ön lisans", "on lisans", "önlisans", "onlisans"]
        )
        has_role = any(
            rl in full_low
            for rl in ["tekniker", "sürekli işçi", "surekli isci"]
        )
        if has_p93_level and has_role:
            matched.append("🏛️ Ön Lisans (P93) Kamu Alımı")
            score += 2
        else:
            return False

    # 7. KPSS puan kontrolü (68.1)
    kpss_ok, kpss_note = analyze_kpss_requirement(full_text)
    if not kpss_ok:
        return False

    # 8. Yaş kontrolü (26)
    if not check_age_requirement(full_text):
        return False

    job.matched_categories = matched
    job.positions = extract_positions(full_text)
    job.kpss_note = kpss_note
    job.score = score
    return True
