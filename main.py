"""Kamu & Özel Sektör İlan Takip Botu — Ana Çalıştırma Betiği."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone, timedelta

from matcher import JobListing, evaluate_job
from scrapers.icisleri import scrape_icisleri
from scrapers.memurlar_ilan import scrape_memurlar_ilan
from scrapers.ozel_sektor import scrape_private_sector
from scrapers.resmigazete import scrape_resmigazete
from scrapers.saglik_yhgm import scrape_saglik_yhgm
from state import (
    load_bot_state,
    load_seen_jobs,
    save_bot_state,
    save_seen_jobs,
)
from telegram_bot import (
    fetch_new_commands,
    format_jobs_message,
    format_profile_message,
    send_telegram_message,
)

TR_TZ = timezone(timedelta(hours=3))


def collect_matching_public_jobs() -> list[JobListing]:
    """Tüm kamu kaynaklarını tarar ve kullanıcı profiline uygun ilanları döndürür."""
    raw_jobs: list[JobListing] = []
    scrapers = [
        ("Memurlar.net (Kariyer Kapısı / İŞKUR / Kamu)", scrape_memurlar_ilan),
        ("İçişleri Bakanlığı", scrape_icisleri),
        ("Resmî Gazete", scrape_resmigazete),
        ("Sağlık Bakanlığı (YHGM)", scrape_saglik_yhgm),
    ]

    for name, fn in scrapers:
        try:
            found = fn()
            print(f"[TARAMA] {name}: {len(found)} aday ilan bulundu.")
            raw_jobs.extend(found)
        except Exception as exc:
            print(f"[HATA] {name} taranırken hata oluştu: {exc}")

    matched: list[JobListing] = []
    seen_urls: set[str] = set()
    for job in raw_jobs:
        if job.url in seen_urls:
            continue
        if evaluate_job(job):
            seen_urls.add(job.url)
            matched.append(job)

    matched.sort(key=lambda j: j.score, reverse=True)
    return matched


def run_kamu_mode(dry_run: bool = False, force: bool = False, chat_id: str | None = None) -> None:
    """Sadece yeni ve uygun kamu ilanlarını bulup Telegram'a gönderir."""
    seen = load_seen_jobs()
    seen_set = set(seen)

    matched = collect_matching_public_jobs()
    new_jobs = matched if force else [j for j in matched if j.job_id not in seen_set]

    now_str = datetime.now(TR_TZ).strftime("%d.%m.%Y %H:%M")
    print(f"[SONUÇ] Toplam uygun kamu ilanı: {len(matched)} | Yeni: {len(new_jobs)}")

    if not new_jobs:
        if force:
            msg = f"ℹ️ ({now_str}) Şu an kriterlerine uyan yeni bir kamu alımı bulunamadı."
            if dry_run:
                print(msg)
            else:
                send_telegram_message(msg, chat_id=chat_id)
        return

    header = f"📢 Sana Uygun {len(new_jobs)} Yeni Kamu İlanı ({now_str})"
    message = format_jobs_message(new_jobs[:20], header)

    if dry_run:
        print("\n" + "=" * 60)
        print(message)
        print("=" * 60)
        return

    if send_telegram_message(message, chat_id=chat_id):
        if not force:
            seen.extend(j.job_id for j in new_jobs)
            save_seen_jobs(seen)


def run_ozel_mode(dry_run: bool = False, chat_id: str | None = None) -> None:
    """Özel sektör ilanlarını tarar ve Telegram'dan gönderir."""
    jobs = scrape_private_sector(max_per_category=6)
    now_str = datetime.now(TR_TZ).strftime("%d.%m.%Y %H:%M")
    print(f"[SONUÇ] Özel sektör uygun ilan sayısı: {len(jobs)}")

    if not jobs:
        msg = f"ℹ️ ({now_str}) Şu an özel sektör kaynaklarında uygun ilan bulunamadı."
        if dry_run:
            print(msg)
        else:
            send_telegram_message(msg, chat_id=chat_id)
        return

    header = f"💼 Sana Uygun Özel Sektör İlanları ({now_str})"
    message = format_jobs_message(jobs[:20], header)

    if dry_run:
        print("\n" + "=" * 60)
        print(message)
        print("=" * 60)
        return

    send_telegram_message(message, chat_id=chat_id)


def run_komut_mode(dry_run: bool = False) -> None:
    """Telegram'a gelen 'özel', 'kamu', '/profil', '/start' mesajlarını işler."""
    state = load_bot_state()
    last_id = int(state.get("last_update_id", 0))

    commands, new_last_id = fetch_new_commands(last_id)
    if new_last_id > last_id:
        state["last_update_id"] = new_last_id
        if not dry_run:
            save_bot_state(state)

    if not commands:
        print("[KOMUT] Yeni Telegram komutu yok.")
        return

    # Aynı turda birden fazla kez aynı komut yazıldıysa tek sefer yanıtla
    handled: set[tuple[str, str]] = set()
    for chat_id, text in commands:
        if text in ("özel", "ozel", "/özel", "/ozel", "özel sektör", "ozel sektor"):
            key = (chat_id, "ozel")
            if key not in handled:
                handled.add(key)
                print(f"[KOMUT] 'özel' algılandı -> özel sektör taranıyor...")
                run_ozel_mode(dry_run=dry_run, chat_id=chat_id)
        elif text in ("kamu", "/kamu", "kamu ilan", "kamu ilanları"):
            key = (chat_id, "kamu")
            if key not in handled:
                handled.add(key)
                print(f"[KOMUT] 'kamu' algılandı -> kamu ilanları taranıyor...")
                run_kamu_mode(dry_run=dry_run, force=True, chat_id=chat_id)
        elif text in ("/profil", "profil", "/start", "/yardim", "/yardım", "yardım", "yardim"):
            key = (chat_id, "profil")
            if key not in handled:
                handled.add(key)
                msg = format_profile_message()
                if dry_run:
                    print(msg)
                else:
                    send_telegram_message(msg, chat_id=chat_id)


def main() -> None:
    parser = argparse.ArgumentParser(description="Kamu & Özel Sektör İlan Takip Botu")
    parser.add_argument(
        "--mode",
        choices=["kamu", "ozel", "komut"],
        default="kamu",
        help="Çalışma modu: kamu (zamanlı kamu taraması), ozel (özel sektör), komut (Telegram komut kontrolü)",
    )
    parser.add_argument("--dry-run", action="store_true", help="Telegram'a göndermeden konsola yazdır")
    parser.add_argument("--force", action="store_true", help="Daha önce görülen ilanları da tekrar listele")
    args = parser.parse_args()

    if args.mode == "kamu":
        run_kamu_mode(dry_run=args.dry_run, force=args.force)
    elif args.mode == "ozel":
        run_ozel_mode(dry_run=args.dry_run)
    elif args.mode == "komut":
        run_komut_mode(dry_run=args.dry_run)


if __name__ == "__main__":
    main()
