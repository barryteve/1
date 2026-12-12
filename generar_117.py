from pathlib import Path
from datetime import datetime
import urllib.parse
import json
import re
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

URL_ORIGEN = "https://mylinkpaste.pages.gay/?code=681fc74c1833d17ffd9a9c59"
CLAVE_BANNER = "Acepto y entiendo los términos."

BASE_DIR = Path(__file__).resolve().parent
RANURA = "05"
ARCHIVO_SALIDA = BASE_DIR / "117"
CARPETA_ANTIGUAS = BASE_DIR / "antiguas"
CHANGELOG_FILE = BASE_DIR / "CHANGELOG_117.md"
ARCHIVO_000 = BASE_DIR / "000"
GRUPO_POR_DEFECTO = "LA_LIGA"

IMAGEN_ANTIGUA = "https://www.softzone.es/app/uploads-softzone.es/2020/07/ace-stream.jpg"
RAW_BASE_REPO = "https://raw.githubusercontent.com/barryteve/1/main"

PAISES_EUROPA = {
    "AL", "AD", "AT", "BE", "BA", "BG", "HR", "CY", "CZ", "DK", "EE", "FI",
    "FR", "DE", "GR", "HU", "IS", "IE", "IT", "XK", "LV", "LI", "LT", "LU",
    "MT", "MD", "MC", "ME", "NL", "MK", "NO", "PL", "PT", "RO", "SM", "RS",
    "SK", "SI", "SE", "CH", "UA", "GB", "UK", "VA",
}


def obtener_codigo_url(url: str) -> str:
    parsed = urllib.parse.urlparse(url)
    qs = urllib.parse.parse_qs(parsed.query)
    return (qs.get("code", [""])[0] or "").strip()


def limpiar_hash(valor: str) -> str:
    s = str(valor or "").strip()
    if s.lower().startswith("acestream://"):
        s = s[len("acestream://"):].strip()
    m = re.search(r"\b([a-fA-F0-9]{40})\b", s)
    return m.group(1).lower() if m else ""


def limpiar_titulo(titulo: str) -> str:
    t = re.sub(r"\s*\*+\s*$", "", str(titulo or "").strip())
    return re.sub(r"\s+", " ", t).strip()


def normalizar_grupo(grupo: str) -> str:
    limpio = re.sub(r"[^\w\s-]", "", str(grupo or ""), flags=re.UNICODE)
    limpio = re.sub(r"\s+", " ", limpio).strip()
    if not limpio:
        return GRUPO_POR_DEFECTO
    return limpio.upper().replace(" ", "_")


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


def _extraer_desde_estructura_json(obj, grupo_actual: str = GRUPO_POR_DEFECTO) -> list[dict]:
    canales: list[dict] = []
    if isinstance(obj, list):
        for elem in obj:
            if isinstance(elem, dict):
                nombre_cat = str(
                    elem.get("category") or elem.get("categoria") or elem.get("group") or grupo_actual
                ).strip()
                if isinstance(elem.get("channels"), list):
                    canales.extend(_extraer_desde_estructura_json(elem["channels"], nombre_cat))
                elif isinstance(elem.get("items"), list):
                    canales.extend(_extraer_desde_estructura_json(elem["items"], nombre_cat))
                else:
                    h = limpiar_hash(
                        elem.get("url") or elem.get("hash") or elem.get("acestream") or elem.get("link") or ""
                    )
                    if h:
                        titulo = limpiar_titulo(
                            elem.get("name") or elem.get("title") or elem.get("canal") or h
                        ) or h
                        canales.append({
                            "title": titulo,
                            "hash": h,
                            "group": normalizar_grupo(nombre_cat),
                            "logo": str(elem.get("logo") or elem.get("image") or ""),
                            "tvg_id": str(elem.get("tvg_id") or ""),
                        })
    elif isinstance(obj, dict):
        for clave, valor in obj.items():
            if isinstance(valor, list):
                cat_hint = (
                    clave
                    if clave.lower() not in ("data", "result", "results", "paste", "versions", "items", "channels", "groups")
                    else grupo_actual
                )
                canales.extend(_extraer_desde_estructura_json(valor, cat_hint))
            elif isinstance(valor, dict):
                canales.extend(_extraer_desde_estructura_json(valor, grupo_actual))
    return canales


