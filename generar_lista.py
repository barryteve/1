from pathlib import Path
import urllib.request
import ssl
import json

URL = "https://ipfs.bytokyo.dpdns.org/k51qzi5uqu5dh5qej4b9wlcr5i6vhc7rcfkekhrxqek5c9lk6gdaiik820fecs/hashes.json"
OUTPUT_FILE = Path(__file__).parent / "lista_laliga.txt"
DEFAULT_GROUP = "LA_LIGA"


def fetch_json(url: str):
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE

    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0"},
    )
    with urllib.request.urlopen(req, context=ctx, timeout=30) as response:
        raw = response.read().decode("utf-8", errors="replace")
        print(f"Descargados {len(raw)} bytes.")
        return json.loads(raw)


def extract_items(data) -> list[dict]:
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key, value in data.items():
            if isinstance(value, list):
                print(f"Lista encontrada en la clave: '{key}'")
                return value
        items = []
        for k, v in data.items():
            if isinstance(v, dict):
                v.setdefault("hash", k)
                items.append(v)
        if items:
            return items
    raise ValueError(f"Estructura no reconocida: {type(data)}")


def format_group(raw_group: str) -> str:
    cleaned = raw_group.strip()
    if not cleaned:
        return DEFAULT_GROUP
    return cleaned


def build_m3u_lines(items: list[dict]) -> list[str]:
    lines: list[str] = ["#EXTM3U"]
    for item in items:
        if not isinstance(item, dict):
            continue

        title = str(item.get("title") or item.get("name") or "").strip()
        tvg_id = str(item.get("tvg_id") or item.get("id") or "").strip()
        logo = str(item.get("logo") or item.get("tvg_logo") or "").strip()
        raw_group = str(
            item.get("group")
            or item.get("group-title")
            or item.get("group_title")
            or ""
        )
        group_title = format_group(raw_group)

        acestream_hash = str(
            item.get("hash") or item.get("url") or item.get("id") or ""
        ).strip()
        acestream_hash = acestream_hash.replace("acestream://", "")

        if not acestream_hash:
            continue

        extinf = (
            f'#EXTINF:-1 tvg-id="{tvg_id}" '
            f'tvg-name="{title}" '
            f'tvg-logo="{logo}" '
            f'group-title="{group_title}",{title}'
        )
        lines.append(extinf)
        lines.append(f"acestream://{acestream_hash}")
    return lines


def main() -> None:
    try:
        data = fetch_json(URL)
        items = extract_items(data)
        print(f"Elementos encontrados en el JSON: {len(items)}")

        lines = build_m3u_lines(items)
        OUTPUT_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"Archivo guardado en: {OUTPUT_FILE.resolve()}")
        print(f"Total canales exportados: {(len(lines) - 1) // 2}")
    except Exception as e:
        print(f"ERROR: {e}")


if __name__ == "__main__":
    main()
