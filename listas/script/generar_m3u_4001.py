#!/usr/bin/env python3
"""
Extrae canales, grupos, calidades y hashes de AceStream desde
https://gabriel-acestream.pages.dev/ y genera listas/vigentes/4001.m3u.
"""

from __future__ import annotations

import argparse
import html
import os
import re
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path
from typing import Iterable

DEFAULT_URL = "https://gabriel-acestream.pages.dev/"
DEFAULT_OUT = "listas/vigentes/4001.m3u"
HASH_RE = re.compile(r"^[a-f0-9]{40}$", re.I)
HEX40_ANYWHERE_RE = re.compile(r"(?<![a-f0-9])[a-f0-9]{40}(?![a-f0-9])", re.I)


@dataclass
class LinkEntry:
    grupo: str
    canal: str
    id_canal: str
    etiqueta: str
    calidad: str
    hash_id: str
    titulo: str


class AceHtmlParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.entries: list[LinkEntry] = []
        self._grupo = ""
        self._in_group_span = False
        self._card_id = ""
        self._in_card = False
        self._canal = ""
        self._in_canal = False
        self._chip_hash = ""
        self._chip_title = ""
        self._chip_label = ""
        self._chip_quality = ""
        self._in_chip = False
        self._in_chip_label = False
        self._in_badge = False
        self._seen_in_card: set[str] = set()
        self._fallback_hashes: list[str] = []
        self._buf: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = {k.lower(): (v or "") for k, v in attrs}
        classes = set(a.get("class", "").split())

        if tag == "section" and "group-section" in classes:
            self._grupo = ""
            self._in_group_span = False
        elif tag == "span" and not self._grupo and not self._in_card:
            self._in_group_span = True
            self._buf = []
        elif tag == "article" and "card" in classes:
            self._in_card = True
            self._card_id = a.get("data-id", "").strip()
            self._canal = ""
            self._seen_in_card = set()
            self._fallback_hashes = []
        elif self._in_card and "channel-name" in classes:
            self._in_canal = True
            self._buf = []
        elif self._in_card and tag == "button" and "chip" in classes:
            self._in_chip = True
            self._chip_hash = a.get("data-rating-hash", "").strip().lower()
            self._chip_title = html.unescape(a.get("title", "")).strip()
            self._chip_label = ""
            self._chip_quality = ""
        elif self._in_chip and "chip-label" in classes:
            self._in_chip_label = True
            self._buf = []
        elif self._in_chip and "badge" in classes and "badge-new" not in classes:
            self._in_badge = True
            self._buf = []
        elif self._in_card:
            href = a.get("href", "")
            if "btn-play" in classes and href.lower().startswith("acestream://"):
                self._fallback_hashes.append(href.split("://", 1)[1].strip().lower())
            if "btn-copy-id" in classes and a.get("data-hash"):
                self._fallback_hashes.append(a["data-hash"].strip().lower())
            if "badges" in classes and a.get("data-rating-hash"):
                self._fallback_hashes.append(a["data-rating-hash"].strip().lower())

    def handle_data(self, data: str) -> None:
        if self._in_group_span or self._in_canal or self._in_chip_label or self._in_badge:
            self._buf.append(data)

    def _emit(self, hash_id: str, etiqueta: str, calidad: str, titulo: str) -> None:
        h = (hash_id or "").strip().lower()
        if not HASH_RE.match(h) or h in self._seen_in_card:
            return
        self._seen_in_card.add(h)
        self.entries.append(
            LinkEntry(
                grupo=self._grupo or "Sin grupo",
                canal=self._canal or "",
                id_canal=self._card_id,
                etiqueta=etiqueta.strip(),
                calidad=calidad.strip(),
                hash_id=h,
                titulo=titulo.strip(),
            )
        )

    def handle_endtag(self, tag: str) -> None:
        text = html.unescape("".join(self._buf)).strip()
        if self._in_group_span and tag == "span":
            if text:
                self._grupo = text
            self._in_group_span = False
        elif self._in_canal and tag == "div":
            self._canal = text
            self._in_canal = False
        elif self._in_chip_label and tag == "span":
            self._chip_label = text
            self._in_chip_label = False
        elif self._in_badge and tag == "span":
            if not self._chip_quality:
                self._chip_quality = text
            self._in_badge = False
        elif self._in_chip and tag == "button":
            self._emit(self._chip_hash, self._chip_label, self._chip_quality, self._chip_title)
            self._in_chip = False
        elif self._in_card and tag == "article":
            if not self._seen_in_card:
                for idx, h in enumerate(self._fallback_hashes, 1):
                    self._emit(h, f"Enlace {idx}", "", "")
            self._in_card = False


def fetch_text(url: str, timeout: int = 30) -> str:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read()
        charset = resp.headers.get_content_charset() or "utf-8"
        return raw.decode(charset, errors="replace")


def extract_entries(raw_content: str, base_url: str = DEFAULT_URL) -> list[LinkEntry]:
    parser = AceHtmlParser()
    parser.feed(raw_content)
    named_entries = [e for e in parser.entries if e.canal]
    if named_entries:
        return named_entries

    script_srcs = re.findall(r'<script[^>]+src=["\']([^"\']+)["\']', raw_content, re.I)
    candidates: list[str] = [raw_content]
    for src in script_srcs:
        if src.startswith(("http://", "https://")):
            full = src
        elif src.startswith("/"):
            full = base_url.rstrip("/") + src
        else:
            full = base_url.rstrip("/") + "/" + src.lstrip("./")
        try:
            candidates.append(fetch_text(full, timeout=20))
        except Exception:
            continue

    found: list[LinkEntry] = []
    seen: set[str] = set()
    for blob in candidates:
        for m in re.finditer(
            r'["\']?(?:name|title|canal|channel|label)["\']?\s*[:=]\s*["\']([^"\']{2,120})["\'].{0,400}?([a-f0-9]{40})',
            blob,
            re.I | re.S,
        ):
            nombre = html.unescape(m.group(1)).strip()
            h = m.group(2).lower()
            if nombre.lower() in {"acestream", "hash", "id", "stream", "link"}:
                continue
            key = f"{nombre}|{h}"
            if key in seen:
                continue
            seen.add(key)
            found.append(
                LinkEntry(
                    grupo="General",
                    canal=nombre,
                    id_canal="",
                    etiqueta="Enlace 1",
                    calidad="",
                    hash_id=h,
                    titulo="",
                )
            )

    if found:
        return found

    if parser.entries:
        return parser.entries

    seen_h: set[str] = set()
    fallback: list[LinkEntry] = []
    for match in HEX40_ANYWHERE_RE.finditer(raw_content):
        h = match.group(0).lower()
        if h in seen_h:
            continue
        seen_h.add(h)
        fallback.append(
            LinkEntry(
                grupo="General",
                canal=f"AceStream {h[:8]}",
                id_canal="",
                etiqueta="Enlace 1",
                calidad="",
                hash_id=h,
                titulo="",
            )
        )
    return fallback


def build_stream_url(template: str, hash_id: str) -> str:
    return template.replace("{id}", hash_id).replace("{hash}", hash_id)
