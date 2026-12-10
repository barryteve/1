from pathlib import Path
from datetime import datetime
import urllib.request
import urllib.parse
import ssl
import json
import re

URLS = [
    "https://ipfs.bytokyo.dpdns.org/k51qzi5uqu5dh5qej4b9wlcr5i6vhc7rcfkekhrxqek5c9lk6gdaiik820fecs/hashes.json",
    "https://dweb.link/ipns/k51qzi5uqu5dh5qej4b9wlcr5i6vhc7rcfkekhrxqek5c9lk6gdaiik820fecs/hashes.json",
    "https://ipfs.io/ipns/k51qzi5uqu5dh5qej4b9wlcr5i6vhc7rcfkekhrxqek5c9lk6gdaiik820fecs/hashes.json",
]

BASE_DIR = Path(__file__).resolve().parent
ARCHIVO_SALIDA = BASE_DIR / "112"
CARPETA_ANTIGUAS = BASE_DIR / "antiguas"
CHANGELOG_FILE = BASE_DIR / "CHANGELOG_112.md"
ARCHIVO_000 = BASE_DIR / "000"
DEFAULT_GROUP = "LA_LIGA"

MAPA_ANTIGUAS_000 = {
    "Antiguas 01": "112",
    "Antiguas 02": "113",
    "Antiguas 03": "114",
    "Antiguas 04": "115",
}
IMAGEN_ANTIGUA = "https://www.softzone.es/app/uploads-softzone.es/2020/07/ace-stream.jpg"
RAW_BASE_ANTIGUAS = "https://raw.githubusercontent.com/barryteve/1/main/antiguas"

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

PAISES_EUROPA = {
    "AL", "AD", "AT", "BE", "BA", "BG", "HR", "CY", "CZ", "DK", "EE", "FI",
    "FR", "DE", "GR", "HU", "IS", "IE", "IT", "XK", "LV", "LI", "LT", "LU",
    "MT", "MD", "MC", "ME", "NL", "MK", "NO", "PL", "PT", "RO", "SM", "RS",
    "SK", "SI", "SE", "CH", "UA", "GB", "UK", "VA",
}


def prioridad_canal(item: dict) -> tuple[int, str]:
    titulo = str(item.get("title") or item.get("name") or "").strip()
    grupo = str(item.get("group") or item.get("group-title") or item.get("group_title") or "").strip()
    texto_busqueda = f"{titulo} {grupo}".upper()

    codigos = re.findall(r"\[([A-Z]{2,3})\]", texto_busqueda)
    if "ES" in codigos or "ESP" in codigos or any(
        k in texto_busqueda for k in ("ESPAÑA", "SPAIN", "MOVISTAR", "DAZN LALIGA", "LALIGA TV", "M+ ")
    ):
        return (0, titulo.lower())
    if any(c in PAISES_EUROPA for c in codigos):
        return (1, titulo.lower())
    if "RU" in codigos or "RUS" in codigos or re.search(r"[\u0400-\u04FF]", titulo):
        return (3, titulo.lower())
    return (2, titulo.lower())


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
        return [x for x in data if isinstance(x, dict)]
    if isinstance(data, dict):
        for key, value in data.items():
            if isinstance(value, list):
                print(f"Lista encontrada en la clave: '{key}'")
                return [x for x in value if isinstance(x, dict)]
        items = []
