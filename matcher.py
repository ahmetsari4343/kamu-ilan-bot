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
    kpss_note: str = ""
    score: int = 0


def analyze_kpss_requirement(text: str, user_kpss: float = USER_PROFILE["kpss_score"]) -> tuple[bool, str]:
    """
    Metindeki KPSS taban puan şartını analiz eder.
    Dönüş: (uygun_mu, aciklama_notu)
    """
    t = tr_lower(text)

    # KPSS şartsız / kura / işçi alımı tespiti
    if any(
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
    ):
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
        return True, "ℹ️ KPSS barajı detayda kontrol edilmeli"

    min_req = min(found_scores)
    max_req = max(found_scores)

    if min_req <= user_kpss:
        if max_req > user_kpss:
            return True, f"✅ KPSS {min_req}+ kadro mevcut (bazı kadrolar {max_req}+)"
        return True, f"✅ KPSS {min_req}+ (Puanın: {user_kpss})"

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
    # Başlıkta açıkça sonuç/görevde yükselme/akademik geçiyorsa direkt ele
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
        job.score = score
        return True

    # 4. Kamu ilanında genel dışlama kontrolü (eğer doğrudan kategori eşleşmesi yoksa)
    if not matched:
        if any(ex in full_low or ex in full_fold for ex in EXCLUDE_ONLY_KEYWORDS):
            return False

        # Ön lisans / lise genel destek veya koruma/tekniker/teknisyen alımı mı?
        has_level = any(
            lv in full_low
            for lv in ["ön lisans", "on lisans", "önlisans", "onlisans", "ortaöğretim", "ortaogretim", "lise mezunu"]
        )
        has_role = any(
            rl in full_low
            for rl in ["tekniker", "teknisyen", "destek personeli", "büro personeli", "buro personeli", "sürekli işçi", "surekli isci"]
        )
        if has_level and has_role:
            matched.append("🏛️ Ön Lisans / Lise Kamu Alımı")
            score += 2
        else:
            return False

    # 5. KPSS puan kontrolü (68.1)
    kpss_ok, kpss_note = analyze_kpss_requirement(full_text)
    if not kpss_ok:
        return False

    # 6. Yaş kontrolü (26)
    if not check_age_requirement(full_text):
        return False

    job.matched_categories = matched
    job.kpss_note = kpss_note
    job.score = score
    return True
