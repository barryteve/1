import argparse
import html
import json
import re
from pathlib import Path

LOGO_EMOJIS_RE = re.compile(r"[\U0001F1E6-\U0001FAFF\u2600-\u27BF\uFE0F\u200D]+")


def strip_logos(text: str) -> str:
    s = html.unescape(text or "").strip()
    s = LOGO_EMOJIS_RE.sub(" ", s)
    s = re.sub(r"\s+", " ", s).strip(" -–—|·")
    return s


def format_etiqueta_short(etiqueta: str) -> str:
    lbl = (etiqueta or "").strip()
    if not lbl:
        return ""
    m = re.match(r"^enlace\s*(\d+)$", lbl, re.I)
    return f"Enl{m.group(1)}" if m else lbl


def sanitize_attr(value: str) -> str:
    return value.replace('"', "").replace("\n", " ").replace("\r", " ").strip()


def natural_sort_key(text: str):
    # Ordena alfabéticamente sin mayúsculas/minúsculas y con números naturales (ej. "Canal 2" antes que "Canal 10")
    parts = re.split(r"(\d+)", (text or "").casefold())
    return [int(p) if p.isdigit() else p for p in parts]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--json-file", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    data = json.loads(Path(args.json_file).read_text(encoding="utf-8"))

    # Conserva el orden exacto en que aparecen los grupos en el JSON extraído
    group_order: dict[str, int] = {}
    grouped_items: dict[str, list[dict]] = {}

    for item in data:
        grupo = strip_logos(item.get("grupo") or "General") or "General"
        if grupo not in group_order:
            group_order[grupo] = len(group_order)
            grouped_items[grupo] = []
        grouped_items[grupo].append(item)

    lines = ["#EXTM3U"]

    for grupo in sorted(group_order, key=lambda g: group_order[g]):
        canales_ordenados = sorted(
            grouped_items[grupo],
            key=lambda it: (
                natural_sort_key(strip_logos(it.get("canal") or "Canal AceStream")),
                str(it.get("idCanal") or "").casefold(),
            ),
        )

        for item in canales_ordenados:
            canal = strip_logos(item.get("canal") or "Canal AceStream") or "Canal AceStream"
            id_canal = str(item.get("idCanal") or "").strip()

            for idx, en in enumerate(item.get("enlaces") or [], 1):
                h = str(en.get("id") or "").strip().lower()
                if not re.match(r"^[a-f0-9]{40}$", h):
                    continue
                etiqueta = format_etiqueta_short(en.get("etiqueta") or f"Enlace {idx}")
                calidad = str(en.get("calidad") or "").strip()
                partes = [p for p in [canal, etiqueta, calidad, h[-4:]] if p]
                display_name = " ".join(partes)

                lines.append(
                    f'#EXTINF:-1 tvg-id="{sanitize_attr(id_canal or h[:12])}" '
                    f'tvg-name="{sanitize_attr(canal)}" '
                    f'group-title="{sanitize_attr(grupo)}",{display_name}'
                )
                lines.append(f"acestream://{h}")

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
