#!/usr/bin/env python3
"""
Extrae canales, grupos, calidades y hashes de AceStream desde un JSON
(p. ej. acestream_ids.json exportado desde el navegador) o HTML con tarjetas
y genera una lista M3U en listas/vigentes/4001 con enlaces acestream://.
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

DEFAULT_URL = "https://gabriel-acestream.pages.dev/acestream_ids.json"
DEFAULT_OUT = "listas/vigentes/4001"
HASH_RE = re.compile(r"^[a-f0-9]{40}$", re.I)
HEX40_ANYWHERE_RE = re.compile(r"(?<![a-f0-9])[a-f0-9]{40}(?![a-f0-9])", re.I)
LOGO_EMOJIS_RE = re.compile(r"[\U0001F1E6-\U0001FAFF\u2600-\u27BF\uFE0F\u200D]+")


@dataclass
class LinkEntry:
    grupo: str
    canal: str
    id_canal: str
    etiqueta: str
    calidad: str
    hash_id: str
    titulo: str


def strip_logos(text: str) -> str:
    s = html.unescape(text or "").strip()
    s = LOGO_EMOJIS_RE.sub(" ", s)
    s = re.sub(r"\s+", " ", s).strip(" -–—|·")
    return s


def clean_channel_name(raw_name: str) -> str:
    return strip_logos(raw_name) or "Canal AceStream"


def clean_group_name(raw_group: str) -> str:
    return strip_logos(raw_group) or "General"


def format_etiqueta_short(etiqueta: str) -> str:
    lbl = (etiqueta or "").strip()
    if not lbl:
        return ""
    m = re.match(r"^enlace\s*(\d+)$", lbl, re.I)
    if m:
        return f"Enl{m.group(1)}"
    return lbl


def build_display_name(entry: LinkEntry) -> str:
    canal = clean_channel_name(entry.canal or f"AceStream {entry.hash_id[:8]}")
    partes = [canal]
    enl = format_etiqueta_short(entry.etiqueta)
    if enl:
        partes.append(enl)
    cal = (entry.calidad or "").strip()
    if cal:
        partes.append(cal)
    last4 = (entry.hash_id or "").strip()[-4:].lower()
    if last4:
        partes.append(last4)
    return " ".join(partes).strip()


def _extract_hash_from_dict(d: dict) -> str:
    for hk in ("id", "hash", "infohash", "acestream_id", "acestream", "url", "stream"):
        val = d.get(hk)
        if isinstance(val, str):
            m = HEX40_ANYWHERE_RE.search(val)
            if m:
                return m.group(0).lower()
    return ""


def extract_from_json_channels(obj: object, current_group: str = "") -> list[LinkEntry]:
    entries: list[LinkEntry] = []

    def walk(node: object, grp: str) -> None:
        if isinstance(node, list):
            for item in node:
                walk(item, grp)
            return
        if not isinstance(node, dict):
            return

        raw_grp = (
            node.get("grupo")
            or node.get("group")
            or node.get("categoria")
            or node.get("section")
            or grp
            or "General"
        )
        next_grp = clean_group_name(str(raw_grp))
        canal_raw = str(
            node.get("canal")
            or node.get("nombre")
            or node.get("name")
            or node.get("title")
            or ""
        ).strip()
        id_canal = str(
            node.get("idCanal")
            or node.get("id_canal")
            or node.get("id")
            or ""
        ).strip()

        sub_lists_found = False
        for sk in ("enlaces", "streams", "links", "chips", "sources", "items", "channels", "canales"):
            sub = node.get(sk)
            if isinstance(sub, list) and sub:
                sub_lists_found = True
                for idx, en in enumerate(sub, 1):
                    if isinstance(en, dict):
                        if any(k in en for k in ("enlaces", "streams", "links", "channels", "canales")):
                            walk(en, next_grp)
                            continue
                        h = _extract_hash_from_dict(en)
                        if not h:
                            continue
                        en_canal = str(
                            en.get("canal")
                            or en.get("nombre")
                            or en.get("name")
                            or canal_raw
                            or ""
                        ).strip()
                        etiqueta = str(
                            en.get("etiqueta")
                            or en.get("enlace")
                            or en.get("label")
                            or f"Enlace {idx}"
                        ).strip()
                        calidad = str(en.get("calidad") or en.get("quality") or "").strip()
                        titulo = str(en.get("titulo") or en.get("title") or "").strip()
                        entries.append(
                            LinkEntry(
                                grupo=next_grp,
                                canal=clean_channel_name(en_canal or titulo or f"AceStream {h[:8]}"),
                                id_canal=id_canal,
                                etiqueta=etiqueta,
                                calidad=calidad,
                                hash_id=h,
                                titulo=titulo,
                            )
                        )
                    elif isinstance(en, str):
                        m = HEX40_ANYWHERE_RE.search(en)
                        if m:
                            h = m.group(0).lower()
                            entries.append(
                                LinkEntry(
                                    grupo=next_grp,
                                    canal=clean_channel_name(canal_raw or f"AceStream {h[:8]}"),
                                    id_canal=id_canal,
                                    etiqueta=f"Enlace {idx}",
                                    calidad="",
                                    hash_id=h,
                                    titulo="",
                                )
                            )

        if not sub_lists_found:
            h = _extract_hash_from_dict(node)
            if h and (canal_raw or "etiqueta" in node or "enlace" in node or "calidad" in node or "acestream" in node):
                entries.append(
                    LinkEntry(
                        grupo=next_grp,
                        canal=clean_channel_name(canal_raw or str(node.get("titulo") or "") or f"AceStream {h[:8]}"),
                        id_canal=id_canal,
                        etiqueta=str(node.get("etiqueta") or node.get("enlace") or node.get("label") or "Enlace 1").strip(),
                        calidad=str(node.get("calidad") or node.get("quality") or "").strip(),
                        hash_id=h,
                        titulo=str(node.get("titulo") or node.get("title") or "").strip(),
                    )
                )

    walk(obj, current_group)
    return entries


class AceHtmlParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.entries: list[LinkEntry] = []
        self._grupo = ""
        self._in_section = False
        self._in_group_title = False
        self._group_title_depth = 0
        self._card_id = ""
        self._in_card = False
        self._card_depth = 0
        self._canal = ""
        self._in_canal = False
        self._canal_depth = 0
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
        tag_l = tag.lower()

        if tag_l == "section" and "group-section" in classes:
            self._in_section = True
            self._grupo = ""
        elif self._in_section and not self._in_card and "group-title" in classes:
            self._in_group_title = True
            self._group_title_depth = 1
            self._buf = []
        elif self._in_group_title:
            self._group_title_depth += 1
        elif tag_l == "article" and "card" in classes:
            self._in_card = True
            self._card_depth = 1
            self._card_id = (a.get("data-id") or "").strip()
            self._canal = ""
            self._seen_in_card = set()
            self._fallback_hashes = []
        elif self._in_card:
            self._card_depth += 1
            if "channel-name" in classes:
                self._in_canal = True
                self._canal_depth = 1
                self._buf = []
            elif self._in_canal:
                self._canal_depth += 1
            elif tag_l == "button" and "chip" in classes:
                self._in_chip = True
                self._chip_hash = (a.get("data-rating-hash") or "").strip().lower()
                self._chip_title = html.unescape(a.get("title", "")).strip()
                self._chip_label = ""
                self._chip_quality = ""
            elif self._in_chip and "chip-label" in classes:
                self._in_chip_label = True
                self._buf = []
            elif self._in_chip and "badge" in classes and "badge-new" not in classes:
                self._in_badge = True
                self._buf = []

            href = a.get("href", "")
            if "btn-play" in classes and href.lower().startswith("acestream://"):
                self._fallback_hashes.append(href.split("://", 1)[1].strip().lower())
            if "btn-copy-id" in classes and a.get("data-hash"):
                self._fallback_hashes.append(a["data-hash"].strip().lower())
            if "badges" in classes and a.get("data-rating-hash"):
                self._fallback_hashes.append(a["data-rating-hash"].strip().lower())

    def handle_data(self, data: str) -> None:
        if self._in_group_title or self._in_canal or self._in_chip_label or self._in_badge:
            self._buf.append(data)

    def _emit(self, hash_id: str, etiqueta: str, calidad: str, titulo: str) -> None:
        h = (hash_id or "").strip().lower()
        if not HASH_RE.match(h) or h in self._seen_in_card:
            return
        self._seen_in_card.add(h)
        self.entries.append(
            LinkEntry(
                grupo=clean_group_name(self._grupo or "General"),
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
        tag_l = tag.lower()

        if self._in_group_title:
            self._group_title_depth -= 1
            if self._group_title_depth <= 0:
                if text and not self._grupo:
                    self._grupo = text
                self._in_group_title = False
        elif self._in_card:
            if self._in_badge and tag_l == "span":
                if not self._chip_quality:
                    self._chip_quality = text
                self._in_badge = False
            elif self._in_chip_label and tag_l == "span":
                self._chip_label = text
                self._in_chip_label = False
            elif self._in_chip and tag_l == "button":
                self._emit(self._chip_hash, self._chip_label, self._chip_quality, self._chip_title)
                self._in_chip = False
            elif self._in_canal:
                self._canal_depth -= 1
                if self._canal_depth <= 0:
                    self._canal = text
                    self._in_canal = False

            self._card_depth -= 1
            if self._card_depth <= 0:
                if not self._seen_in_card:
                    for idx, h in enumerate(self._fallback_hashes, 1):
                        self._emit(h, f"Enlace {idx}", "", "")
                self._in_card = False
        elif self._in_section and tag_l == "section":
            self._in_section = False


def fetch_text(url: str, timeout: int = 30) -> str:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
            ),
            "Accept": "application/json,text/html,application/xhtml+xml,*/*;q=0.8",
            "Cache-Control": "no-cache",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read()
        charset = resp.headers.get_content_charset() or "utf-8"
        return raw.decode(charset, errors="replace")


def _parse_json_lenient(raw_content: str) -> object | None:
    stripped = raw_content.strip()
    if not stripped:
        return None
    if stripped.startswith(("{", "[")):
        try:
            return json.loads(stripped)
        except Exception:
            pass
    for m in re.finditer(
        r"(?:const|let|var|window\.[A-Za-z0-9_]+)\s+[A-Za-z0-9_]*\s*=\s*(\[.*?\]|\{.*?\})\s*;",
        raw_content,
        re.S,
    ):
        try:
            return json.loads(m.group(1))
        except Exception:
            continue
    return None


def extract_entries(raw_content: str, base_url: str = DEFAULT_URL) -> list[LinkEntry]:
    parsed = _parse_json_lenient(raw_content)
    if parsed is not None:
        entries = extract_from_json_channels(parsed)
        if entries:
            return entries

    for m in re.finditer(
        r'<script[^>]+type=["\']application/(?:json|ld\+json)["\'][^>]*>(.*?)</script>',
        raw_content,
        re.S | re.I,
    ):
        p_inline = _parse_json_lenient(m.group(1))
        if p_inline is not None:
            entries = extract_from_json_channels(p_inline)
            if entries:
                return entries

    parser = AceHtmlParser()
    parser.feed(raw_content)
    named_entries = [e for e in parser.entries if e.canal]
    if named_entries:
        return named_entries

    return []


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
        display_name = build_display_name(entry)
        tvg_id = sanitize_m3u_attr(entry.id_canal or entry.hash_id[:12])
        tvg_name = sanitize_m3u_attr(canal)
        group_title = sanitize_m3u_attr(clean_group_name(entry.grupo))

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
        default=os.getenv("ACE_STREAM_TEMPLATE", "acestream://{id}"),
    )
    parser.add_argument(
        "--dedupe-global",
        action="store_true",
        default=os.getenv("ACE_DEDUPE_GLOBAL", "").lower() in {"1", "true", "yes"},
    )
    parser.add_argument(
        "--allow-empty",
        action="store_true",
        default=os.getenv("ACE_ALLOW_EMPTY", "").lower() in {"1", "true", "yes"},
    )
    return parser.parse_args()


def _candidate_urls(url: str) -> list[str]:
    urls = []
    for candidate in (
        url,
        "https://gabriel-acestream.pages.dev/acestream_ids.json",
        "https://gabriel-acestream.pages.dev/",
    ):
        if candidate and candidate not in urls:
            urls.append(candidate)
    return urls


def main() -> int:
    args = parse_args()

    raw_content = ""
    last_err: Exception | None = None
    entries: list[LinkEntry] = []

    try:
        if args.json_file:
            raw_content = Path(args.json_file).read_text(encoding="utf-8", errors="replace")
            entries = extract_entries(raw_content, base_url=args.url)
        elif args.html_file:
            raw_content = Path(args.html_file).read_text(encoding="utf-8", errors="replace")
            entries = extract_entries(raw_content, base_url=args.url)
        else:
            for candidate_url in _candidate_urls(args.url):
                try:
                    txt = fetch_text(candidate_url, timeout=25)
                    if txt.strip():
                        raw_content = txt
                        found = extract_entries(raw_content, base_url=candidate_url)
                        if found:
                            entries = found
                            break
                except Exception as exc:
                    last_err = exc
                    continue
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        print(f"ERROR al obtener el contenido: {exc}", file=sys.stderr)
        return 1

    if not raw_content:
        print(f"ERROR al obtener el contenido: {last_err}", file=sys.stderr)
        return 1

    if not entries:
        msg = (
            f"AVISO: No se encontraron entradas estructuradas de AceStream "
            f"(longitud={len(raw_content)}, inicio={raw_content[:120]!r})."
        )
        if not args.allow_empty:
            print(msg, file=sys.stderr)
            return 2
        print(msg, file=sys.stderr)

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
                "nombre_m3u": build_display_name(e),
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
