from pathlib import Path
from datetime import datetime
import urllib.request
import urllib.parse
import http.cookiejar
import ssl
import json
import re
from html.parser import HTMLParser

URL_ORIGEN = "https://mylinkpaste.pages.gay/?code=695d5309d05ee80b5cd7efad"
CLAVE_BANNER = "Acepto y entiendo los términos."

BASE_DIR = Path(__file__).resolve().parent
RANURA = "06"
ARCHIVO_SALIDA = BASE_DIR / "118"
CARPETA_ANTIGUAS = BASE_DIR / "antiguas"
CHANGELOG_FILE = BASE_DIR / "CHANGELOG_118.md"
ARCHIVO_000 = BASE_DIR / "000"
GRUPO_POR_DEFECTO = "LA_LIGA"

IMAGEN_ANTIGUA = "https://www.softzone.es/app/uploads-softzone.es/2020/07/ace-stream.jpg"
RAW_BASE_REPO = "https://raw.githubusercontent.com/barryteve/1/main"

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


def limpiar_hash(valor: str) -> str:
    s = str(valor or "").strip()
    if s.lower().startswith("acestream://"):
        s = s[len("acestream://"):].strip()
    m = re.search(r"\b([a-fA-F0-9]{40})\b", s)
    return m.group(1).lower() if m else ""


def normalizar_grupo(grupo: str) -> str:
    g = re.sub(r"\s+", " ", str(grupo or "").strip())
    if not g:
        return GRUPO_POR_DEFECTO
    return g.upper().replace(" ", "_")


