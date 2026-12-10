"""Telegram Bot API ile mesaj gönderme ve kullanıcı komutlarını ('özel', 'kamu', '/profil') okuma."""

from __future__ import annotations

import html
import os
import requests

from config import REQUEST_TIMEOUT, USER_PROFILE
from matcher import JobListing, tr_lower


def _get_credentials() -> tuple[str, str]:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    return token, chat_id


def _resolve_chat_id_from_updates(token: str) -> str | None:
    """Eğer kayıtlı CHAT_ID bulunamazsa, bota /start yazan yetkili sohbetin ID'sini otomatik bulur."""
    allowed_username = USER_PROFILE["telegram_username"].lstrip("@").lower()
    try:
        me = requests.get(f"https://api.telegram.org/bot{token}/getMe", timeout=REQUEST_TIMEOUT).json()
        bot_user = me.get("result", {}).get("username", "bilinmiyor")
        print(f"[BİLGİ] Aktif bot kullanıcı adı: @{bot_user}")

        upd = requests.get(f"https://api.telegram.org/bot{token}/getUpdates", timeout=REQUEST_TIMEOUT).json()
        results = upd.get("result", [])
        if not results:
            print(f"[UYARI] @{bot_user} botuna henüz hiç mesaj/start gelmemiş.")
            return None

        fallback_id = None
        for item in reversed(results):
            msg = item.get("message") or item.get("edited_message") or {}
            chat = msg.get("chat") or {}
            cid = str(chat.get("id", "")).strip()
            uname = (msg.get("from", {}).get("username") or "").lower()
            if cid and uname == allowed_username:
                return cid
            if cid and not fallback_id:
                fallback_id = cid
        return fallback_id
    except Exception as exc:
        print(f"[HATA] Chat ID otomatik tespit hatası: {exc}")
        return None


def send_telegram_message(text: str, chat_id: str | None = None, disable_preview: bool = True) -> bool:
    """Telegram'a HTML formatında mesaj gönderir (4096 karakterden uzunsa otomatik böler)."""
    token, default_chat_id = _get_credentials()
    target_chat = (chat_id or default_chat_id).strip()
    if not token:
        print("[UYARI] TELEGRAM_BOT_TOKEN tanımlı değil. Mesaj gönderilmedi.")
        return False

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    chunks = _split_message(text, max_len=3900)
    ok = True
    for chunk in chunks:
        try:
            resp = requests.post(
                url,
                json={
                    "chat_id": target_chat,
                    "text": chunk,
                    "parse_mode": "HTML",
                    "disable_web_page_preview": disable_preview,
                },
                timeout=REQUEST_TIMEOUT,
            )
            if not resp.ok and "chat not found" in resp.text.lower():
                discovered = _resolve_chat_id_from_updates(token)
                if discovered and discovered != target_chat:
                    print(f"[BİLGİ] Doğru chat_id otomatik bulundu ({discovered}), tekrar gönderiliyor...")
                    target_chat = discovered
                    resp = requests.post(
                        url,
                        json={
                            "chat_id": target_chat,
                            "text": chunk,
                            "parse_mode": "HTML",
                            "disable_web_page_preview": disable_preview,
                        },
                        timeout=REQUEST_TIMEOUT,
                    )
            if not resp.ok:
                print(f"[HATA] Telegram API ({resp.status_code}): {resp.text[:250]}")
                ok = False
        except Exception as exc:
            print(f"[HATA] Telegram gönderim hatası: {exc}")
            ok = False
    return ok


def _split_message(text: str, max_len: int = 3900) -> list[str]:
    if len(text) <= max_len:
        return [text]
    parts: list[str] = []
    current = ""
    for block in text.split("\n\n"):
        candidate = f"{current}\n\n{block}" if current else block
        if len(candidate) > max_len:
            if current:
                parts.append(current)
                current = block
            else:
                parts.append(block[:max_len])
                current = block[max_len:]
        else:
            current = candidate
    if current:
        parts.append(current)
    return parts