def obtener_datos_pagina(url: str) -> tuple[str, str, list[dict]]:
    codigo = obtener_codigo_url(url)
    canales_red: list[dict] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=[
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--disable-blink-features=AutomationControlled",
            ],
        )
        context = browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            ),
            locale="es-ES",
        )
        context.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        page = context.new_page()

        def al_recibir_respuesta(resp):
            try:
                ct = (resp.headers.get("content-type") or "").lower()
                if "json" in ct or "text" in ct:
                    cuerpo = resp.text()
                    if "acestream://" in cuerpo or re.search(r"\b[a-fA-F0-9]{40}\b", cuerpo):
                        parsed = json.loads(cuerpo)
                        extraidos = _extraer_desde_estructura_json(parsed)
                        if extraidos:
                            canales_red.clear()
                            canales_red.extend(extraidos)
            except Exception:
                pass

        page.on("response", al_recibir_respuesta)
        page.goto(url, wait_until="domcontentloaded", timeout=45000)

        try:
            page.wait_for_load_state("networkidle", timeout=20000)
        except Exception:
            pass

        try:
            cuerpo_actual = page.locator("body").inner_text(timeout=3000)
        except Exception:
            cuerpo_actual = ""

        if codigo and (page.locator(".channel-item").count() == 0 or "Código no encontrado" in cuerpo_actual):
            try:
                inp = page.locator("input[type='text']").first
                if inp.is_visible(timeout=2000):
                    inp.fill(codigo)
                    btn = page.locator("button:has-text('Ver Contenido'), button[type='submit'], button").first
                    if btn.is_visible(timeout=2000):
                        btn.click()
                        page.wait_for_timeout(2000)
            except Exception:
                pass

        for _ in range(10):
            if page.locator(".channel-item").count() > 0 or canales_red:
                break
            page.wait_for_timeout(1000)

        html = page.content()
        try:
            texto_visible = page.locator("body").inner_text(timeout=5000)
        except Exception:
            texto_visible = ""
        browser.close()
        return html, texto_visible, canales_red


def _es_texto_fecha_o_estado(texto: str) -> bool:
    t = re.sub(r"[^\w\s:/.-]", "", str(texto or ""), flags=re.UNICODE).strip().upper()
    if not t:
        return True
    if re.search(r"\bACTUALIZADO\b", t) or re.search(r"\bUTC\b", t) or re.search(r"\bGMT\b", t):
        return True
    if re.fullmatch(r"[\d\s:/.-]+", t):
        return True
    return False


def _obtener_nombre_categoria_de_grupo(grupo_div) -> str:
    # 1) Si existe .channel-list con un .info-item directo (hijo directo o inmediato) que no sea fecha/estado,
    #    ese es el título real de la categoría (ej. BALONCESTO, DAZN) en estructuras anidadas de Mylinkpaste.
    for info_el in grupo_div.select(":scope > .channel-list > .info-item"):
        candidato = (
            info_el.get("title")
            or info_el.get_text(" ", strip=True)
            or ""
        ).strip()
        if re.search(r"[A-Za-zÀ-ÿ0-9]", candidato) and not _es_texto_fecha_o_estado(candidato):
            return candidato

    # 2) Revisar .category-header > .category-title solo si no es fecha/estado
    cat_title_el = grupo_div.select_one(":scope > .category-header .category-title")
    if cat_title_el:
        candidato = (
            cat_title_el.get_text(" ", strip=True)
            or cat_title_el.get("title")
            or ""
        ).strip()
        if re.search(r"[A-Za-zÀ-ÿ0-9]", candidato) and not _es_texto_fecha_o_estado(candidato):
            return candidato

    return ""


