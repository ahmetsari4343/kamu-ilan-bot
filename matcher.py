"""Kullanıcı profiline (Ön Lisans KPSS P93 68.1, bölümler, Silahlı ÖGG, yaş 26) göre ilan eşleştirme motoru."""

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
    text = text.replace("\u0307", "")
    return text


def ascii_fold(text: str) -> str:
    """Türkçe harfleri ASCII karşılıklarına dönüştürür."""
    t = tr_lower(text)
    return t.translate(str.maketrans("çğıöşü", "cgiosu"))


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
    apply_url: str = ""
    apply_label: str = ""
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


def extract_apply_url(text: str, fallback_url: str = "") -> tuple[str, str]:
    """İlan metninden resmi başvuru ekranı linkini (Kariyer Kapısı, İŞKUR, e-Devlet, kurum) çıkarır."""
    t = tr_lower(text)

    # 1. Kariyer Kapısı
    if any(k in t for k in ["kariyerkapisi", "kariyer kapısı", "kariyer kapisi"]):
        return "https://kariyerkapisi.gov.tr/isealim", "Kariyer Kapısı Başvuru Ekranı"

    # 2. İŞKUR
    if any(k in t for k in ["esube.iskur.gov.tr", "işkur", "iskur"]):
        return "https://esube.iskur.gov.tr/Istihdam/AcikIsIlanAra.aspx", "İŞKUR Başvuru Ekranı"

    # 3. Jandarma / PTM
    if "vatandas.jandarma.gov.tr" in t or "jsga" in t:
        return "https://vatandas.jandarma.gov.tr/PTM/Giris", "Jandarma PTM Başvuru Ekranı"

    # 4. Metin içinde doğrudan geçen .gov.tr veya .edu.tr linkleri
    urls = re.findall(r"https?://[^\s\)\"<>]+?\.(?:gov|edu)\.tr[^\s\)\"<>]*", text, re.I)
    for u in urls:
        clean = u.rstrip(".,;:)")
        if "resmigazete.gov.tr" not in clean.lower():
            return clean, "Resmi Başvuru / Kurum Sayfası"

    # 5. e-Devlet
    if "turkiye.gov.tr" in t or "e-devlet" in t:
        return "https://www.turkiye.gov.tr/", "e-Devlet Başvuru Ekranı"

    return fallback_url, "İlan / Başvuru Sayfası"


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


def _is_context_p94_or_p3_only(text_low: str, pos: int) -> bool:
    """
    Eşleşen anahtar kelimenin bulunduğu cümle/kadro bloğuna bakar.
    Eğer bu kadro açıkça Ortaöğretim (lise/P94/Teknisyen) veya Lisans (mühendislik/P3) içinse True döner.
    """
    before_raw = text_low[max(0, pos - 60): pos]
    # Önceki cümleden taşmayı önlemek için son noktadan sonrasını al
    before_clause = before_raw.rsplit(".", 1)[-1]
    after_clause = text_low[pos: min(len(text_low), pos + 150)].split(".", 1)[0]
    clause = before_clause + after_clause

    # "Teknisyen (...)" kadroları kamu alımlarında ortaöğretim (P94) kadrosudur
    if "teknisyen" in before_clause and "tekniker" not in clause:
        return True

    if any(
        k in clause
        for k in [
            "ortaöğretim",
            "ortaogretim",
            "p94",
            "kpssp94",
            "lise mezunu",
            "lise ve dengi",
            "mühendisliği",
            "muhendisligi",
            "mühendis",
            "p3 puan",
            "kpssp3",
            "fakültelerin",
        ]
    ):
        if not any(k in clause for k in ["ön lisans", "önlisans", "on lisans", "onlisans", "tekniker", "p93", "meslek yüksekokul"]):
            return True

    return False


def check_p93_presence(text: str) -> bool:
    """İlan metninde gerçekten Ön Lisans / KPSS P93 alımı olup olmadığını doğrular."""
    t = tr_lower(text)
    if is_kpss_free_posting(t):
        return True

    # Negatif cümleleri temizle ("önlisans veya lisans ... mezunu olmamak")
    cleaned = re.sub(
        r"herhangi\s+bir\s+ön\s?lisans\s+veya\s+lisans[^\.]{0,90}?(?:olmamak|kayıtlı\s+öğrenci)",
        " ",
        t,
    )
    return any(
        k in cleaned
        for k in ["p93", "kpssp93", "ön lisans", "önlisans", "on lisans", "onlisans", "meslek yüksekokul"]
    )


