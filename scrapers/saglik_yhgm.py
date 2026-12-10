"""Sağlık Bakanlığı YHGM (Biyomedikal Teknikeri, Koruma ve Güvenlik, Sürekli İşçi alımları)."""

from __future__ import annotations

import re
from urllib.parse import urljoin
from bs4 import BeautifulSoup

from matcher import JobListing, tr_lower
from scrapers import fetch_text, make_session, stable_id

YHGM_URL = "https://yhgm.saglik.gov.tr/"


def scrape_saglik_yhgm(max_details: int = 8) -> list[JobListing]:
    session = make_session()
    try:
        html_text = fetch_text(session, YHGM_URL)
    except Exception as exc:
        print(f"[saglik_yhgm] Sayfa alınamadı: {exc}")
        return []

    soup = BeautifulSoup(html_text, "html.parser")
    seen: set[str] = set()
    jobs: list[JobListing] = []

    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        title = re.sub(r"\s+", " ", a.get_text(" ", strip=True)).strip()
        if len(title) < 20:
            continue

        t_low = tr_lower(title)
        if not any(
            k in t_low
            for k in ["işçi alım", "isci alim", "personel alım", "personel alim", "sözleşmeli", "kura", "biyomedikal", "güvenlik", "tekniker"]
        ):
            continue
        if any(
            skip in t_low
            for skip in ["daire başkanlığı", "sonuç", "sonuc", "tayin", "nakil", "kur'a sonuç", "mazeret", "görevde yükselme"]
        ):
            continue

        full_url = urljoin(YHGM_URL, href)
        if full_url in seen:
            continue
        seen.add(full_url)

        body_text = ""
        if len(jobs) < max_details:
            try:
                detail_html = fetch_text(session, full_url)
                dsoup = BeautifulSoup(detail_html, "html.parser")
                for tag in dsoup(["script", "style", "nav", "footer", "header"]):
                    tag.decompose()
                body_text = re.sub(r"\s+", " ", dsoup.get_text(" ", strip=True))[:8000]
            except Exception:
                pass

        jobs.append(
            JobListing(
                job_id=stable_id("yhgm", full_url),
                title=title,
                url=full_url,
                source="Sağlık Bakanlığı (YHGM)",
                institution="T.C. Sağlık Bakanlığı",
                body_text=body_text,
            )
        )

    return jobs
