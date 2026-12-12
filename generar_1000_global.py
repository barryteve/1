from pathlib import Path
from datetime import datetime
import urllib.parse
import json
import re
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).resolve().parent
ARCHIVO_1000 = BASE_DIR / "1000"
ARCHIVO_UNIFICADA = BASE_DIR / "1000_UNIFICADA"
CARPETA_ANTIGUAS_INDEX = BASE_DIR / "antiguas" / "1000"
CARPETA_ANTIGUAS_UNIFICADA = BASE_DIR / "antiguas" / "1000_UNIFICADA"
CHANGELOG_FILE = BASE_DIR / "CHANGELOG_1000.md"
GRUPO_POR_DEFECTO = "GENERAL"

IMAGEN_ANTIGUA = "https://www.softzone.es/app/uploads-softzone.es/2020/07/ace-stream.jpg"
RAW_BASE_REPO = "https://raw.githubusercontent.com/barryteve/1/main"
BASE_MYLINKPASTE = "https://mylinkpaste.pages.gay/?code="

LISTAS_CONFIG = [
    {"id": "1001", "nombre": "Elcano", "code": "681fc74c1833d17ffd9a9c59"},
    {"id": "1002", "nombre": "Mamandurrias", "code": "682cb7103451b27a40bc9aa2"},
    {"id": "1003", "nombre": "Shickat", "code": "68769ab93451b27a40bc9f6b"},
    {"id": "1004", "nombre": "Ordóñez", "code": "694a9cd6d05ee80b5cd7eb19"},
    {"id": "1005", "nombre": "Nanostreams", "code": "68a975d43451b27a40bca0b3"},
    {"id": "1006", "nombre": "Euphorbia", "code": "6983264cd05ee80b5cd83776"},
    {"id": "1008", "nombre": "Matteo", "code": "68b1dfe33451b27a40bca11d"},
    {"id": "1009", "nombre": "LucasTokyo Unificado", "code": "695d5309d05ee80b5cd7efad"},
    {"id": "1010", "nombre": "Euphorbia Champion", "code": "6a9fd362fa2693a3a8f5dcfd"},
    {"id": "1011", "nombre": "Euphorbia F1", "code": "6aa3c781fa2693a3a8f5de17"},
    {"id": "1012", "nombre": "Euphorbia MotoGP", "code": "6aa3b0eefa2693a3a8f5de10"},
]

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
    for info_el in grupo_div.select(":scope > .channel-list > .info-item"):
        candidato = (
            info_el.get("title")
            or info_el.get_text(" ", strip=True)
            or ""
        ).strip()
        if re.search(r"[A-Za-zÀ-ÿ0-9]", candidato) and not _es_texto_fecha_o_estado(candidato):
            return candidato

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

        for item_el in grupo_div.find_all(class_="channel-item"):
            if item_el.find_parent(class_="category-group") is not grupo_div:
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

        for sub_grupo in grupo_div.find_all(class_="category-group"):
            if sub_grupo.find_parent(class_="category-group") is grupo_div:
                procesar_grupo(sub_grupo, grupo_actual)

    grupos_raiz = [
        g for g in soup.find_all(class_="category-group")
        if g.find_parent(class_="category-group") is None
    ]
    for raiz in grupos_raiz:
        procesar_grupo(raiz, GRUPO_POR_DEFECTO)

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


def obtener_canales_codigo(page, codigo: str) -> list[dict]:
    url = f"{BASE_MYLINKPASTE}{codigo}"
    canales_red: list[dict] = []

    def al_recibir_respuesta(resp):
        try:
            ct = (resp.headers.get("content-type") or "").lower()
            if "json" in ct or "text" in ct:
                cuerpo = resp.text()
                if "acestream://" in cuerpo or re.search(r"\b[a-fA-F0-9]{40}\b", cuerpo):
                    parsed = json.loads(cuerpo)
                    extraidos = _extraer_desde_estructura_json(parsed, GRUPO_POR_DEFECTO)
                    if extraidos:
                        canales_red.clear()
                        canales_red.extend(extraidos)
        except Exception:
            pass

    page.on("response", al_recibir_respuesta)
    try:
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
        return extraer_canales_dom(html) or canales_red
    finally:
        page.remove_listener("response", al_recibir_respuesta)


