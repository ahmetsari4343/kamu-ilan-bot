"""ilan.memurlar.net (Kariyer Kapısı, SBB Kamu İlan, İŞKUR Kamu, Bakanlık & Üniversite alımları)."""

from __future__ import annotations

import re
from urllib.parse import urljoin
from bs4 import BeautifulSoup

from config import GENERAL_PUBLIC_HINTS
from matcher import JobListing, tr_lower
from scrapers import fetch_text, make_session, stable_id

BASE_URL = "https://ilan.memurlar.net/"
LIST_URLS = [
    "https://ilan.memurlar.net/",
    "https://ilan.memurlar.net/kategori/4b-ilanlari/?Expire=false",
    "https://ilan.memurlar.net/kategori/daimi-isci-ilanlari/?Expire=false",
    "https://ilan.memurlar.net/kategori/gecici-isci-ilanlari/?Expire=false",
    "https://ilan.memurlar.net/kategori/genel-ilanlar/?Expire=false",
]


def _should_inspect_detail(title: str) -> bool:
    t = tr_lower(title)
    skip = [
        "öğretim üyesi", "ogretim uyesi", "öğretim görevlisi", "ogretim gorevlisi",
        "araştırma görevlisi", "arastirma gorevlisi", "müfettiş yardımcısı",
        "uzman yardımcısı", "hakim", "savcı", "kaymakam", "bilişim personeli",
    ]
    if any(s in t for s in skip):
        return False
    return any(h in t for h in GENERAL_PUBLIC_HINTS) or any(
        k in t
        for k in [
            "biyomedikal", "raylı", "tcdd", "türasaş", "elektrik",
            "elektronik", "güvenlik", "guvenlik", "bakım", "sağlık",
            "belediye", "üniversite", "bakanlı",
        ]
    )


def scrape_memurlar_ilan(max_details: int = 30) -> list[JobListing]:
    session = make_session()
    candidates: dict[str, tuple[str, str]] = {}

    for list_url in LIST_URLS:
        try:
            html_text = fetch_text(session, list_url, default_encoding="windows-1254")
        except Exception as exc:
            print(f"[memurlar] Liste alınamadı ({list_url}): {exc}")
            continue

        soup = BeautifulSoup(html_text, "html.parser")
        for a in soup.find_all("a", href=True):
            href = a["href"].strip()
            if "/ilan/" not in href or not href.endswith(".html"):
                continue
            full_url = urljoin("https://ilan.memurlar.net", href)
            title = re.sub(r"\s+", " ", a.get_text(" ", strip=True)).strip()
            if len(title) < 12:
                continue
            # Tekrarlayan başlık özetlerini kısalt
            if len(title) > 115:
                title = title[:112].rsplit(" ", 1)[0] + "..."
            if full_url not in candidates:
                candidates[full_url] = (title, full_url)

    jobs: list[JobListing] = []
    inspected = 0
    for url, (title, _) in candidates.items():
        if not _should_inspect_detail(title):
            continue
        if inspected >= max_details:
            break
        inspected += 1

        body_text = ""
        try:
            detail_html = fetch_text(session, url, default_encoding="windows-1254")
            dsoup = BeautifulSoup(detail_html, "html.parser")
            for tag in dsoup(["script", "style", "nav", "footer", "header", "form", "aside"]):
                tag.decompose()
            root = dsoup.body or dsoup
            raw_text = re.sub(r"\s+", " ", root.get_text(" ", strip=True))
            # Memurlar.net üst menü / şikayet formu gürültüsünü temizle
            for marker in ["Şikayet Et", "Ana sayfa"]:
                idx = raw_text.find(marker)
                if 0 <= idx < 1500:
                    raw_text = raw_text[idx + len(marker):].strip()
            # Alt kısımdaki 'Benzer / Diğer İlanlar' ve site footer'ını kes (yanlış eşleşmeyi önler)
            for end_marker in [
                "Memurlar.Net Hakkımızda",
                "Hakkımızda Künye",
                "İlanı Paylaş",
                "Benzer İlanlar",
                "Diğer İlanlar",
                "Son Eklenen İlanlar",
            ]:
                eidx = raw_text.find(end_marker)
                if eidx > 200:
                    raw_text = raw_text[:eidx].strip()
            body_text = raw_text[:18000]
        except Exception as exc:
            print(f"[memurlar] Detay alınamadı ({url}): {exc}")

        source_label = "Kariyer Kapısı / Kamu İlan (Memurlar.net)"
        low_body = tr_lower(body_text)
        if "iskur" in low_body or "işkur" in low_body:
            source_label = "İŞKUR / Kamu İlan (Memurlar.net)"
        elif "kariyer kapısı" in low_body or "kariyerkapisi" in low_body:
            source_label = "Kariyer Kapısı (Memurlar.net)"

        jobs.append(
            JobListing(
                job_id=stable_id("memurlar", url),
                title=title,
                url=url,
                source=source_label,
                body_text=body_text,
            )
        )

    return jobs
