"""Ortak HTTP oturumu ve Türkçe karakter çözümleme yardımcıları."""

from __future__ import annotations

import hashlib
import urllib3
import requests

from config import REQUEST_TIMEOUT, USER_AGENT

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


def make_session() -> requests.Session:
    session = requests.Session()
    session.headers.update(
        {
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
        }
    )
    return session


def fetch_text(session: requests.Session, url: str, default_encoding: str | None = None) -> str:
    resp = session.get(url, timeout=REQUEST_TIMEOUT, verify=False)
    resp.raise_for_status()
    if default_encoding:
        resp.encoding = default_encoding
    elif resp.encoding and resp.encoding.lower() in ("iso-8859-1", "latin-1"):
        # Bazı Türk kamu siteleri charset belirtmeden windows-1254 gönderir
        raw = resp.content
        try:
            return raw.decode("utf-8")
        except UnicodeDecodeError:
            return raw.decode("windows-1254", errors="replace")
    return resp.text


def stable_id(prefix: str, key: str) -> str:
    digest = hashlib.sha1(key.encode("utf-8")).hexdigest()[:12]
    return f"{prefix}:{digest}"