def construir_m3u(canales: list[dict]) -> list[str]:
    canales_ordenados = sorted(canales, key=prioridad_canal)
    lineas: list[str] = ["#EXTM3U"]
    vistos_hash: set[str] = set()
    for item in canales_ordenados:
        titulo = str(item.get("title") or item.get("name") or "").strip()
        tvg_id = str(item.get("tvg_id") or "").strip()
        logo = str(item.get("logo") or "").strip()
        grupo = str(item.get("group") or GRUPO_POR_DEFECTO).strip() or GRUPO_POR_DEFECTO
        h = limpiar_hash(item.get("hash") or item.get("url") or "")
        if not h or h in vistos_hash:
            continue
        vistos_hash.add(h)

        lineas.append(
            f'#EXTINF:-1 tvg-id="{tvg_id}" '
            f'tvg-name="{titulo}" '
            f'tvg-logo="{logo}" '
            f'group-title="{grupo}",{titulo}'
        )
        lineas.append(f"acestream://{h}")
    return lineas


def guardar_lista_individual(ruta_lista: Path, canales: list[dict]) -> None:
    lineas = construir_m3u(canales)
    if len(lineas) > 1:
        ruta_lista.write_text("\n".join(lineas) + "\n", encoding="utf-8")


def archivar_archivo_anterior(archivo_salida: Path, carpeta_destino: Path, prefijo: str, marca_tiempo: str) -> Path | None:
    if not archivo_salida.exists():
        return None
    carpeta_destino.mkdir(parents=True, exist_ok=True)
    destino_backup = carpeta_destino / f"{prefijo}_{marca_tiempo}"
    contador = 1
    while destino_backup.exists():
        destino_backup = carpeta_destino / f"{prefijo}_{marca_tiempo}_{contador}"
        contador += 1
    archivo_salida.rename(destino_backup)
    print(f"Archivo anterior movido a '{destino_backup.relative_to(BASE_DIR)}'.")
    return destino_backup


def _parsear_fecha_backup(nombre_archivo: str, prefijo: str) -> datetime | None:
    marca = f"{prefijo}_"
    sin_prefijo = nombre_archivo[len(marca):] if nombre_archivo.startswith(marca) else nombre_archivo
    m = re.match(r"^(\d{4})-?(\d{2})-?(\d{2})[_-](\d{2})-?(\d{2})(?:-?(\d{2}))?", sin_prefijo)
    if not m:
        return None
    anio, mes, dia, hora, minuto = int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4)), int(m.group(5))
    segundo = int(m.group(6)) if m.group(6) else 0
    try:
        return datetime(anio, mes, dia, hora, minuto, segundo)
    except ValueError:
        return None


def _construir_subgrupos_antiguas(carpeta: Path, prefijo: str, ruta_web_rel: str, ahora: datetime) -> list[dict]:
    if not carpeta.exists():
        return []

    entradas: list[tuple[datetime, str, str]] = []
    for ruta in carpeta.iterdir():
        if not ruta.is_file():
            continue
        dt = _parsear_fecha_backup(ruta.name, prefijo)
        if dt is None:
            continue
        dias = max(0, (ahora.date() - dt.date()).days)
        etiqueta_dias = "hoy" if dias == 0 else ("hace 1 día" if dias == 1 else f"hace {dias} días")
        titulo = f"{prefijo} · {dt.strftime('%Y-%m-%d %H:%M')} ({etiqueta_dias})"
        url_raw = f"{RAW_BASE_REPO}/{ruta_web_rel}/{urllib.parse.quote(ruta.name)}"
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