def has_any_associate_degree_opportunity(text: str) -> bool:
    """
    Sadece gerçekten 'herhangi bir ön lisans programından mezun' (P93) kabul eden ilanları yakalar.
    Negatif ifadeleri ('herhangi bir önlisans mezunu olmamak') kesinlikle hariç tutar.
    """
    t = tr_lower(text)
    # Negatif öğrenci/mezun olmamak şartlarını temizle
    cleaned = re.sub(
        r"herhangi\s+bir\s+ön\s?lisans[^\.]{0,110}?(?:olmamak|bulunmamak)",
        " ",
        t,
    )
    explicit_phrases = [
        "herhangi bir ön lisans program",
        "herhangi bir önlisans program",
        "herhangi bir on lisans program",
        "herhangi bir onlisans program",
        "herhangi bir ön lisans bölüm",
        "herhangi bir önlisans bölüm",
        "ön lisans programlarının herhangi",
        "önlisans programlarının herhangi",
        "ön lisans bölümlerinin herhangi",
        "önlisans bölümlerinin herhangi",
        "yüksekokulların herhangi bir",
        "yuksekokullarin herhangi bir",
        "herhangi bir meslek yüksekokul",
        "yükseköğretim kurumlarının herhangi bir ön lisans",
        "yükseköğretim kurumlarının herhangi bir önlisans",
    ]
    return any(p in cleaned for p in explicit_phrases)


def analyze_kpss_requirement(text: str, user_kpss: float = USER_PROFILE["kpss_score"]) -> tuple[bool, str]:
    """
    Özellikle KPSS P93 taban puan şartını analiz eder.
    Parantez içindeki yazım şekillerini de ('asgari 70 (yetmiş) ve üzerinde') yakalar!
    """
    t = tr_lower(text)

    if is_kpss_free_posting(t):
        return True, "✅ KPSS şartsız / Kura ile"

    # Parantez içi yazı sayılarını ("70 (yetmiş)") temizleyerek sadeleştir: "70 (yetmiş)" -> "70"
    norm = re.sub(r"(\d{2})\s*\([^)]{1,25}\)", r"\1", t)

    # 1. Önce DOĞRUDAN P93 / Ön Lisans yakınındaki taban puanları kontrol et
    p93_scores: list[int] = []
    for m in re.finditer(r"(?:kpss\s*)?p93|ön\s?lisans", norm):
        snippet = norm[m.start(): min(len(norm), m.start() + 180)]
        for sm in re.finditer(
            r"(?:en\s+az|asgari|taban)\s*(?<!p)(\d{2})\s*(?:puan|ve\s+üzeri|ve\s+uzeri|\+)?|(?<!p)(\d{2})\s*(?:ve\s+üzeri|ve\s+uzeri)\s*puan",
            snippet,
        ):
            val_str = sm.group(1) or sm.group(2)
            if val_str:
                val = int(val_str)
                if 50 <= val <= 90:
                    p93_scores.append(val)

    if p93_scores:
        min_p93 = min(p93_scores)
        max_p93 = max(p93_scores)
        if min_p93 <= user_kpss:
            if max_p93 > user_kpss:
                return True, f"✅ KPSS P93 {min_p93}+ kadro mevcut (bazı kadrolar {max_p93}+)"
            return True, f"✅ KPSS P93 {min_p93}+ (Puanın: {user_kpss})"
        return False, f"❌ KPSS P93 barajı {min_p93}+ (Puanın: {user_kpss})"

    # 2. Genel KPSS taban puanı kontrolü (tüm ilan için tek baraj yazıldıysa)
    general_scores: list[int] = []
    patterns = [
        r"(?:en\s+az|asgari|taban)\s*(?<!p)(\d{2})\s*(?:puan|ve\s+üzeri|ve\s+uzeri|\+)",
        r"kpss[^\.\n]{0,70}?(?<!p)(\d{2})\s*(?:puan|ve\s+üzeri|ve\s+uzeri)",
        r"(?<!p)(\d{2})\s*(?:ve\s+üzeri|ve\s+uzeri)\s*puan",
    ]
    for pat in patterns:
        for m in re.finditer(pat, norm):
            val = int(m.group(1))
            if 50 <= val <= 90:
                general_scores.append(val)

    if not general_scores:
        return True, "ℹ️ KPSS P93 barajı detayda kontrol edilmeli"

    min_req = min(general_scores)
    max_req = max(general_scores)
    if min_req <= user_kpss:
        if max_req > user_kpss:
            return True, f"✅ KPSS P93 {min_req}+ kadro mevcut (bazı kadrolar {max_req}+)"
        return True, f"✅ KPSS P93 {min_req}+ (Puanın: {user_kpss})"

    return False, f"❌ KPSS barajı {min_req}+ (Puanın: {user_kpss})"


