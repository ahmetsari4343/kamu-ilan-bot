"""T.C. Resmî Gazete — Çeşitli İlanlar (Kamu personel alımı PDF'lerini okur)."""

from __future__ import annotations

import io
import re
from urllib.parse import urljoin
from bs4 import BeautifulSoup
from pypdf import PdfReader

from config import REQUEST_TIMEOUT
from matcher import JobListing, tr_lower
from scrapers import fetch_text, make_session, stable_id

RG_HOME = "https://www.resmigazete.gov.tr/"


def _extract_pdf_text(session, pdf_url: str, max_pages: int = 6) -> str:
    try:
        resp = session.get(pdf_url, timeout=REQUEST_TIMEOUT, verify=False)
        resp.raise_for_status()
        reader = PdfReader(io.BytesIO(resp.content))
        chunks = []
        for page in reader.pages[:max_pages]:
            txt = page.extract_text() or ""
            chunks.append(txt)
        return re.sub(r"\s+", " ", " ".join(chunks))[:12000]
    except Exception as exc:
        print(f"[resmigazete] PDF okunamadı ({pdf_url}): {exc}")
        return ""


def scrape_resmigazete(max_pdfs: int = 15) -> list[JobListing]:
    session = make_session()
    try:
        home_html = fetch_text(session, RG_HOME)
    except Exception as exc:
        print(f"[resmigazete] Ana sayfa alınamadı: {exc}")
        return []

    soup = BeautifulSoup(home_html, "html.parser")
    cesitli_url = None
    for a in soup.find_all("a", href=True):
        txt = tr_lower(a.get_text(" ", strip=True))
        if "çeşitli" in txt or "cesitli" in txt:
            cesitli_url = urljoin(RG_HOME, a["href"].strip())
            break

    if not cesitli_url:
        return []

    try:
        ilan_html = fetch_text(session, cesitli_url, default_encoding="windows-1254")
    except Exception as exc:
        print(f"[resmigazete] Çeşitli ilanlar sayfası alınamadı: {exc}")
        return []

    isoup = BeautifulSoup(ilan_html, "html.parser")
    jobs: list[JobListing] = []
    pdf_count = 0

    for a in isoup.find_all("a", href=True):
        href = a["href"].strip()
        if not href.lower().endswith(".pdf"):
            continue
        title = re.sub(r"\s+", " ", a.get_text(" ", strip=True)).strip()
        if len(title) < 8:
            continue

        # İhale/satış/düzeltme gibi alakasız başlıkları atla
        t_low = tr_lower(title)
        if any(skip in t_low for skip in ["ihale", "satış", "satis", "tebligat", "mahkeme"]):
            continue

        if pdf_count >= max_pdfs:
            break
        pdf_count += 1

        pdf_url = urljoin(cesitli_url, href)
        body_text = _extract_pdf_text(session, pdf_url)
        body_low = tr_lower(body_text)

        # Sadece personel / işçi / memur / sözleşmeli alım PDF'lerini dahil et
        if not any(
            k in body_low
            for k in ["personel alım", "personel alim", "işçi alım", "isci alim", "sözleşmeli", "sozlesmeli", "kpss", "koruma ve güvenlik", "tekniker", "teknisyen"]
        ):
            continue

        # PDF içindeki ilk anlamlı başlığı yakala
        clean_title = title.rstrip(":")
        jobs.append(
            JobListing(
                job_id=stable_id("resmigazete", pdf_url),
                title=f"{clean_title} — Resmî Gazete Personel Alım İlanı",
                url=pdf_url,
                source="T.C. Resmî Gazete (Çeşitli İlanlar)",
                institution=clean_title,
                body_text=body_text,
            )
        )

    return jobs