def prioridad_canal(item: dict) -> tuple[int, str]:
    titulo = str(item.get("title") or item.get("name") or "").strip()
    grupo = str(item.get("group") or item.get("group-title") or item.get("group_title") or "").strip()
    texto_busqueda = f"{titulo} {grupo}".upper()

    codigos = re.findall(r"\[([A-Z]{2,3})\]", texto_busqueda)
    if "ES" in codigos or "ESP" in codigos or any(
        k in texto_busqueda for k in (
            "ESPAÑA", "SPAIN", "MOVISTAR", "DAZN LALIGA", "LALIGA",
            "HYPERMOTION", "M+ ", "TDT", "RFEF", "TELEDEPORTE", "REAL MADRID TV", "ESPORT3"
        )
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


def extraer_desde_json_obj(data) -> list[dict]:
    if isinstance(data, list):
        salida: list[dict] = []
        for x in data:
            if not isinstance(x, dict):
                continue
            h = limpiar_hash(x.get("hash") or x.get("url") or x.get("id") or x.get("acestream") or "")
            if h:
                salida.append({
                    "title": x.get("title") or x.get("name") or x.get("canal") or h,
                    "hash": h,
                    "group": x.get("group") or x.get("categoria") or x.get("category") or GRUPO_POR_DEFECTO,
                    "logo": x.get("logo") or x.get("image") or "",
                    "tvg_id": x.get("tvg_id") or "",
                })
        return salida

    if isinstance(data, dict):
        if "groups" in data and isinstance(data["groups"], list):
            salida_w3u: list[dict] = []

            def recorrer_w3u(nodo: dict, grupo_padre: str = GRUPO_POR_DEFECTO) -> None:
                nombre_g = str(nodo.get("name") or grupo_padre).strip()
                for st in nodo.get("stations", []) or []:
                    if isinstance(st, dict) and st.get("url"):
                        h = limpiar_hash(st.get("url") or "")
                        if h:
                            salida_w3u.append({
                                "title": st.get("name") or h,
                                "hash": h,
                                "group": nombre_g,
                                "logo": st.get("image") or "",
                            })
                for sub in nodo.get("groups", []) or []:
                    if isinstance(sub, dict):
                        recorrer_w3u(sub, nombre_g)

            recorrer_w3u(data)
            if salida_w3u:
                return salida_w3u

        for val in data.values():
            if isinstance(val, list):
                candidatos = extraer_desde_json_obj(val)
                if candidatos:
                    return candidatos

        salida_dict: list[dict] = []
        for k, v in data.items():
            if isinstance(v, dict):
                h = limpiar_hash(v.get("hash") or v.get("url") or v.get("acestream") or k)
                if h:
                    salida_dict.append({
                        "title": v.get("title") or v.get("name") or h,
                        "hash": h,
                        "group": v.get("group") or v.get("categoria") or GRUPO_POR_DEFECTO,
                        "logo": v.get("logo") or v.get("image") or "",
                        "tvg_id": v.get("tvg_id") or "",
                    })
        if salida_dict:
            return salida_dict
    return []


def extraer_desde_html(html: str) -> list[dict]:
    for m in re.finditer(r"(?:const|let|var)\s+\w+\s*=\s*(\[\s*\{.*?\}\s*\])\s*;", html, re.DOTALL):
        try:
            raw_lista = json.loads(m.group(1))
            canales = extraer_desde_json_obj(raw_lista)
            if canales:
                return canales
        except Exception:
            continue

    pares = re.findall(r'href=["\']acestream://([a-fA-F0-9]{40})["\'][^>]*>([^<]+)<', html, re.IGNORECASE)
    if pares:
        vistos = set()
        canales_a: list[dict] = []
        for h, nombre in pares:
            h_low = h.lower()
            if h_low in vistos:
                continue
            vistos.add(h_low)
            canales_a.append({"title": nombre.strip() or h_low, "hash": h_low, "group": GRUPO_POR_DEFECTO})
        return canales_a

    hashes = re.findall(r"\b([a-fA-F0-9]{40})\b", html)
    if hashes:
        vistos = set()
        canales_raw: list[dict] = []
        for idx, h in enumerate(hashes, start=1):
            h_low = h.lower()
            if h_low in vistos:
                continue
            vistos.add(h_low)
            canales_raw.append({"title": f"Canal {idx}", "hash": h_low, "group": GRUPO_POR_DEFECTO})
        return canales_raw

    return []


def parsear_m3u_texto(texto: str) -> list[dict]:
    canales: list[dict] = []
    lineas = [l.strip() for l in texto.splitlines() if l.strip()]
    titulo_actual = ""
    grupo_actual = GRUPO_POR_DEFECTO
    logo_actual = ""
    tvg_id_actual = ""

    for linea in lineas:
        if linea.startswith("#EXTINF:"):
            m_grupo = re.search(r'group-title="([^"]*)"', linea)
            m_logo = re.search(r'tvg-logo="([^"]*)"', linea)
            m_id = re.search(r'tvg-id="([^"]*)"', linea)
            grupo_actual = m_grupo.group(1).strip() if m_grupo and m_grupo.group(1).strip() else GRUPO_POR_DEFECTO
            logo_actual = m_logo.group(1).strip() if m_logo else ""
            tvg_id_actual = m_id.group(1).strip() if m_id else ""
            titulo_actual = linea.split(",", 1)[1].strip() if "," in linea else "Canal"
        elif linea.startswith("acestream://"):
            h = limpiar_hash(linea)
            if h:
                canales.append({
                    "title": titulo_actual or h,
                    "hash": h,
                    "group": grupo_actual,
                    "logo": logo_actual,
                    "tvg_id": tvg_id_actual,
                })
            titulo_actual = ""
    return canales


def _respuesta_tiene_canales(texto: str) -> bool:
    return (
        "const links" in texto
        or "#EXTM3U" in texto
        or "#EXTINF:" in texto
        or "acestream://" in texto
        or bool(re.search(r"\b[a-fA-F0-9]{40}\b", texto))
    )


def intentar_saltar_banner(opener: urllib.request.OpenerDirector, url_base: str, html: str) -> str:
    if _respuesta_tiene_canales(html):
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
                if _respuesta_tiene_canales(respuesta):
                    return respuesta
        except Exception:
            continue

    campos = (
        "pass", "password", "clave", "codigo", "answer", "text", "frase",
        "banner", "terms", "terminos", "consent", "accept", "input",
    )
    for campo in campos:
        for metodo in ("POST", "GET"):
            try:
                headers = dict(CABECERAS, Referer=url_base, Origin=url_base)
                if metodo == "GET":
                    sep = "&" if "?" in url_base else "?"
                    q = urllib.parse.urlencode({campo: CLAVE_BANNER})
                    req = urllib.request.Request(f"{url_base}{sep}{q}", headers=headers)
                else:
                    datos = urllib.parse.urlencode({campo: CLAVE_BANNER}).encode("utf-8")
                    req = urllib.request.Request(url_base, data=datos, headers=headers)
                with opener.open(req, timeout=30) as resp:
                    respuesta = resp.read().decode("utf-8", errors="replace")
                    if _respuesta_tiene_canales(respuesta):
                        return respuesta
            except Exception:
                continue

    return html


def buscar_endpoints_en_html(opener: urllib.request.OpenerDirector, url_base: str, html: str) -> list[dict]:
    rutas = set(re.findall(r'["\']([^"\']+\.(?:json|m3u8?|w3u|txt)(?:\?[^"\']*)?)["\']', html, re.IGNORECASE))
    rutas.update(re.findall(r'fetch\(\s*["\']([^"\']+)["\']', html, re.IGNORECASE))

    parsed_base = urllib.parse.urlparse(url_base)
    qs = urllib.parse.parse_qs(parsed_base.query)
    code = qs.get("code", [None])[0]
    if code:
        rutas.update({
            f"/api/paste?code={code}",
            f"/paste?code={code}",
            f"/{code}.json",
            f"/{code}.txt",
        })

    for ruta in rutas:
        url_candidata = urllib.parse.urljoin(url_base, ruta)
        try:
            req = urllib.request.Request(url_candidata, headers=dict(CABECERAS, Referer=url_base))
            with opener.open(req, timeout=15) as resp:
                cuerpo = resp.read().decode("utf-8", errors="replace").lstrip()
            if cuerpo.startswith("#EXTM3U") or "#EXTINF:" in cuerpo:
                c = parsear_m3u_texto(cuerpo)
                if c:
                    print(f"Canales encontrados en sub-ruta M3U: {url_candidata}")
                    return c
            if cuerpo.startswith("{") or cuerpo.startswith("["):
                c = extraer_desde_json_obj(json.loads(cuerpo))
                if c:
                    print(f"Canales encontrados en sub-ruta JSON: {url_candidata}")
                    return c
        except Exception:
            continue
    return []


def extraer_canales(opener: urllib.request.OpenerDirector, url: str, contenido: str) -> list[dict]:
    limpio = contenido.lstrip()

    if limpio.startswith("#EXTM3U") or "#EXTINF:" in limpio:
        canales_m3u = parsear_m3u_texto(limpio)
        if canales_m3u:
            return canales_m3u

    if limpio.startswith("{") or limpio.startswith("["):
        canales_json = extraer_desde_json_obj(json.loads(limpio))
        if canales_json:
            return canales_json

    html_final = intentar_saltar_banner(opener, url, contenido)
    if "#EXTM3U" in html_final or "#EXTINF:" in html_final:
        canales_m3u = parsear_m3u_texto(html_final)
        if canales_m3u:
            return canales_m3u

    canales_html = extraer_desde_html(html_final)
    if canales_html:
        return canales_html

    canales_sub = buscar_endpoints_en_html(opener, url, html_final)
    if canales_sub:
        return canales_sub

    print("=== DIAGNÓSTICO HTML RECIBIDO (primeros 2000 caracteres) ===")
    print(html_final[:2000])
    print("===========================================================")
    raise ValueError("No se encontraron canales válidos en el origen.")


def construir_m3u(canales: list[dict]) -> list[str]:
    canales_ordenados = sorted(canales, key=prioridad_canal)
    lineas: list[str] = ["#EXTM3U"]
    vistos: set[str] = set()

    for item in canales_ordenados:
        titulo = str(item.get("title") or item.get("name") or "").strip()
        tvg_id = str(item.get("tvg_id") or "").strip()
        logo = str(item.get("logo") or "").strip()
        grupo = normalizar_grupo(
            item.get("group") or item.get("group-title") or item.get("group_title") or ""
        )

        raw_hash = str(item.get("hash") or item.get("url") or "").strip()
        hash_limpio = limpiar_hash(raw_hash)
        if not hash_limpio or hash_limpio in vistos:
            continue
        vistos.add(hash_limpio)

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
                h = limpiar_hash(url)
                titulo = linea.split(",", 1)[1].strip() if "," in linea else h
                canales[h] = (titulo, linea)
    return canales


def archivar_lista_anterior(archivo_salida: Path, marca_tiempo: str) -> Path | None:
    if not archivo_salida.exists():
        return None
    subcarpeta = CARPETA_ANTIGUAS / RANURA
    subcarpeta.mkdir(parents=True, exist_ok=True)
    destino_backup = subcarpeta / f"{RANURA}_{marca_tiempo}"
    contador = 1
    while destino_backup.exists():
        destino_backup = subcarpeta / f"{RANURA}_{marca_tiempo}_{contador}"
        contador += 1
    archivo_salida.rename(destino_backup)
    print(f"Lista anterior movida a '{destino_backup.relative_to(BASE_DIR)}'.")
    return destino_backup


def registrar_cambios(backup_rel: str, texto_anterior: str, texto_nuevo: str) -> None:
    antes = parsear_canales_m3u(texto_anterior)
    ahora = parsear_canales_m3u(texto_nuevo)

    anadidos = [h for h in ahora if h not in antes]
    eliminados = [h for h in antes if h not in ahora]
    modificados = [h for h in ahora if h in antes and ahora[h][1] != antes[h][1]]

    if not anadidos and not eliminados and not modificados:
        return

    fecha_legible = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entrada = [
        f"## {fecha_legible} — Lista `118` / AUTOMATICO 06 (Backup: `{backup_rel}`)",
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

    cabecera = "# Log de cambios de la lista 118 (AUTOMATICO 06)\n\n"
    contenido_previo = CHANGELOG_FILE.read_text(encoding="utf-8") if CHANGELOG_FILE.exists() else cabecera
    if contenido_previo.startswith(cabecera):
        resto = contenido_previo[len(cabecera):]
        CHANGELOG_FILE.write_text(cabecera + bloque_nuevo + resto, encoding="utf-8")
    else:
        CHANGELOG_FILE.write_text(bloque_nuevo + contenido_previo, encoding="utf-8")


def _parsear_fecha_backup(nombre_archivo: str, ranura: str) -> datetime | None:
    sin_prefijo = nombre_archivo[len(ranura) + 1 :] if nombre_archivo.startswith(f"{ranura}_") else nombre_archivo
    m = re.match(r"^(\d{4})-?(\d{2})-?(\d{2})[_-](\d{2})-?(\d{2})(?:-?(\d{2}))?", sin_prefijo)
    if not m:
        return None
    anio, mes, dia, hora, minuto = int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4)), int(m.group(5))
    segundo = int(m.group(6)) if m.group(6) else 0
    try:
        return datetime(anio, mes, dia, hora, minuto, segundo)
    except ValueError:
        return None


