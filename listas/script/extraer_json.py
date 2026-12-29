import argparse
import json
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

DEFAULT_URL = "https://gabriel-acestream.pages.dev/"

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
    parser.add_argument("--debug", default="listas/debug_raw.json")
    args = parser.parse_args()

    json_urls = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900})

        def on_response(resp):
            ct = (resp.headers.get("content-type") or "").lower()
            if "json" in ct or resp.url.endswith(".json"):
                json_urls.append((resp.status, resp.url))

        page.on("response", on_response)
        page.goto(args.url, wait_until="networkidle", timeout=60000)
        page.wait_for_selector("article.card", timeout=30000)

        for _ in range(20):
            page.evaluate("window.scrollBy(0, 1200)")
            page.wait_for_timeout(350)

        sections_count = page.locator("section.group-section").count()
        cards_count = page.locator("article.card").count()
        rows = page.evaluate(JS_EXTRACTOR)
        html_snippet = page.content()[:4000]
        browser.close()

    total_ids = sum(len(r.get("enlaces") or []) for r in rows)
    grupos = sorted({r.get("grupo", "") for r in rows})
    print(f"Sections: {sections_count} | Cards: {cards_count} | Canales: {len(rows)} | IDs: {total_ids}")
    print("Grupos:", grupos)
    print("Canales muestra:", [r.get("canal", "") for r in rows[:15]])
    print("JSON responses:", json_urls[:15])

    debug_path = Path(args.debug)
    debug_path.parent.mkdir(parents=True, exist_ok=True)
    debug_path.write_text(
        json.dumps(
            {
                "sections": sections_count,
                "cards": cards_count,
                "json_responses": json_urls,
                "rows": rows,
                "html_snippet": html_snippet,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    if len(rows) < 20:
        raise RuntimeError(f"Captura corta ({len(rows)} canales); revisa artifact debug-extraccion")

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)