def construir_json_1000(ahora: datetime) -> dict:
    subgrupos_antiguas_unificada = _construir_subgrupos_antiguas(
        CARPETA_ANTIGUAS_UNIFICADA, "1000_UNIFICADA", "antiguas/1000_UNIFICADA", ahora
    )
    subgrupos_antiguas_index = _construir_subgrupos_antiguas(
        CARPETA_ANTIGUAS_INDEX, "1000", "antiguas/1000", ahora
    )

    item_antiguas_unificada: dict = {
        "name": "Antiguas Unificada Global",
        "image": IMAGEN_ANTIGUA,
    }
    if subgrupos_antiguas_unificada:
        item_antiguas_unificada["groups"] = subgrupos_antiguas_unificada
    else:
        item_antiguas_unificada["url"] = ""
        item_antiguas_unificada["import"] = True

    # Lista unificada colocada al principio
    groups = [
        {
            "name": "1000 Unificada Global (11 Listas)",
            "image": IMAGEN_ANTIGUA,
            "groups": [
                {
                    "name": "Lista Unificada Global",
                    "image": IMAGEN_ANTIGUA,
                    "url": f"{RAW_BASE_REPO}/1000_UNIFICADA",
                    "import": True,
                },
                item_antiguas_unificada,
            ],
        }
    ]

    for cfg in LISTAS_CONFIG:
        lid = cfg["id"]
        nombre = cfg["nombre"]
        groups.append({
            "name": f"{lid} {nombre}",
            "image": IMAGEN_ANTIGUA,
            "groups": [
                {
                    "name": f"Lista {lid} ({nombre})",
                    "image": IMAGEN_ANTIGUA,
                    "url": f"{RAW_BASE_REPO}/{lid}",
                    "import": True,
                },
                {
                    "name": f"Antiguas {lid}",
                    "image": IMAGEN_ANTIGUA,
                    "url": "",
                    "import": True,
                },
            ],
        })

    if subgrupos_antiguas_index:
        groups.append({
            "name": "Antiguas 1000",
            "image": IMAGEN_ANTIGUA,
            "groups": subgrupos_antiguas_index,
        })

    return {
        "name": "1000 · Mylinkpaste Index",
        "author": f"Actualizada {ahora.strftime('%d/%m/%y')}",
        "image": IMAGEN_ANTIGUA,
        "groups": groups,
    }


def main() -> None:
    canales_globales: list[dict] = []
    resumen_listas: list[str] = []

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

        for cfg in LISTAS_CONFIG:
            lid = cfg["id"]
            nombre = cfg["nombre"]
            codigo = cfg["code"]
            canales_lista = obtener_canales_codigo(page, codigo)
            print(f"[{lid} {nombre}] -> {len(canales_lista)} canales")
            resumen_listas.append(f"- **{lid} {nombre}** (`{codigo}`): **{len(canales_lista)}** canales")
            if canales_lista:
                guardar_lista_individual(BASE_DIR / lid, canales_lista)
                canales_globales.extend(canales_lista)

        browser.close()

    if not canales_globales:
        raise ValueError("No se encontraron canales válidos en ninguna de las listas configuradas.")

    ahora = datetime.now()
    marca_tiempo = ahora.strftime("%Y-%m-%d_%H-%M")

    # 1) Guardar lista unificada global deduplicada (1000_UNIFICADA)
    lineas_unificadas = construir_m3u(canales_globales)
    contenido_unificado = "\n".join(lineas_unificadas) + "\n"
    total_unificados = (len(lineas_unificadas) - 1) // 2

    if ARCHIVO_UNIFICADA.exists():
        anterior_unificada = ARCHIVO_UNIFICADA.read_text(encoding="utf-8", errors="replace")
        if anterior_unificada != contenido_unificado:
            archivar_archivo_anterior(ARCHIVO_UNIFICADA, CARPETA_ANTIGUAS_UNIFICADA, "1000_UNIFICADA", marca_tiempo)
            ARCHIVO_UNIFICADA.write_text(contenido_unificado, encoding="utf-8")
    else:
        ARCHIVO_UNIFICADA.write_text(contenido_unificado, encoding="utf-8")

    # 2) Guardar índice 1000 con la unificada al principio
    nuevo_json = json.dumps(construir_json_1000(ahora), indent=2, ensure_ascii=False) + "\n"
    if ARCHIVO_1000.exists():
        anterior_json = ARCHIVO_1000.read_text(encoding="utf-8", errors="replace")
        if anterior_json != nuevo_json:
            archivar_archivo_anterior(ARCHIVO_1000, CARPETA_ANTIGUAS_INDEX, "1000", marca_tiempo)
            ARCHIVO_1000.write_text(nuevo_json, encoding="utf-8")
    else:
        ARCHIVO_1000.write_text(nuevo_json, encoding="utf-8")

    fecha_legible = ahora.strftime("%Y-%m-%d %H:%M:%S")
    entrada_log = [
        f"## {fecha_legible} — Actualización global Index `1000`",
        f"- Canales únicos en `1000_UNIFICADA`: **{total_unificados}** (de {len(canales_globales)} totales)",
        *resumen_listas,
        "",
    ]
    CHANGELOG_FILE.write_text("\n".join(entrada_log) + "\n", encoding="utf-8")
    print(f"Index '1000' y '1000_UNIFICADA' ({total_unificados} canales únicos) actualizados correctamente.")


if __name__ == "__main__":
    main()
