from pathlib import Path
from datetime import datetime
import urllib.request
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
CHANGELOG_FILE = BASE_DIR / "CHANGELOG.md"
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
        for k, v in data.items():
            if isinstance(v, dict):
                v.setdefault("hash", k)
                items.append(v)
        if items:
            return items
    raise ValueError(f"Estructura no reconocida: {type(data)}")


def build_m3u_lines(items: list[dict]) -> list[str]:
    items_ordenados = sorted(items, key=prioridad_canal)
    lines: list[str] = ["#EXTM3U"]
    for item in items_ordenados:
        title = str(item.get("title") or item.get("name") or "").strip()
        tvg_id = str(item.get("tvg_id") or item.get("id") or "").strip()
        logo = str(item.get("logo") or item.get("tvg_logo") or "").strip()
        raw_group = str(
            item.get("group") or item.get("group-title") or item.get("group_title") or ""
        ).strip()
        group_title = raw_group or DEFAULT_GROUP

        acestream_hash = str(
            item.get("hash") or item.get("url") or item.get("id") or ""
        ).strip().replace("acestream://", "")

        if not acestream_hash:
            continue

        lines.append(
            f'#EXTINF:-1 tvg-id="{tvg_id}" '
            f'tvg-name="{title}" '
            f'tvg-logo="{logo}" '
            f'group-title="{group_title}",{title}'
        )
        lines.append(f"acestream://{acestream_hash}")
    return lines


def parsear_canales_m3u(texto: str) -> dict[str, tuple[str, str]]:
    canales: dict[str, tuple[str, str]] = {}
    lineas = [l.strip() for l in texto.splitlines() if l.strip()]
    for i, linea in enumerate(lineas):
        if linea.startswith("#EXTINF:") and i + 1 < len(lineas):
            url = lineas[i + 1]
            if url.startswith("acestream://"):
                h = url.replace("acestream://", "", 1).strip()
                titulo = linea.split(",", 1)[1].strip() if "," in linea else h
                canales[h] = (titulo, linea)
    return canales


def archivar_lista_anterior(archivo_salida: Path, marca_tiempo: str) -> Path | None:
    if not archivo_salida.exists():
        return None
    CARPETA_ANTIGUAS.mkdir(parents=True, exist_ok=True)
    destino_backup = CARPETA_ANTIGUAS / f"{archivo_salida.name}_{marca_tiempo}"
    contador = 1
    while destino_backup.exists():
        destino_backup = CARPETA_ANTIGUAS / f"{archivo_salida.name}_{marca_tiempo}_{contador}"
        contador += 1
    archivo_salida.rename(destino_backup)
    print(f"Lista anterior movida a '{destino_backup.relative_to(BASE_DIR)}'.")
    return destino_backup


def registrar_cambios(backup_nombre: str, texto_anterior: str, texto_nuevo: str) -> None:
    antes = parsear_canales_m3u(texto_anterior)
    ahora = parsear_canales_m3u(texto_nuevo)

    anadidos = [h for h in ahora if h not in antes]
    eliminados = [h for h in antes if h not in ahora]
    modificados = [h for h in ahora if h in antes and ahora[h][1] != antes[h][1]]

    if not anadidos and not eliminados and not modificados:
        return

    fecha_legible = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entrada = [
        f"## {fecha_legible} — Lista `112` (Backup: `{backup_nombre}`)",
        f"- Total anterior: **{len(antes)}** | Total actual: **{len(ahora)}**",
        f"- Añadidos: **{len(anadidos)}** | Eliminados: **{len(eliminados)}** | Modificados: **{len(modificados)}**",
    ]
    if anadidos:
        entrada.append("### Añadidos")
        for h in anadidos:
            entrada.append(f"- {ahora[h][0]} (`{h}`)")
    if eliminados:
        entrada.append("### Eliminados")
        for h in eliminados:
            entrada.append(f"- {antes[h][0]} (`{h}`)")
    if modificados:
        entrada.append("### Modificados")
        for h in modificados:
            entrada.append(f"- {ahora[h][0]} (`{h}`)")

    entrada.append("")
    bloque_nuevo = "\n".join(entrada) + "\n"

    cabecera = "# Log de cambios de la lista 112\n\n"
    contenido_previo = CHANGELOG_FILE.read_text(encoding="utf-8") if CHANGELOG_FILE.exists() else cabecera
    if contenido_previo.startswith(cabecera):
        resto = contenido_previo[len(cabecera):]
        CHANGELOG_FILE.write_text(cabecera + bloque_nuevo + resto, encoding="utf-8")
    else:
        CHANGELOG_FILE.write_text(bloque_nuevo + contenido_previo, encoding="utf-8")
    print(f"Cambios de '112' registrados en '{CHANGELOG_FILE.name}'.")


def main() -> None:
    data = fetch_json(URLS)
    items = extract_items(data)
    print(f"Elementos encontrados en el JSON: {len(items)}")

    lines = build_m3u_lines(items)
    if len(lines) <= 1:
        raise RuntimeError("No se generaron canales válidos.")

    nuevo_contenido = "\n".join(lines) + "\n"
    marca_tiempo = datetime.now().strftime("%Y%m%d_%H%M%S")

    if ARCHIVO_SALIDA.exists():
        contenido_anterior = ARCHIVO_SALIDA.read_text(encoding="utf-8", errors="replace")
        if contenido_anterior == nuevo_contenido:
            print("La lista '112' no ha cambiado. No se archiva.")
            return
        backup = archivar_lista_anterior(ARCHIVO_SALIDA, marca_tiempo)
        ARCHIVO_SALIDA.write_text(nuevo_contenido, encoding="utf-8")
        if backup is not None:
            registrar_cambios(backup.name, contenido_anterior, nuevo_contenido)
    else:
        ARCHIVO_SALIDA.write_text(nuevo_contenido, encoding="utf-8")

    print(f"Guardada lista en '112' ({(len(lines) - 1) // 2} canales).")


if __name__ == "__main__":
    main()