def extraer_canales_dom(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    canales: list[dict] = []
    vistos: set[str] = set()

    def procesar_grupo(grupo_div, grupo_heredado: str) -> None:
        nombre_propio = _obtener_nombre_categoria_de_grupo(grupo_div)
        grupo_actual = normalizar_grupo(nombre_propio) if nombre_propio else grupo_heredado

        # Canales directos que pertenecen a este grupo (no a un sub-.category-group anidado)
        for item_el in grupo_div.find_all(class_="channel-item"):
            grupo_cercano = item_el.find_parent(class_="category-group")
            if grupo_cercano is not grupo_div:
                continue

            clases = item_el.get("class") or []
            if "web" in clases and "acestream" not in clases:
                continue

            raw_url = (
                item_el.get("data-url")
                or item_el.get("data-acestream")
                or item_el.get("href")
                or ""
            )
            h = limpiar_hash(raw_url)
            if not h or h in vistos:
                continue

            raw_titulo = (
                item_el.get("data-name")
                or item_el.get("title")
                or item_el.get_text(" ", strip=True)
                or h
            )
            titulo = limpiar_titulo(raw_titulo) or h

            vistos.add(h)
            canales.append({
                "title": titulo,
                "hash": h,
                "group": grupo_actual,
                "logo": "",
                "tvg_id": "",
            })

        # Procesar subgrupos anidados pasando el grupo actual como respaldo
        for sub_grupo in grupo_div.find_all(class_="category-group"):
            if sub_grupo.find_parent(class_="category-group") is grupo_div:
                procesar_grupo(sub_grupo, grupo_actual)

    # Grupos de nivel superior
    grupos_raiz = [
        g for g in soup.find_all(class_="category-group")
        if g.find_parent(class_="category-group") is None
    ]
    for raiz in grupos_raiz:
        procesar_grupo(raiz, GRUPO_POR_DEFECTO)

    # Cualquier .channel-item suelto fuera de un .category-group
    for item_el in soup.find_all(class_="channel-item"):
        if item_el.find_parent(class_="category-group") is not None:
            continue
        clases = item_el.get("class") or []
        if "web" in clases and "acestream" not in clases:
            continue
        raw_url = item_el.get("data-url") or item_el.get("href") or ""
        h = limpiar_hash(raw_url)
        if not h or h in vistos:
            continue
        raw_titulo = item_el.get("data-name") or item_el.get("title") or h
        titulo = limpiar_titulo(raw_titulo) or h
        vistos.add(h)
        canales.append({
            "title": titulo,
            "hash": h,
            "group": GRUPO_POR_DEFECTO,
            "logo": "",
            "tvg_id": "",
        })

    return canales


def construir_m3u(canales: list[dict]) -> list[str]:
    canales_ordenados = sorted(canales, key=prioridad_canal)
    lineas: list[str] = ["#EXTM3U"]
    for item in canales_ordenados:
        titulo = str(item.get("title") or item.get("name") or "").strip()
        tvg_id = str(item.get("tvg_id") or "").strip()
        logo = str(item.get("logo") or "").strip()
        grupo = str(item.get("group") or GRUPO_POR_DEFECTO).strip() or GRUPO_POR_DEFECTO
        h = limpiar_hash(item.get("hash") or item.get("url") or "")
        if not h:
            continue

        lineas.append(
            f'#EXTINF:-1 tvg-id="{tvg_id}" '
            f'tvg-name="{titulo}" '
            f'tvg-logo="{logo}" '
            f'group-title="{grupo}",{titulo}'
        )
        lineas.append(f"acestream://{h}")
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
        f"## {fecha_legible} — Lista `117` / AUTOMATICO 05 (Backup: `{backup_rel}`)",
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

    cabecera = "# Log de cambios de la lista 117 (AUTOMATICO 05)\n\n"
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

            if nombre_sub == "AUTOMATICO 05":
                sub["url"] = f"{RAW_BASE_REPO}/117"
                sub["import"] = True

            elif nombre_sub == "Antiguas 05":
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
    print("Archivo '000' actualizado (AUTOMATICO 05 -> 117 y Antiguas 05).")


def main() -> None:
    html, texto_visible, canales_red = obtener_datos_pagina(URL_ORIGEN)
    canales = extraer_canales_dom(html) or canales_red
    if not canales:
        print("=== DIAGNÓSTICO DOM RENDERIZADO ===")
        print(f"Longitud HTML: {len(html)}")
        print("Texto visible (primeros 1000 chars):")
        print(texto_visible[:1000])
        print("==================================")
        raise ValueError("No se encontraron canales válidos en el DOM renderizado.")

    print(f"OK ({len(canales)} canales) desde: {URL_ORIGEN}")

    lineas = construir_m3u(canales)
    if len(lineas) <= 1:
        raise RuntimeError("No se generaron canales válidos.")

    nuevo_contenido = "\n".join(lineas) + "\n"
    marca_tiempo = datetime.now().strftime("%Y-%m-%d_%H-%M")

    if ARCHIVO_SALIDA.exists():
        contenido_anterior = ARCHIVO_SALIDA.read_text(encoding="utf-8", errors="replace")
        if contenido_anterior == nuevo_contenido:
            print("La lista '117' no ha cambiado. No se archiva.")
        else:
            backup = archivar_lista_anterior(ARCHIVO_SALIDA, marca_tiempo)
            ARCHIVO_SALIDA.write_text(nuevo_contenido, encoding="utf-8")
            if backup is not None:
                registrar_cambios(str(backup.relative_to(BASE_DIR)), contenido_anterior, nuevo_contenido)
    else:
        ARCHIVO_SALIDA.write_text(nuevo_contenido, encoding="utf-8")

    actualizar_000_json()
    print(f"Guardada lista en '117' ({(len(lineas) - 1) // 2} canales).")


if __name__ == "__main__":
    main()
