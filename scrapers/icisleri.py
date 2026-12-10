"""T.C. İçişleri Bakanlığı personel alımı duyuruları tarayıcısı."""

from __future__ import annotations

import re
from urllib.parse import urljoin
from bs4 import BeautifulSoup

from matcher import JobListing, tr_lower
from scrapers import fetch_text, make_session, stable_id

DUYURULAR_URL = "https://www.icisleri.gov.tr/duyurular"


def scrape_icisleri(max_details: int = 12) -> list[JobListing]:
    session = make_session()
    try:
        html_text = fetch_text(session, DUYURULAR_URL)
    except Exception as exc:
        print(f"[icisleri] Duyuru listesi alınamadı: {exc}")
        return []

    soup = BeautifulSoup(html_text, "html.parser")
    seen_urls: set[str] = set()
    jobs: list[JobListing] = []

    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        title = re.sub(r"\s+", " ", a.get_text(" ", strip=True)).strip()
        if len(title) < 15:
            continue

        t_low = tr_lower(title)
        if not any(
            k in t_low
            for k in ["personel alım", "personel alim", "sözleşmeli personel", "sozlesmeli personel", "işçi alım", "isci alim", "koruma ve güvenlik"]
        ):
            continue
        if any(
            skip in t_low
            for skip in ["sonuç", "sonuc", "görevde yükselme", "unvan değişikliği", "kaymakam", "bilişim personeli"]
        ):
            continue

        full_url = urljoin("https://www.icisleri.gov.tr", href)
        if full_url in seen_urls:
            continue
        seen_urls.add(full_url)

        body_text = ""
        if len(jobs) < max_details:
            try:
                detail_html = fetch_text(session, full_url)
                dsoup = BeautifulSoup(detail_html, "html.parser")
                for tag in dsoup(["script", "style", "nav", "footer", "header"]):
                    tag.decompose()
                body_text = re.sub(r"\s+", " ", dsoup.get_text(" ", strip=True))[:10000]
            except Exception as exc:
                print(f"[icisleri] Detay alınamadı ({full_url}): {exc}")

        jobs.append(
            JobListing(
                job_id=stable_id("icisleri", full_url),
                title=title,
                url=full_url,
                source="T.C. İçişleri Bakanlığı",
                institution="İçişleri Bakanlığı",
                body_text=body_text,
            )
        )

    return jobs
