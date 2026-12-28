#!/usr/bin/env python3
"""
Extrae canales, grupos, calidades y hashes de AceStream desde
https://gabriel-acestream.pages.dev/ (o un JSON/JS/HTML embebido)
y genera una lista M3U para servicio 4001 en listas/vigentes/4001.m3u.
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
                canal=clean_channel_name(self._canal) if self._canal else "",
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


def _extract_from_json_obj(obj: object, current_group: str = "") -> list[LinkEntry]:
    entries: list[LinkEntry] = []
    group_keys = ("group", "grupo", "category", "categoria", "section")
    name_keys = ("name", "nombre", "title", "canal", "channel", "label")
    hash_keys = ("hash", "infohash", "acestream_id", "id", "url", "stream")

    def walk(node: object, grp: str) -> None:
        if isinstance(node, list):
            for item in node:
                walk(item, grp)
            return
        if not isinstance(node, dict):
            return

        next_grp = grp
        for k in group_keys:
            if isinstance(node.get(k), str) and node[k].strip():
                next_grp = node[k].strip()
                break

        name = ""
        for k in name_keys:
            if isinstance(node.get(k), str) and node[k].strip():
                name = node[k].strip()
                break

        # Streams anidados (ej. links/streams/chips)
        for sub_key in ("streams", "links", "chips", "sources", "items", "channels"):
            sub = node.get(sub_key)
            if isinstance(sub, list) and sub:
                for idx, sub_item in enumerate(sub, 1):
                    if isinstance(sub_item, dict):
                        sub_name = name
                        for k in name_keys:
                            if isinstance(sub_item.get(k), str) and sub_item[k].strip():
                                sub_name = sub_item[k].strip() if not name else name
                                break
                        qual = str(sub_item.get("quality") or sub_item.get("calidad") or "").strip()
                        lbl = str(sub_item.get("label") or sub_item.get("etiqueta") or f"Enlace {idx}").strip()
                        for hk in hash_keys:
                            val = sub_item.get(hk)
                            if isinstance(val, str):
                                m = HEX40_ANYWHERE_RE.search(val)
                                if m:
                                    entries.append(
                                        LinkEntry(
                                            grupo=next_grp or "General",
                                            canal=sub_name or f"Canal {m.group(0)[:8]}",
                                            id_canal=str(node.get("id") or ""),
                                            etiqueta=lbl,
                                            calidad=qual,
                                            hash_id=m.group(0).lower(),
                                            titulo=str(sub_item.get("title") or ""),
                                        )
                                    )
                                    break
                    elif isinstance(sub_item, str):
                        m = HEX40_ANYWHERE_RE.search(sub_item)
                        if m:
                            entries.append(
                                LinkEntry(
                                    grupo=next_grp or "General",
                                    canal=name or f"Canal {m.group(0)[:8]}",
                                    id_canal=str(node.get("id") or ""),
                                    etiqueta=f"Enlace {idx}",
                                    calidad="",
                                    hash_id=m.group(0).lower(),
                                    titulo="",
                                )
                            )

        for hk in hash_keys:
            val = node.get(hk)
            if isinstance(val, str):
                m = HEX40_ANYWHERE_RE.search(val)
                if m and name:
                    entries.append(
                        LinkEntry(
                            grupo=next_grp or "General",
                            canal=name,
                            id_canal=str(node.get("id") or ""),
                            etiqueta="Enlace 1",
                            calidad=str(node.get("quality") or node.get("calidad") or "").strip(),
                            hash_id=m.group(0).lower(),
                            titulo=str(node.get("title") or ""),
                        )
                    )
                    break

        for k, v in node.items():
            if k not in {"streams", "links", "chips", "sources", "items", "channels"}:
                walk(v, next_grp)

    walk(obj, current_group)
    return entries


def extract_entries(raw_content: str, base_url: str = DEFAULT_URL) -> list[LinkEntry]:
    parser = AceHtmlParser()
    parser.feed(raw_content)
    named_entries = [e for e in parser.entries if e.canal]
    if named_entries:
        return named_entries

    # Si el HTML es una SPA (ej. Vite/React en Cloudflare Pages), buscar scripts/JSON con nombres y hashes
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

    json_entries: list[LinkEntry] = []
    for blob in candidates:
        # Intento 1: JSON directo
        stripped = blob.strip()
        if stripped.startswith(("{", "[")):
            try:
                parsed = json.loads(stripped)
                enlaces_entries = extract_enlaces_json(parsed)
                if enlaces_entries:
                    return enlaces_entries
                json_entries.extend(_extract_from_json_obj(parsed))
            except Exception:
                pass
        # Intento 2: pares cercanos "name"/"title" + hash de 40 hex en JS/JSON
        for m in re.finditer(
            r"""["\']?(?:name|title|canal|channel|label)["\']?\s*[:=]\s*["\']([^"\']{2,120})["\'].{0,400}?([a-f0-9]{40})""",
            blob,
            re.I | re.S,
        ):
            nombre = html.unescape(m.group(1)).strip()
            h = m.group(2).lower()
            if nombre.lower() in {"acestream", "hash", "id", "stream", "link"}:
                continue
            json_entries.append(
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

    if json_entries:
        return json_entries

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



BALL_EMOJIS_RE = re.compile(r"[⚽🏀🏈⚾🎾🏐🏉🎱🏓🏸🥊⛳🏏🏒🏑🥍🥌]+")
TRAILING_META_RE = re.compile(
    r"\s*(?:[-–—|]+\s*)?(?:enl(?:ace)?\.?\s*\d+|ch\.?\s*\d+|link\s*\d+)\b.*$",
    re.I,
)
QUALITY_SUFFIX_RE = re.compile(
    r"\s*(?:\(?\s*(?:4k|uhd|fhd|hd|sd|1080p?|720p?|540p?|480p?)\s*\)?\s*)+$",
    re.I,
)

def clean_channel_name(raw_name: str, etiqueta: str = "", calidad: str = "") -> str:
    name = html.unescape(raw_name or "").strip()
    name = BALL_EMOJIS_RE.sub(" ", name)
    name = re.sub(r"\s+", " ", name).strip(" -–—|")
    return name or "Canal AceStream"

def extract_enlaces_json(obj: object) -> list[LinkEntry]:
    if not isinstance(obj, dict):
        return []
    enlaces = obj.get("enlaces")
    if not isinstance(enlaces, list):
        return []
    entries: list[LinkEntry] = []
    for idx, item in enumerate(enlaces, 1):
        if not isinstance(item, dict):
            continue
        grupo = str(item.get("grupo") or item.get("group") or item.get("categoria") or "General").strip() or "General"
        canal_raw = str(item.get("canal") or item.get("nombre") or item.get("name") or item.get("title") or "").strip()
        etiqueta = str(item.get("etiqueta") or item.get("label") or "").strip()
        calidad = str(item.get("calidad") or item.get("quality") or "").strip()
        titulo = str(item.get("titulo") or item.get("title") or "").strip()
        id_canal = str(item.get("id") or item.get("id_canal") or "").strip()
        hash_raw = str(item.get("hash") or item.get("infohash") or item.get("acestream_id") or item.get("url") or "").strip()
        m = HEX40_ANYWHERE_RE.search(hash_raw)
        if not m:
            continue
        h = m.group(0).lower()
        canal = clean_channel_name(canal_raw or titulo or f"AceStream {h[:8]}", etiqueta, calidad)
        entries.append(
            LinkEntry(
                grupo=grupo,
                canal=canal,
                id_canal=id_canal,
                etiqueta=etiqueta,
                calidad=calidad,
                hash_id=h,
                titulo=titulo,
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

        canal = clean_channel_name(entry.canal or f"AceStream {entry.hash_id[:8]}")
        partes_nombre = [canal]
        if entry.etiqueta and entry.etiqueta != "Enlace 1":
            partes_nombre.append(f"[{entry.etiqueta}]")
        if entry.calidad:
            partes_nombre.append(f"({entry.calidad})")
        display_name = " ".join(p for p in partes_nombre if p).strip()

        tvg_id = sanitize_m3u_attr(entry.id_canal or entry.hash_id[:12])
        tvg_name = sanitize_m3u_attr(canal)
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
    parser.add_argument("--json-file", default=os.getenv("ACE_JSON_FILE", ""))
    parser.add_argument("--out", default=os.getenv("ACE_OUTPUT_M3U", DEFAULT_OUT))
    parser.add_argument("--json-out", default=os.getenv("ACE_OUTPUT_JSON", ""))
    parser.add_argument(
        "--stream-template",
        default=os.getenv(
            "ACE_STREAM_TEMPLATE",
            "http://127.0.0.1:4001/ace/getstream?id={id}",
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
        if args.json_file:
            raw_content = Path(args.json_file).read_text(encoding="utf-8", errors="replace")
        elif args.html_file:
            raw_content = Path(args.html_file).read_text(encoding="utf-8", errors="replace")
        else:
            raw_content = fetch_text(args.url)
            # Si la web devuelve HTML sin JSON embebido, intentar descargar acestream_ids.json
            if '"enlaces"' not in raw_content and "acestream_ids.json" not in args.url:
                json_url = args.url.rstrip("/") + "/acestream_ids.json"
                try:
                    json_raw = fetch_text(json_url, timeout=15)
                    if '"enlaces"' in json_raw:
                        raw_content = json_raw
                except Exception:
                    pass
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        print(f"ERROR al obtener el contenido: {exc}", file=sys.stderr)
        return 1

    entries = extract_entries(raw_content, base_url=args.url)
    if not entries:
        print("AVISO: No se encontraron hashes de AceStream.", file=sys.stderr)
        return 2

    m3u_content = build_m3u(entries, args.stream_template, dedupe_global=False)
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
