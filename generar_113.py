from pathlib import Path
from datetime import datetime
import urllib.request
import urllib.parse
import http.cookiejar
import ssl
import json
import re
from html.parser import HTMLParser

ORIGENES = [
    [
        "https://ipfs.bytokyo.dpdns.org/k51qzi5uqu5dh5qej4b9wlcr5i6vhc7rcfkekhrxqek5c9lk6gdaiik820fecs/",
        "https://ipfs.bytokyo.dpdns.org/k51qzi5uqu5dh5qej4b9wlcr5i6vhc7rcfkekhrxqek5c9lk6gdaiik820fecs/hashes.json",
    ],
    [
        "https://ipfs2.bytokyo.dpdns.org/k51qzi5uqu5di462t7j4vu4akwfhvtjhy88qbupktvoacqfqe9uforjvhyi4wr/",
        "https://ipfs2.bytokyo.dpdns.org/k51qzi5uqu5di462t7j4vu4akwfhvtjhy88qbupktvoacqfqe9uforjvhyi4wr/hashes.json",
    ],
    [
        "https://ipfs2.elcano-ipfs.workers.dev/k51qzi5uqu5dh5qej4b9wlcr5i6vhc7rcfkekhrxqek5c9lk6gdaiik820fecs/",
        "https://ipfs2.elcano-ipfs.workers.dev/k51qzi5uqu5dh5qej4b9wlcr5i6vhc7rcfkekhrxqek5c9lk6gdaiik820fecs/hashes.json",
    ],
]

CLAVE_BANNER = "Acepto y entiendo los términos."
BASE_DIR = Path(__file__).resolve().parent
CARPETA_ANTIGUAS = BASE_DIR / "antiguas"
CHANGELOG_FILE = BASE_DIR / "CHANGELOG_113_115.md"
ARCHIVO_000 = BASE_DIR / "000"
INICIO_NUMERO = 113
GRUPO_POR_DEFECTO = "LA_LIGA"

MAPA_ACTIVAS_000 = {
    "AUTOMATICO 01": ("112", "https://raw.githubusercontent.com/barryteve/1/main/112"),
    "AUTOMATICO 02": ("113", "https://raw.githubusercontent.com/barryteve/1/main/113"),
    "AUTOMATICO 03": ("114", "https://raw.githubusercontent.com/barryteve/1/main/114"),
    "AUTOMATICO 04": ("115", "https://raw.githubusercontent.com/barryteve/1/main/115"),
}

MAPA_ANTIGUAS_000 = {
    "Antiguas 01": "112",
    "Antiguas 02": "113",
    "Antiguas 03": "114",
    "Antiguas 04": "115",
}

ETIQUETA_NUMERO_000 = {
    "112": "01",
    "113": "02",
    "114": "03",
    "115": "04",
}

IMAGEN_ANTIGUA = "https://www.softzone.es/app/uploads-softzone.es/2020/07/ace-stream.jpg"
RAW_BASE_ANTIGUAS = "https://raw.githubusercontent.com/barryteve/1/main/antiguas"