def fetch_new_commands(last_update_id: int) -> tuple[list[tuple[str, str]], int]:
    """
    Telegram'dan gelen yeni mesajları okur.
    Sadece yetkili TELEGRAM_CHAT_ID (veya @hamza07a) tarafından gelen komutları kabul eder.
    Dönüş: ([(chat_id, normalized_command), ...], new_last_update_id)
    """
    token, allowed_chat_id = _get_credentials()
    if not token:
        return [], last_update_id

    url = f"https://api.telegram.org/bot{token}/getUpdates"
    params = {"timeout": 1}
    if last_update_id > 0:
        params["offset"] = last_update_id + 1

    try:
        resp = requests.get(url, params=params, timeout=REQUEST_TIMEOUT)
        resp.raise_for_status()
        data = resp.json()
    except Exception as exc:
        print(f"[HATA] Telegram getUpdates hatası: {exc}")
        return [], last_update_id

    commands: list[tuple[str, str]] = []
    max_id = last_update_id
    allowed_username = USER_PROFILE["telegram_username"].lstrip("@").lower()

    for upd in data.get("result", []):
        upd_id = int(upd.get("update_id", 0))
        if upd_id > max_id:
            max_id = upd_id

        msg = upd.get("message") or upd.get("edited_message")
        if not msg:
            continue

        text = (msg.get("text") or "").strip()
        if not text:
            continue

        chat_id = str(msg.get("chat", {}).get("id", ""))
        sender_username = (msg.get("from", {}).get("username") or "").lower()

        # Güvenlik: Sadece yetkili chat_id veya kullanıcı adına yanıt ver
        if allowed_chat_id and chat_id != allowed_chat_id and sender_username != allowed_username:
            continue

        norm = tr_lower(text).strip()
        commands.append((chat_id, norm))

    return commands, max_id


def format_jobs_message(jobs: list[JobListing], header: str) -> str:
    """Bulunan ilanları Telegram HTML formatında okunaklı hale getirir."""
    lines = [f"<b>{html.escape(header)}</b>", ""]
    for idx, job in enumerate(jobs, start=1):
        cats = " • ".join(job.matched_categories) if job.matched_categories else "Genel"
        title = html.escape(job.title)
        source = html.escape(job.source)
        url = html.escape(job.url, quote=True)

        block = [
            f"<b>{idx}. {title}</b>",
            f"🏷️ {html.escape(cats)}",
            f"📌 Kaynak: {source}",
        ]
        if job.positions:
            pos_str = ", ".join(job.positions)
            block.append(f"💼 Kadro / Alım: {html.escape(pos_str)}")
        if job.institution:
            block.append(f"🏢 Kurum: {html.escape(job.institution)}")
        if job.kpss_note:
            block.append(html.escape(job.kpss_note))
        if job.date_text:
            block.append(f"📅 {html.escape(job.date_text)}")
        block.append(f'🔗 <a href="{url}">İlan Detayı</a>')
        if job.apply_url and job.apply_url != job.url:
            apply_u = html.escape(job.apply_url, quote=True)
            apply_lbl = html.escape(job.apply_label or "Başvuru Ekranı")
            block.append(f'📝 <a href="{apply_u}">{apply_lbl}</a>')
        lines.append("\n".join(block))
        lines.append("")

    return "\n".join(lines).strip()


def format_profile_message() -> str:
    edu = "\n".join(f"• {e}" for e in USER_PROFILE["education"])
    certs = "\n".join(f"• {c}" for c in USER_PROFILE["certificates"])
    return (
        "<b>👤 Kayıtlı İlan Takip Profilin</b>\n\n"
        f"<b>Eğitim:</b>\n{edu}\n\n"
        f"<b>Belgeler:</b>\n{certs}\n\n"
        f"<b>KPSS:</b> {USER_PROFILE['kpss_type']} — {USER_PROFILE['kpss_score']}\n"
        f"<b>Yaş / Boy / Kilo:</b> {USER_PROFILE['age']} yaş, {USER_PROFILE['height_cm']} cm, {USER_PROFILE['weight_kg']} kg\n"
        f"<b>Şehir:</b> {USER_PROFILE['city']}\n\n"
        "<b>Komutlar:</b>\n"
        "• <code>özel</code> — Sana uygun özel sektör ilanlarını listeler\n"
        "• <code>kamu</code> — Güncel uygun kamu ilanlarını hemen tarar\n"
        "• <code>/profil</code> — Kayıtlı kriterlerini gösterir"
    )