def _construir_subgrupos_antiguas(ranura: str, ahora: datetime) -> list[dict]:
    subcarpeta = CARPETA_ANTIGUAS / ranura
    if not subcarpeta.exists():
        return []

    entradas: list[tuple[datetime, str, str]] = []
    for ruta in subcarpeta.iterdir():
        if not ruta.is_file():
            continue
        dt = _parsear_fecha_backup(ruta.name, ranura)
        if dt is None:
            continue
        dias = max(0, (ahora.date() - dt.date()).days)
        etiqueta_dias = "hoy" if dias == 0 else ("hace 1 día" if dias == 1 else f"hace {dias} días")
        titulo = f"{ranura} · {dt.strftime('%Y-%m-%d %H:%M')} ({etiqueta_dias})"
        url_raw = f"{RAW_BASE_REPO}/antiguas/{ranura}/{urllib.parse.quote(ruta.name)}"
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

            if nombre_sub == "AUTOMATICO 06":
                sub["url"] = f"{RAW_BASE_REPO}/118"
                sub["import"] = True

            elif nombre_sub == "Antiguas 06":
                subgrupos = _construir_subgrupos_antiguas(RANURA, ahora)
                if subgrupos:
                    sub.pop("url", None)
                    sub.pop("import", None)
                    sub["groups"] = subgrupos
                else:
                    sub.pop("groups", None)
                    sub["url"] = ""
                    sub["import"] = True

    ARCHIVO_000.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("Archivo '000' actualizado (AUTOMATICO 06 -> 118 y Antiguas 06).")


