from pathlib import Path
import urllib.request
import ssl
import json
import re

# Cada entrada representa una lista/origen distinto.
# Si un origen tiene hashes.json y/o HTML con `const links`, se intenta en orden.
ORIGENES = [
    [
        "https://ipfs.bytokyo.dpdns.org/k51qzi5uqu5dh5qej4b9wlcr5i6vhc7rcfkekhrxqek5c9lk6gdaiik820fecs/hashes.json",
        "https://ipfs.bytokyo.dpdns.org/k51qzi5uqu5dh5qej4b9wlcr5i6vhc7rcfkekhrxqek5c9lk6gdaiik820fecs/",
    ],
    [
        "https://ipfs2.bytokyo.dpdns.org/k51qzi5uqu5di462t7j4vu4akwfhvtjhy88qbupktvoacqfqe9uforjvhyi4wr/hashes.json",
        "https://ipfs2.bytokyo.dpdns.org/k51qzi5uqu5di462t7j4vu4akwfhvtjhy88qbupktvoacqfqe9uforjvhyi4wr/",
    ],
    [
        "https://ipfs2.elcano-ipfs.workers.dev/k51qzi5uqu5dh5qej4b9wlcr5i6vhc7rcfkekhrxqek5c9lk6gdaiik820fecs/hashes.json",
        "https://ipfs2.elcano-ipfs.workers.dev/k51qzi5uqu5dh5qej4b9wlcr5i6vhc7rcfkekhrxqek5c9lk6gdaiik820fecs/",
    ],
]

BASE_DIR = Path(__file__).resolve().parent
INICIO_NUMERO = 113
GRUPO_POR_DEFECTO = "LA_LIGA"

CABECERAS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json,text/html,text/plain,*/*",
    "Accept-Language": "es-ES,es;q=0.9,en;q=0.8",
}


def descargar_texto(url: str) -> str:
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE

    req = urllib.request.Request(url, headers=CABECERAS)
    with urllib.request.urlopen(req, context=ctx, timeout=30) as resp:
        return resp.read().decode("utf-8", errors="replace")


def extraer_desde_html(html: str) -> list[dict]:
    match = re.search(r"const\s+links\s*=\s*(\[\s*\{.*?\}\s*\])\s*;", html, re.DOTALL)
    if not match:
        return []
    raw_lista = json.loads(match.group(1))
    canales: list[dict] = []
    for item in raw_lista:
        if isinstance(item, dict):
            canales.append({
                "title": item.get("name") or item.get("title") or "",
                "hash": item.get("url") or item.get("hash") or "",
                "group": item.get("group") or "",
                "logo": item.get("logo") or "",
                "tvg_id": item.get("tvg_id") or "",
            })
    return canales


def extraer_canales(contenido: str) -> list[dict]:
    limpio = contenido.lstrip()
    if limpio.startswith("{") or limpio.startswith("["):
        data = json.loads(limpio)
        if isinstance(data, list):
            return [x for x in data if isinstance(x, dict)]
        if isinstance(data, dict):
            for val in data.values():
                if isinstance(val, list):
                    return [x for x in val if isinstance(x, dict)]
            salida = []
            for k, v in data.items():
                if isinstance(v, dict):
                    v.setdefault("hash", k)
                    salida.append(v)
            if salida:
                return salida

    if "<html" in contenido.lower() or "const links" in contenido:
        canales_html = extraer_desde_html(contenido)
        if canales_html:
            return canales_html

    raise ValueError("Formato no reconocido en el origen descargado.")


def obtener_canales_de_origen(urls: list[str]) -> list[dict] | None:
    for url in urls:
        try:
            texto = descargar_texto(url)
            canales = extraer_canales(texto)
            if canales:
                print(f"OK ({len(canales)} canales) desde: {url}")
                return canales
        except Exception as exc:
            print(f"No disponible en {url}: {exc}")
    return None


def construir_m3u(canales: list[dict]) -> list[str]:
    lineas: list[str] = ["#EXTM3U"]
    for item in canales:
        titulo = str(item.get("title") or item.get("name") or "").strip()
        tvg_id = str(item.get("tvg_id") or "").strip()
        logo = str(item.get("logo") or "").strip()
        grupo = str(
            item.get("group") or item.get("group-title") or item.get("group_title") or ""
        ).strip() or GRUPO_POR_DEFECTO

        raw_hash = str(item.get("hash") or item.get("url") or "").strip()
        hash_limpio = raw_hash.replace("acestream://", "").strip()
        if not hash_limpio:
            continue

        lineas.append(
            f'#EXTINF:-1 tvg-id="{tvg_id}" '
            f'tvg-name="{titulo}" '
            f'tvg-logo="{logo}" '
            f'group-title="{grupo}",{titulo}'
        )
        lineas.append(f"acestream://{hash_limpio}")
    return lineas


def main() -> None:
    numero_actual = INICIO_NUMERO
    archivos_creados = 0

    for urls_origen in ORIGENES:
        canales = obtener_canales_de_origen(urls_origen)
        if not canales:
            continue

        lineas = construir_m3u(canales)
        if len(lineas) <= 1:
            continue

        archivo_salida = BASE_DIR / str(numero_actual)
        archivo_salida.write_text("\n".join(lineas) + "\n", encoding="utf-8")
        print(f"Guardada lista en '{archivo_salida.name}' ({(len(lineas) - 1) // 2} canales).")

        numero_actual += 1
        archivos_creados += 1

    if archivos_creados == 0:
        print("ERROR: Ningún origen devolvió canales válidos.")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
