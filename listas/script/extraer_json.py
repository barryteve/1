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

JS_LIST_FILTERS = r"""
() => {
  const candidates = [];
  const selectors = [
    'nav button', 'nav a', '.tabs button', '.tab', '.filter-btn',
    '.filters button', '.group-nav button', '.category-btn',
    '[role="tab"]', '[data-group]', '[data-category]'
  ];
  const seen = new Set();
  for (const sel of selectors) {
    for (const el of document.querySelectorAll(sel)) {
      const text = (el.textContent || '').trim();
      const key = `${el.tagName}|${text}|${el.dataset.group || ''}|${el.dataset.category || ''}`;
      if (seen.has(key)) continue;
      seen.add(key);
      candidates.push({
        tag: el.tagName,
        text: text.slice(0, 60),
        group: el.dataset.group || '',
        category: el.dataset.category || ''
      });
    }
  }
  return candidates;
}
"""


def merge_rows(target: dict, new_rows: list):
    for r in new_rows:
        key = r.get("idCanal") or f"{r.get('grupo','')}::{r.get('canal','')}"
        if key not in target:
            target[key] = {
                "grupo": r.get("grupo", ""),
                "canal": r.get("canal", ""),
                "idCanal": r.get("idCanal", ""),
                "enlaces": list(r.get("enlaces") or []),
            }
        else:
            existing_ids = {e.get("id") for e in target[key]["enlaces"]}
            for en in r.get("enlaces") or []:
                if en.get("id") not in existing_ids:
                    target[key]["enlaces"].append(en)
                    existing_ids.add(en.get("id"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default=DEFAULT_URL)
    parser.add_argument("--out", required=True)
    parser.add_argument("--debug", default="listas/debug_raw.json")
    args = parser.parse_args()

    collected = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.goto(args.url, wait_until="networkidle", timeout=60000)
        page.wait_for_selector("article.card", timeout=30000)

        merge_rows(collected, page.evaluate(JS_EXTRACTOR))

        # 1) Si hay un <select> de grupos/categorías, recorre todas sus opciones
        selects = page.locator("select")
        for s_idx in range(selects.count()):
            sel = selects.nth(s_idx)
            opts = sel.locator("option")
            for o_idx in range(opts.count()):
                val = opts.nth(o_idx).get_attribute("value")
                if val is not None:
                    try:
                        sel.select_option(val)
                        page.wait_for_timeout(400)
                        merge_rows(collected, page.evaluate(JS_EXTRACTOR))
                    except Exception:
                        pass

        # 2) Recorre pestañas / botones de filtro visibles
        filter_locators = page.locator(
            'button, [role="tab"], .chip-filter, .filter-chip, .nav-pill, .tab-btn'
        )
        total_btns = min(filter_locators.count(), 60)
        for i in range(total_btns):
            btn = filter_locators.nth(i)
            try:
                if not btn.is_visible():
                    continue
                txt = (btn.inner_text(timeout=500) or "").strip()
                if not txt or len(txt) > 45:
                    continue
                btn.click(timeout=1500)
                page.wait_for_timeout(350)
                merge_rows(collected, page.evaluate(JS_EXTRACTOR))
            except Exception:
                pass

        candidates = page.evaluate(JS_LIST_FILTERS)
        browser.close()

    rows = list(collected.values())
    total_ids = sum(len(r.get("enlaces") or []) for r in rows)
    grupos = sorted({r.get("grupo", "") for r in rows})
    print(f"Canales acumulados: {len(rows)} | IDs: {total_ids} | Grupos: {len(grupos)}")
    print("Grupos:", grupos)

    debug_path = Path(args.debug)
    debug_path.parent.mkdir(parents=True, exist_ok=True)
    debug_path.write_text(
        json.dumps({"rows_count": len(rows), "grupos": grupos, "candidates": candidates[:40]}, ensure_ascii=False, indent=2),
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
