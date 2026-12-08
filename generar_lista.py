from pathlib import Path
from datetime import datetime
import urllib.request
import urllib.error
import ssl
import json

URLS = [
    "https://ipfs.bytokyo.dpdns.org/k51qzi5uqu5dh5qej4b9wlcr5i6vhc7rcfkekhrxqek5c9lk6gdaiik820fecs/hashes.json",
    "https://dweb.link/ipns/k51qzi5uqu5dh5qej4b9wlcr5i6vhc7rcfkekhrxqek5c9lk6gdaiik820fecs/hashes.json",
    "https://ipfs.io/ipns/k51qzi5uqu5dh5qej4b9wlcr5i6vhc7rcfkekhrxqek5c9lk6gdaiik820fecs/hashes.json",
]
BASE_DIR = Path(__file__).resolve().parent
CARPETA_ANTIGUAS = BASE_DIR / "antiguas"
OUTPUT_FILE = BASE_DIR / "lista_laliga.txt"
DESTINO_FINAL = BASE_DIR / "112"
DEFAULT_GROUP = "LA_LIGA"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json,text/plain,*/*",
    "Accept-Language": "es-ES,es;q=0.9,en;q=0.8",
    "Connection": "keep-alive",
}


def fetch_json(urls: list[str]):
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE

    last_error = None
    for url in urls:
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, context=ctx, timeout=30) as response:
                raw = response.read().decode("utf-8", errors="replace")
                print(f"Descargados {len(raw)} bytes desde {url}")
                return json.loads(raw)
        except Exception as e:
            print(f"Fallo en {url}: {e}")
            last_error = e

    raise RuntimeError(f"No se pudo descargar el JSON en ninguna URL. Último error: {last_error}")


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


def archivar_lista_anterior(archivo_destino: Path, marca_tiempo: str) -> None:
    if not archivo_destino.exists():
        return

    CARPETA_ANTIGUAS.mkdir(parents=True, exist_ok=True)
    destino_backup = CARPETA_ANTIGUAS / f"{archivo_destino.name}_{marca_tiempo}"

    contador = 1
    while destino_backup.exists():
        destino_backup = CARPETA_ANTIGUAS / f"{archivo_destino.name}_{marca_tiempo}_{contador}"
        contador += 1

    archivo_destino.rename(destino_backup)
    print(f"Lista anterior movida a '{destino_backup.relative_to(BASE_DIR)}'.")


def main() -> None:
    try:
        data = fetch_json(URLS)
        items = extract_items(data)
        print(f"Elementos encontrados en el JSON: {len(items)}")

        lines = build_m3u_lines(items)
        if len(lines) <= 1:
            raise RuntimeError("No se generaron canales válidos.")

        marca_tiempo = datetime.now().strftime("%Y%m%d_%H%M%S")
        archivar_lista_anterior(DESTINO_FINAL, marca_tiempo)

        OUTPUT_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"Archivo guardado en: {OUTPUT_FILE.resolve()}")
        print(f"Total canales exportados: {(len(lines) - 1) // 2}")
    except Exception as e:
        print(f"ERROR: {e}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
