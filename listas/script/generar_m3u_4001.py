#!/usr/bin/env python3
"""
Extrae hashes/IDs de AceStream desde https://gabriel-acestream.pages.dev/
y genera una lista M3U para servicio 4001 (ace stream proxy / Enigma2).
Salida por defecto pensada para publicarse en listas/vigentes/acestream_4001.m3u.
"""

from __future__ import annotations

import argparse
import html
import json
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
DEFAULT_OUT = "listas/vigentes/acestream_4001.m3u"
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
                canal=self._canal or f"Canal {self._card_id or h[:8]}",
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


def fetch_html(url: str, timeout: int = 30) -> str:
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


def extract_entries(raw_html: str) -> list[LinkEntry]:
    parser = AceHtmlParser()
    parser.feed(raw_html)
    if parser.entries:
        return parser.entries

    seen: set[str] = set()
    entries: list[LinkEntry] = []
    for match in HEX40_ANYWHERE_RE.finditer(raw_html):
        h = match.group(0).lower()
        if h in seen:
            continue
        seen.add(h)
        entries.append(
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
    return entries


def build_stream_url(template: str, hash_id: str) -> str:
    return template.replace("{id}", hash_id).replace("{hash}", hash_id)


def sanitize_m3u_attr(value: str) -> str:
    return value.replace('"', "").replace("\n", " ").replace("\r", " ").strip()


def build_m3u(
    entries: Iterable[LinkEntry],
    url_template: str,
    dedupe_global: bool = False,
) -> str:
    lines = ["#EXTM3U"]
    seen_global: set[str] = set()

    for entry in entries:
        if dedupe_global and entry.hash_id in seen_global:
            continue
        seen_global.add(entry.hash_id)

        partes_nombre = [entry.canal]
        if entry.etiqueta:
            partes_nombre.append(f"[{entry.etiqueta}]")
        if entry.calidad:
            partes_nombre.append(f"({entry.calidad})")
        display_name = " ".join(p for p in partes_nombre if p).strip()

        tvg_id = sanitize_m3u_attr(entry.id_canal or entry.hash_id[:12])
        tvg_name = sanitize_m3u_attr(entry.canal)
        group_title = sanitize_m3u_attr(entry.grupo)

        lines.append(
            f'#EXTINF:-1 tvg-id="{tvg_id}" tvg-name="{tvg_name}" group-title="{group_title}",{display_name}'
        )
        lines.append(build_stream_url(url_template, entry.hash_id))

    return "\n".join(lines) + "\n"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Genera lista M3U 4001 desde AceStream.")
    parser.add_argument("--url", default=os.getenv("ACE_SOURCE_URL", DEFAULT_URL))
    parser.add_argument("--html-file", default=os.getenv("ACE_HTML_FILE", ""))
    parser.add_argument("--out", default=os.getenv("ACE_OUTPUT_M3U", DEFAULT_OUT))
    parser.add_argument("--json-out", default=os.getenv("ACE_OUTPUT_JSON", ""))
    parser.add_argument(
        "--stream-template",
        default=os.getenv(
            "ACE_STREAM_TEMPLATE",
            "http://127.0.0.1:4001/ace/getstream?id={id}",
        ),
        help=(
            "Plantilla de URL para el servicio 4001. "
            "Ej: http://127.0.0.1:4001/ace/getstream?id={id} o "
            "http://127.0.0.1:4001/play/{id}"
        ),
    )
    parser.add_argument(
        "--dedupe-global",
        action="store_true",
        default=os.getenv("ACE_DEDUPE_GLOBAL", "").lower() in {"1", "true", "yes"},
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    try:
        if args.html_file:
            raw_html = Path(args.html_file).read_text(encoding="utf-8", errors="replace")
        else:
            raw_html = fetch_html(args.url)
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        print(f"ERROR al obtener el HTML: {exc}", file=sys.stderr)
        return 1

    entries = extract_entries(raw_html)
    if not entries:
        print("AVISO: No se encontraron hashes de AceStream en el HTML.", file=sys.stderr)
        return 2

    m3u_content = build_m3u(entries, args.stream_template, dedupe_global=args.dedupe_global)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(m3u_content, encoding="utf-8")

    if args.json_out:
        json_path = Path(args.json_out)
        json_path.parent.mkdir(parents=True, exist_ok=True)
        payload = [
            {
                "grupo": e.grupo,
                "canal": e.canal,
                "id_canal": e.id_canal,
                "etiqueta": e.etiqueta,
                "calidad": e.calidad,
                "hash": e.hash_id,
                "url": build_stream_url(args.stream_template, e.hash_id),
                "titulo": e.titulo,
            }
            for e in entries
        ]
        json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"OK: {len(entries)} entradas guardadas en {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
