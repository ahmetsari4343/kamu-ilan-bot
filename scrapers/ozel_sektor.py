"""Özel sektör ilan tarayıcısı (Telegram'da sadece 'özel' komutu yazıldığında çalışır)."""

from __future__ import annotations

import re
from bs4 import BeautifulSoup

from config import PRIVATE_SECTOR_SEARCHES
from matcher import JobListing, extract_positions, tr_lower
from scrapers import fetch_text, make_session, stable_id


def scrape_private_sector(max_per_category: int = 8) -> list[JobListing]:
    session = make_session()
    jobs: list[JobListing] = []
    seen_urls: set[str] = set()

    for cat_label, url in PRIVATE_SECTOR_SEARCHES:
        try:
            html_text = fetch_text(session, url)
        except Exception as exc:
            print(f"[ozel_sektor] Sayfa alınamadı ({url}): {exc}")
            continue

        soup = BeautifulSoup(html_text, "html.parser")
        count = 0

        for a in soup.find_all("a", href=True):
            href = a["href"].strip()
            if "/is-ilani/" not in href or not re.search(r"-i\d+$", href):
                continue
            if href.startswith("/"):
                href = f"https://www.eleman.net{href}"
            if href in seen_urls:
                continue

            title = re.sub(r"\s+", " ", a.get_text(" ", strip=True)).strip()
            if len(title) < 5:
                continue

            # Engelli / mühendis / sadece kadın ilanlarını ele
            t_low = tr_lower(title)
            if any(ex in t_low for ex in ["engelli", "mühendis", "muhendis"]):
                continue
            if ("bayan" in t_low or "kadın" in t_low) and "bay/bayan" not in t_low and "bay - bayan" not in t_low:
                continue

            # Kategoriye uygun başlık filtresi
            if "Biyomedikal" in cat_label and not any(k in t_low for k in ["biyomedikal", "tıbbi", "tibbi", "medikal"]):
                continue
            if "Elektrik" in cat_label and not any(k in t_low for k in ["elektrik", "elektronik", "otomasyon", "tekniker", "teknisyen"]):
                continue
            if "Güvenlik" in cat_label and not any(k in t_low for k in ["güvenlik", "guvenlik", "koruma", "silahlı", "silahli"]):
                continue
            if "Bakım" in cat_label and not any(k in t_low for k in ["bakım", "bakim", "onarım", "onarim", "teknisyen", "tekniker", "elektrik"]):
                continue

            clean_title = title if len(title) <= 110 else title[:107].rsplit(" ", 1)[0] + "..."
            seen_urls.add(href)
            jobs.append(
                JobListing(
                    job_id=stable_id("eleman", href),
                    title=clean_title,
                    url=href,
                    source="Eleman.net (Özel Sektör)",
                    is_private=True,
                    matched_categories=[cat_label],
                    positions=extract_positions(title),
                    body_text=title,
                )
            )
            count += 1
            if count >= max_per_category:
                break

    return jobs
