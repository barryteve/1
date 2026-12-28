#!/usr/bin/env python3
"""
Renderiza https://gabriel-acestream.pages.dev/ con Playwright y genera
listas/vigentes/4001 con diagnóstico de conteo.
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

EXTRACT_JS = r"""
() => {
  const hashRe = /^[a-f0-9]{40}$/i;
  const acePrefix = new RegExp('^acestream://', 'i');
  const rows = [];
  let sectionsCount = 0;
  let cardsCount = 0;
  let cardsWithoutHash = 0;

  const sections = document.querySelectorAll('section.group-section');
  sectionsCount = sections.length;

  const processCard = (card, grupoDefault) => {
    cardsCount++;
    const section = card.closest('section.group-section');
    const grupo =
      section?.querySelector('.group-title > span:first-child')?.textContent.trim() ||
      grupoDefault ||
      'General';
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

    for (const chip of card.querySelectorAll('.chips .chip, .chip[data-rating-hash]')) {
      addLink({
        hash: chip.dataset.ratingHash || chip.getAttribute('data-rating-hash') || '',
        etiqueta: chip.querySelector('.chip-label')?.textContent || '',
        calidad: chip.querySelector('.badge:not(.badge-new)')?.textContent || '',
        titulo: chip.title || ''
      });
    }

    if (enlaces.length === 0) {
      const playHref = card.querySelector('.btn-play')?.getAttribute('href') || '';
      const copyHash = card.querySelector('.btn-copy-id')?.dataset.hash || '';
      const badgeHash = card.querySelector('.badges[data-rating-hash]')?.dataset.ratingHash || '';
      const fromHref = playHref.replace(acePrefix, '');
      addLink({ hash: copyHash || badgeHash || fromHref, etiqueta: 'Enlace 1' });
    }

    if (enlaces.length === 0) cardsWithoutHash++;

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
  };

  if (sectionsCount > 0) {
    for (const section of sections) {
      const grupo = section.querySelector('.group-title > span:first-child')?.textContent.trim() || 'General';
      for (const card of section.querySelectorAll('article.card')) {
        processCard(card, grupo);
      }
    }
  } else {
    for (const card of document.querySelectorAll('article.card')) {
      processCard(card, 'General');
    }
  }

  return {
    rows,
    stats: {
      sectionsCount,
      cardsCount,
      cardsWithoutHash,
      rawRowsCount: rows.length,
      uniqueHashesInDom: new Set(rows.map(r => r.hash)).size
    }
  };
}
"""

EXPAND_JS = r"""
async () => {
  const keywords = ['ver más', 'ver mas', 'mostrar todo', 'mostrar todos', 'cargar más', 'cargar mas', 'load more', 'show all'];
  let clicked = 0;
  for (const el of document.querySelectorAll('button, [role="button"], a')) {
    const txt = (el.textContent || '').trim().toLowerCase();
    if (!txt || txt.length > 40) continue;
    if (keywords.some(k => txt.includes(k))) {
      try {
        el.click();
        clicked++;
      } catch (_) {}
    }
  }
  return clicked;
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
    p.add_argument("--max-rounds", type=int, default=int(os.getenv("ACE_SCROLL_ROUNDS", "25")))
    return p.parse_args()


def main() -> int:
    args = parse_args()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1920, "height": 1080})
        page.goto(args.url, wait_until="domcontentloaded", timeout=60000)
        try:
            page.wait_for_load_state("networkidle", timeout=25000)
        except Exception:
            pass
        try:
            page.wait_for_selector("article.card", timeout=25000)
        except Exception:
            pass

        prev_cards = -1
        stable_rounds = 0
        for _ in range(args.max_rounds):
            page.evaluate(EXPAND_JS)
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            page.wait_for_timeout(800)
            cards_now = page.evaluate("document.querySelectorAll('article.card').length")
            if cards_now == prev_cards:
                stable_rounds += 1
                if stable_rounds >= 3:
                    break
            else:
                stable_rounds = 0
                prev_cards = cards_now

        payload = page.evaluate(EXTRACT_JS)
        browser.close()

    stats = payload.get("stats", {})
    rows = payload.get("rows", [])
    print(f"STATS: {stats}", file=sys.stderr)

    lines = ["#EXTM3U"]
    count = 0
    seen_hashes: set[str] = set()

    for r in rows:
        h = (r.get("hash") or "").strip().lower()
        if not HASH_RE.match(h):
            continue
        if h in seen_hashes:
            continue
        seen_hashes.add(h)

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