CABECERAS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml,application/json,*/*",
    "Accept-Language": "es-ES,es;q=0.9,en;q=0.8",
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


class _FormParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.forms: list[dict] = []
        self._actual: dict | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        d = {k.lower(): (v or "") for k, v in attrs}
        if tag.lower() == "form":
            self._actual = {
                "action": d.get("action", ""),
                "method": (d.get("method") or "POST").upper(),
                "inputs": {},
            }
        elif self._actual is not None and tag.lower() in ("input", "textarea", "select"):
            nombre = d.get("name") or d.get("id")
            if nombre:
                self._actual["inputs"][nombre] = d.get("value", "")

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "form" and self._actual is not None:
            self.forms.append(self._actual)
            self._actual = None


def crear_opener() -> urllib.request.OpenerDirector:
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    cj = http.cookiejar.CookieJar()
    return urllib.request.build_opener(
        urllib.request.HTTPSHandler(context=ctx),
        urllib.request.HTTPCookieProcessor(cj),
    )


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


def intentar_saltar_banner(opener: urllib.request.OpenerDirector, url_base: str, html: str) -> str:
    if "const links" in html:
        return html

    parser = _FormParser()
    parser.feed(html)

    for form in parser.forms:
        action = urllib.parse.urljoin(url_base, form["action"] or url_base)
        payload: dict[str, str] = dict(form["inputs"])
        if payload:
            for clave in list(payload.keys()):
                payload[clave] = CLAVE_BANNER
        else:
            payload = {
                "pass": CLAVE_BANNER,
                "password": CLAVE_BANNER,
                "clave": CLAVE_BANNER,
                "codigo": CLAVE_BANNER,
                "answer": CLAVE_BANNER,
                "banner": CLAVE_BANNER,
                "text": CLAVE_BANNER,
                "input": CLAVE_BANNER,
            }

        datos = urllib.parse.urlencode(payload).encode("utf-8")
        headers = dict(CABECERAS, Referer=url_base, Origin=url_base)
        try:
            if form["method"] == "GET":
                sep = "&" if "?" in action else "?"
                req = urllib.request.Request(f"{action}{sep}{urllib.parse.urlencode(payload)}", headers=headers)
            else:
                req = urllib.request.Request(action, data=datos, headers=headers)
            with opener.open(req, timeout=30) as resp:
                respuesta = resp.read().decode("utf-8", errors="replace")
                if "const links" in respuesta:
                    return respuesta
        except Exception:
            continue

    for campo in ("pass", "password", "clave", "codigo", "answer", "text", "frase", "banner"):
        for metodo in ("POST", "GET"):
            try:
                headers = dict(CABECERAS, Referer=url_base)
                if metodo == "GET":
                    sep = "&" if "?" in url_base else "?"
                    q = urllib.parse.urlencode({campo: CLAVE_BANNER})
                    req = urllib.request.Request(f"{url_base}{sep}{q}", headers=headers)
                else:
                    datos = urllib.parse.urlencode({campo: CLAVE_BANNER}).encode("utf-8")
                    req = urllib.request.Request(url_base, data=datos, headers=headers)
                with opener.open(req, timeout=30) as resp:
                    respuesta = resp.read().decode("utf-8", errors="replace")
                    if "const links" in respuesta:
                        return respuesta
            except Exception:
                continue

    return html


def extraer_canales(opener: urllib.request.OpenerDirector, url: str, contenido: str) -> list[dict]:
    if "<html" in contenido.lower() or "const links" in contenido or "vacaciones" in contenido.lower():
        html_final = intentar_saltar_banner(opener, url, contenido)
        canales_html = extraer_desde_html(html_final)
        if canales_html:
            return canales_html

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

    raise ValueError("No se encontraron canales ni se pudo superar el aviso.")


def obtener_canales_de_origen(opener: urllib.request.OpenerDirector, urls: list[str]) -> list[dict] | None:
    for url in urls:
        try:
            req = urllib.request.Request(url, headers=CABECERAS)
            with opener.open(req, timeout=30) as resp:
                texto = resp.read().decode("utf-8", errors="replace")
            canales = extraer_canales(opener, url, texto)
            if canales:
                print(f"OK ({len(canales)} canales) desde: {url}")
                return canales
        except Exception as exc:
            print(f"No disponible en {url}: {exc}")
    return None


def construir_m3u(canales: list[dict]) -> list[str]:
    canales_ordenados = sorted(canales, key=prioridad_canal)
    lineas: list[str] = ["#EXTM3U"]
    for item in canales_ordenados:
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
    nombre_base = archivo_salida.name
    destino_backup = CARPETA_ANTIGUAS / f"{nombre_base}_{marca_tiempo}"

    contador = 1
    while destino_backup.exists():
        destino_backup = CARPETA_ANTIGUAS / f"{nombre_base}_{marca_tiempo}_{contador}"
        contador += 1

    archivo_salida.rename(destino_backup)
    print(f"Lista anterior movida a '{destino_backup.relative_to(BASE_DIR)}'.")
    return destino_backup


def registrar_cambios(nombre_lista: str, backup_nombre: str, texto_anterior: str, texto_nuevo: str) -> None:
    antes = parsear_canales_m3u(texto_anterior)
    ahora = parsear_canales_m3u(texto_nuevo)

    anadidos = [h for h in ahora if h not in antes]
    eliminados = [h for h in antes if h not in ahora]
    modificados = [h for h in ahora if h in antes and ahora[h][1] != antes[h][1]]

    if not anadidos and not eliminados and not modificados:
        return

    fecha_legible = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entrada = [
        f"## {fecha_legible} — Lista `{nombre_lista}` (Backup: `{backup_nombre}`)",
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

    cabecera = "# Log de cambios de las listas 113, 114 y 115\n\n"
    contenido_previo = CHANGELOG_FILE.read_text(encoding="utf-8") if CHANGELOG_FILE.exists() else cabecera
    if contenido_previo.startswith(cabecera):
        resto = contenido_previo[len(cabecera):]
        CHANGELOG_FILE.write_text(cabecera + bloque_nuevo + resto, encoding="utf-8")
    else:
        CHANGELOG_FILE.write_text(bloque_nuevo + contenido_previo, encoding="utf-8")

    print(f"Cambios de '{nombre_lista}' registrados en '{CHANGELOG_FILE.name}'.")


def _parsear_fecha_backup(nombre_archivo: str, prefijo: str) -> datetime | None:
    sin_prefijo = nombre_archivo[len(prefijo) + 1 :] if nombre_archivo.startswith(f"{prefijo}_") else nombre_archivo
    m = re.match(r"^(\d{4})-?(\d{2})-?(\d{2})[_-](\d{2})-?(\d{2})(?:-?(\d{2}))?", sin_prefijo)
    if not m:
        return None
    anio, mes, dia, hora, minuto = int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4)), int(m.group(5))
    segundo = int(m.group(6)) if m.group(6) else 0
    try:
        return datetime(anio, mes, dia, hora, minuto, segundo)
    except ValueError:
        return None


def _construir_subgrupos_antiguas(prefijo: str, ahora: datetime) -> list[dict]:
    if not CARPETA_ANTIGUAS.exists():
        return []

    etiqueta = ETIQUETA_NUMERO_000.get(prefijo, prefijo)
    entradas: list[tuple[datetime, str, str]] = []
    for ruta in CARPETA_ANTIGUAS.iterdir():
        if not ruta.is_file() or not ruta.name.startswith(f"{prefijo}_"):
            continue
        dt = _parsear_fecha_backup(ruta.name, prefijo)
        if dt is None:
            continue
        dias = max(0, (ahora.date() - dt.date()).days)
        etiqueta_dias = "hoy" if dias == 0 else ("hace 1 día" if dias == 1 else f"hace {dias} días")
        titulo = f"{etiqueta} · {dt.strftime('%Y-%m-%d %H:%M')} ({etiqueta_dias})"
        url_raw = f"{RAW_BASE_ANTIGUAS}/{urllib.parse.quote(ruta.name)}"
        entradas.append((dt, titulo, url_raw))

    entradas.sort(key=lambda x: x[0], reverse=True)

    buckets: dict[str, list[dict]] = {
        "🕒 Últimas 24 horas": [],
        "📅 Últimos 7 días": [],
        "🗓️ Hace 8 a 30 días": [],
        "📦 Hace más de 30 días": [],
    }

    for dt, titulo, url_raw in entradas:
        dias = max(0, (ahora.date() - dt.date()).days)
        item_w3u = {
            "name": titulo,
            "image": IMAGEN_ANTIGUA,
            "url": url_raw,
            "import": True,
        }
        if dias == 0:
            buckets["🕒 Últimas 24 horas"].append(item_w3u)
        elif dias <= 7:
            buckets["📅 Últimos 7 días"].append(item_w3u)
        elif dias <= 30:
            buckets["🗓️ Hace 8 a 30 días"].append(item_w3u)
        else:
            buckets["📦 Hace más de 30 días"].append(item_w3u)

    subgrupos: list[dict] = []
    for nombre_grupo, lista_items in buckets.items():
        if lista_items:
            subgrupos.append({
                "name": f"{nombre_grupo} ({len(lista_items)})",
                "image": IMAGEN_ANTIGUA,
                "groups": lista_items,
            })
    return subgrupos


def _contar_canales_lista(nombre_archivo: str) -> int | None:
    ruta = BASE_DIR / nombre_archivo
    if not ruta.exists():
        return None
    lineas = [l.strip() for l in ruta.read_text(encoding="utf-8", errors="replace").splitlines() if l.strip()]
    return sum(1 for l in lineas if l.startswith("acestream://"))


def actualizar_000_json() -> None:
    if not ARCHIVO_000.exists():
        print("Aviso: no existe el archivo '000' en el repositorio.")
        return

    data = json.loads(ARCHIVO_000.read_text(encoding="utf-8"))
    ahora = datetime.now()
    data["author"] = f"Actualizada {ahora.strftime('%d/%m/%y')}"

    for grupo_raiz in data.get("groups", []):
        if not isinstance(grupo_raiz, dict):
            continue
        for sub in grupo_raiz.get("groups", []):
            if not isinstance(sub, dict):
                continue
            nombre_sub = sub.get("name", "")

            if nombre_sub in MAPA_ACTIVAS_000:
                num_lista, url_lista = MAPA_ACTIVAS_000[nombre_sub]
                sub["url"] = url_lista
                sub["import"] = True
                total_canales = _contar_canales_lista(num_lista)
                if total_canales is not None:
                    sub["info"] = f"Lista {num_lista} · {total_canales} canales · Act. {ahora.strftime('%d/%m/%y %H:%M')}"

            elif nombre_sub in MAPA_ANTIGUAS_000:
                prefijo = MAPA_ANTIGUAS_000[nombre_sub]
                subgrupos = _construir_subgrupos_antiguas(prefijo, ahora)
                sub.pop("url", None)
                sub["groups"] = subgrupos

    ARCHIVO_000.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("Archivo '000' actualizado con listas 112-115 y grupos Antiguas 01-04.")


def main() -> None:
    opener = crear_opener()
    numero_actual = INICIO_NUMERO
    archivos_creados = 0
    marca_tiempo = datetime.now().strftime("%Y-%m-%d_%H-%M")

    for urls_origen in ORIGENES:
        canales = obtener_canales_de_origen(opener, urls_origen)
        if not canales:
            continue

        lineas = construir_m3u(canales)
        if len(lineas) <= 1:
            continue

        nuevo_contenido = "\n".join(lineas) + "\n"
        archivo_salida = BASE_DIR / str(numero_actual)

        if archivo_salida.exists():
            contenido_anterior = archivo_salida.read_text(encoding="utf-8", errors="replace")
            if contenido_anterior == nuevo_contenido:
                print(f"La lista '{archivo_salida.name}' no ha cambiado. No se archiva.")
                numero_actual += 1
                archivos_creados += 1
                continue

            backup = archivar_lista_anterior(archivo_salida, marca_tiempo)
            archivo_salida.write_text(nuevo_contenido, encoding="utf-8")
            if backup is not None:
                registrar_cambios(archivo_salida.name, backup.name, contenido_anterior, nuevo_contenido)
        else:
            archivo_salida.write_text(nuevo_contenido, encoding="utf-8")

        print(f"Guardada lista en '{archivo_salida.name}' ({(len(lineas) - 1) // 2} canales).")
        numero_actual += 1
        archivos_creados += 1

    actualizar_000_json()

    if archivos_creados == 0:
        print("ERROR: Ningún origen devolvió canales válidos.")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