def check_age_requirement(text: str, user_age: int = USER_PROFILE["age"]) -> bool:
    """Yaş şartı açıkça 26'dan küçükse False döner."""
    t = tr_lower(text)
    for m in re.finditer(r"(\d{2})\s*yaşını\s*(?:doldurmamış|bitirmemiş|aşmamış)", t):
        limit = int(m.group(1))
        if 18 <= limit < user_age:
            return False
    return True


def evaluate_job(job: JobListing) -> bool:
    """
    İlanı kullanıcının profiline göre değerlendirir.
    Sadece Ön Lisans (KPSS P93 <= 68.1) veya KPSS şartsız uygun ilanları kabul eder.
    """
    title_low = tr_lower(job.title)
    title_fold = ascii_fold(job.title)
    full_text = f"{job.title}\n{job.institution}\n{job.body_text}"
    full_low = tr_lower(full_text)
    full_fold = ascii_fold(full_text)

    # 1. Kesin dışlamalar
    hard_title_excludes = [
        "sonuç", "sonuc", "görevde yükselme", "gorevde yukselme",
        "unvan değişikliği", "unvan degisikligi", "öğretim üyesi",
        "ogretim uyesi", "profesör", "profesor", "doçent", "docent",
        "araştırma görevlisi", "arastirma gorevlisi", "kaymakam",
        "müfettiş yardımcısı", "mufettis yardimcisi", "uzman yardımcısı",
        "uzman yardimcisi", "sınav giriş belgesi", "sinav giris belgesi",
        "restoratör", "restorator",
    ]
    if any(ex in title_low or ex in title_fold for ex in hard_title_excludes):
        return False

    # 2. Özel sektör ilanıysa doğrudan kategori kontrolü
    if job.is_private:
        matched_priv: list[str] = []
        score_priv = 0
        for cat_name, keywords in CATEGORY_KEYWORDS.items():
            if any(tr_lower(kw) in full_low or ascii_fold(kw) in full_fold for kw in keywords):
                matched_priv.append(cat_name)
                score_priv += 5
        if not matched_priv:
            return False
        job.matched_categories = matched_priv
        job.positions = extract_positions(full_text)
        job.apply_url, job.apply_label = job.url, "Eleman.net Başvuru Ekranı"
        job.score = score_priv
        return True

    # 3. Kamu ilanında mutlaka P93 / Ön Lisans veya KPSS şartsız olmalı!
    if not check_p93_presence(full_text):
        return False

    # 4. KPSS P93 taban puan kontrolü (68.1)
    kpss_ok, kpss_note = analyze_kpss_requirement(full_text)
    if not kpss_ok:
        return False

    # 5. Yaş kontrolü (26)
    if not check_age_requirement(full_text):
        return False

    # 6. Bağlam duyarlı kategori eşleştirme (P94-only veya Mühendis-only kadroları ele!)
    kpss_free = is_kpss_free_posting(full_text)
    matched: list[str] = []
    score = 0

    for cat_name, keywords in CATEGORY_KEYWORDS.items():
        cat_hit = False
        for kw in keywords:
            kw_low = tr_lower(kw)
            # Başlıkta geçiyorsa doğrudan kontrol
            if kw_low in title_low:
                cat_hit = True
                score += 5
                continue
            # Metin içinde geçtiği tüm yerlere bak; en az biri P94/P3-only DEĞİLSE geçerli say
            for m in re.finditer(re.escape(kw_low), full_low):
                if kpss_free or not _is_context_p94_or_p3_only(full_low, m.start()):
                    cat_hit = True
                    score += 3
                    break
        if cat_hit:
            matched.append(cat_name)

    # 7. "Herhangi bir ön lisans programından mezun" (KPSS P93) fırsatı
    if has_any_associate_degree_opportunity(full_text):
        matched.append("🎓 Herhangi Bir Ön Lisans (P93)")
        score += 4

    if not matched:
        return False

    job.matched_categories = matched
    job.positions = extract_positions(full_text)
    job.kpss_note = kpss_note
    job.apply_url, job.apply_label = extract_apply_url(full_text, fallback_url=job.url)
    job.score = score
    return True
