#!/usr/bin/env python3
"""
Renderiza https://gabriel-acestream.pages.dev/ con Playwright (misma lógica
que el snippet de consola) y genera listas/vigentes/4001.m3u.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

DEFAULT_URL = "https://gabriel-acestream.pages.dev/"
DEFAULT_OUT = "listas/vigentes/4001"
HASH_RE = re.compile(r"^[a-f0-9]{40}$", re.I)

EXTRACT_JS = """
() => {
  const hashRe = /^[a-f0-9]{40}$/i;
  const rows = [];

  for (const section of document.querySelectorAll('section.group-section')) {
    const grupo = section.querySelector('.group-title > span:first-child')?.textContent.trim() || 'General';

    for (const card of section.querySelectorAll('article.card')) {
      const canal = card.querySelector('.channel-name')?.textContent.trim() || '';
      const idCanal = card.dataset.id || '';
      const seen = new Set();
      const enlaces = [];

      const addLink = ({ hash, etiqueta = '', calidad = '', titulo = '' }) => {
        const clean = (hash || '').trim().toLowerCase();
        if (!hashRe.test(clean) || seen.has(clean)) return;
        seen.add(clean);
        enlaces.push({
          etiqueta: etiqueta.trim(),
          calidad: calidad.trim(),
          id: clean,
          titulo: titulo.trim()
        });
      };

      for (const chip of card.querySelectorAll('.chips .chip')) {
        addLink({
          hash: chip.dataset.ratingHash,
          etiqueta: chip.querySelector('.chip-label')?.textContent || '',
          calidad: chip.querySelector('.badge:not(.badge-new)')?.textContent || '',
          titulo: chip.title || ''
        });
      }

      if (enlaces.length === 0) {
        const playHref = card.querySelector('.btn-play')?.getAttribute('href') || '';
        const copyHash = card.querySelector('.btn-copy-id')?.dataset.hash || '';
        const badgeHash = card.querySelector('.badges[data-rating-hash]')?.dataset.ratingHash || '';
        const fromHref = playHref.replace(/^acestream:\/\//i, '');
        addLink({ hash: copyHash || badgeHash || fromHref, etiqueta: 'Enlace 1' });
      }

      for (const enlace of enlaces) {
        rows.push({
          grupo,
          canal,
          idCanal,
          etiqueta: enlace.etiqueta,
          calidad: enlace.calidad,
          hash: enlace.id,
          titulo: enlace.titulo
        });
      }
    }
  }

  return rows;
}
"""


def sanitize_attr(value: str) -> str:
    return value.replace('"', "").replace("\n", " ").replace("\r", " ").strip()


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Genera lista M3U 4001 desde AceStream.")
    p.add_argument("--url", default=os.getenv("ACE_SOURCE_URL", DEFAULT_URL))
    p.add_argument("--out", default=os.getenv("ACE_OUTPUT_M3U", DEFAULT_OUT))
    p.add_argument(
        "--stream-template",
        default=os.getenv(
            "ACE_STREAM_TEMPLATE",
            "http://127.0.0.1:4001/ace/getstream?id={id}",
        ),
    )
    p.add_argument("--wait-ms", type=int, default=int(os.getenv("ACE_WAIT_MS", "2500")))
    return p.parse_args()


def main() -> int:
    args = parse_args()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(args.url, wait_until="networkidle", timeout=60000)
        try:
            page.wait_for_selector("article.card", timeout=20000)
        except Exception:
            pass
        page.wait_for_timeout(args.wait_ms)
        rows = page.evaluate(EXTRACT_JS)
        browser.close()

    lines = ["#EXTM3U"]
    count = 0

    for r in rows:
        h = (r.get("hash") or "").strip().lower()
        if not HASH_RE.match(h):
            continue

        canal = (r.get("canal") or "").strip() or f"Canal {h[:8]}"
        grupo = (r.get("grupo") or "").strip() or "General"
        etiqueta = (r.get("etiqueta") or "").strip()
        calidad = (r.get("calidad") or "").strip()
        id_canal = (r.get("idCanal") or "").strip() or h[:12]

        partes = [canal]
        if etiqueta and etiqueta != "Enlace 1":
            partes.append(f"[{etiqueta}]")
        if calidad:
            partes.append(f"({calidad})")
        display_name = " ".join(partes)

        url = args.stream_template.replace("{id}", h).replace("{hash}", h)
        lines.append(
            f'#EXTINF:-1 tvg-id="{sanitize_attr(id_canal)}" '
            f'tvg-name="{sanitize_attr(canal)}" '
            f'group-title="{sanitize_attr(grupo)}",{display_name}'
        )
        lines.append(url)
        count += 1

    if count == 0:
        print("AVISO: No se encontraron enlaces tras renderizar la página.", file=sys.stderr)
        return 2

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"OK: {count} entradas guardadas en {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