def main() -> None:
    opener = crear_opener()
    req = urllib.request.Request(URL_ORIGEN, headers=CABECERAS)
    with opener.open(req, timeout=30) as resp:
        texto = resp.read().decode("utf-8", errors="replace")

    canales = extraer_canales(opener, URL_ORIGEN, texto)
    print(f"OK ({len(canales)} canales) desde: {URL_ORIGEN}")

    lineas = construir_m3u(canales)
    if len(lineas) <= 1:
        raise RuntimeError("No se generaron canales válidos.")

    nuevo_contenido = "\n".join(lineas) + "\n"
    marca_tiempo = datetime.now().strftime("%Y-%m-%d_%H-%M")

    if ARCHIVO_SALIDA.exists():
        contenido_anterior = ARCHIVO_SALIDA.read_text(encoding="utf-8", errors="replace")
        if contenido_anterior == nuevo_contenido:
            print("La lista '118' no ha cambiado. No se archiva.")
        else:
            backup = archivar_lista_anterior(ARCHIVO_SALIDA, marca_tiempo)
            ARCHIVO_SALIDA.write_text(nuevo_contenido, encoding="utf-8")
            if backup is not None:
                registrar_cambios(str(backup.relative_to(BASE_DIR)), contenido_anterior, nuevo_contenido)
    else:
        ARCHIVO_SALIDA.write_text(nuevo_contenido, encoding="utf-8")

    actualizar_000_json()
    print(f"Guardada lista en '118' ({(len(lineas) - 1) // 2} canales).")


if __name__ == "__main__":
    main()
