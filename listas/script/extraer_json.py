import argparse
import json
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

DEFAULT_URL = "https://gabriel-acestream.pages.dev/"

JS_EXPAND_AND_COUNT = r"""
async () => {
  // Intenta abrir botones típicos de "ver más" / "mostrar todos" sin romper navegación
  for (const el of document.querySelectorAll('button, [role="button"]')) {
    const txt = (el.textContent || '').trim().toLowerCase();
    if (/ver\s+todo|mostrar\s+todo|cargar\s+m[aá]s|expandir|all/.test(txt) && txt.length < 40) {
      try { el.click(); } catch (_) {}
    }
  }
  return {
    sections: document.querySelectorAll('section.group-section').length,
    cards: document.querySelectorAll('article.card').length,
    chips: document.querySelectorAll('article.card .chips .chip').length,
  };
}
"""

JS_EXTRACTOR = r"""
() => {
  const hashRe = /^[a-f0-9]{40}$/i;
  const rows = [];

  for (const section of document.querySelectorAll('section.group-section')) {
    const grupo = section.querySelector('.group-title > span:first-child')?.textContent.trim() || '';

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
          acestream: `acestream://${clean}`,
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

      rows.push({ grupo, canal, idCanal, enlaces });
    }
  }
  return rows;
}
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default=DEFAULT_URL)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    json_responses = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900})

        def on_response(resp):
            ct = (resp.headers.get("content-type") or "").lower()
            if "json" in ct or resp.url.endswith(".json"):
                json_responses.append((resp.status, resp.url))

        page.on("response", on_response)
        page.goto(args.url, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_selector("article.card", timeout=30000)

        # Scroll progresivo hasta que deje de crecer el número de chips/cards
        prev_chips = -1
        for _ in range(25):
            stats = page.evaluate(JS_EXPAND_AND_COUNT)
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            page.wait_for_timeout(600)
            if stats["chips"] == prev_chips and stats["chips"] > 0:
                break
            prev_chips = stats["chips"]

        print("Stats finales DOM:", stats)
        print("Respuestas JSON detectadas:", json_responses[:15])

        rows = page.evaluate(JS_EXTRACTOR)
        browser.close()

    if not rows:
        raise RuntimeError("No se extrajeron canales")

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    total_ids = sum(len(r.get("enlaces") or []) for r in rows)
    print(f"Canales: {len(rows)} | IDs: {total_ids} -> {out_path}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)
