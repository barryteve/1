import datetime
import json
import os
import re
import unicodedata
from pathlib import Path
from patchright.sync_api import sync_playwright

BASE_DIR = Path(__file__).resolve().parent

# Rutas alineadas con tu árbol en listas/
CARPETA_LISTAS = BASE_DIR / "listas"
CARPETA_VIGENTES = CARPETA_LISTAS / "vigentes"
CARPETA_SNAPSHOTS_JSON = CARPETA_LISTAS / "snapshots" / "json"
CARPETA_SNAPSHOTS_M3U = CARPETA_LISTAS / "snapshots" / "m3u"

ARCHIVO_LOGOS = BASE_DIR / "logos.json"
ARCHIVO_CHANGELOG = BASE_DIR / "CHANGELOG_2000.md"

GRUPO_POR_DEFECTO = "GENERAL"
BASE_MYLINKPASTE = "https://test.bytokyo.dpdns.org"

LISTAS_CONFIG = [
    {"id": "2001", "nombre": "Elcano", "carpeta": "2001_Elcano", "code": "681fc74c1833d17ffd9a9c59"},
    {"id": "2002", "nombre": "Mamandurrias", "carpeta": "2002_Mamandurrias", "code": "682cb7103451b27a40bc9aa2"},
    {"id": "2003", "nombre": "Shickat", "carpeta": "2003_Shickat", "code": "68769ab93451b27a40bc9f6b"},
    {"id": "2004", "nombre": "Ordóñez", "carpeta": "2004_Ordóñez", "code": "694a9cd6d05ee80b5cd7eb19"},
    {"id": "2005", "nombre": "Nanostreams", "carpeta": "2005_Nanostreams", "code": "68a975d43451b27a40bca0b3"},
    {"id": "2006", "nombre": "Euphorbia", "carpeta": "2006_Euphorbia", "code": "6983264cd05ee80b5cd83776"},
    {"id": "2008", "nombre": "Matteo", "carpeta": "2008_Matteo", "code": "68b1dfe33451b27a40bca11d"},
    {"id": "2009", "nombre": "LucasTokyo Unificado", "carpeta": "2009_LucasTokyo_Unificado", "code": "695d5309d05ee80b5cd7efad"},
    {"id": "2010", "nombre": "Euphorbia Champion", "carpeta": "2010_Euphorbia_Champion", "code": "6a9fd362fa2693a3a8f5dcfd"},
    {"id": "2011", "nombre": "Euphorbia F1", "carpeta": "2011_Euphorbia_F1", "code": "6aa3c781fa2693a3a8f5de17"},
    {"id": "2012", "nombre": "Euphorbia MotoGP", "carpeta": "2012_Euphorbia_MotoGP", "code": "6aa3b0eefa2693a3a8f5de10"},
]

PAISES_EUROPA = {
    "AL", "AD", "AT", "BE", "BA", "BG", "HR", "CY", "CZ", "DK", "EE", "FI",
    "FR", "DE", "GR", "HU", "IS", "IE", "IT", "XK", "LV", "LI", "LT", "LU",
    "MT", "MD", "MC", "ME", "NL", "MK", "NO", "PL", "PT", "RO", "SM", "RS",
    "SK", "SI", "SE", "CH", "UA", "GB", "UK", "VA",
}

CLAVES_NOMBRE_CANAL = (
    "name", "title", "canal", "channel", "channel_name", "channelName",
    "nombre", "label", "text", "display_name", "displayName", "tvg_name", "tvg-name"
)

CLAVES_URL_HASH = (
    "url", "hash", "acestream", "acestream_id", "acestreamId",
    "link", "href", "src", "stream", "stream_url", "streamUrl", "value", "id"
)

CLAVES_CATEGORIA = (
    "category", "categoria", "group", "group_title", "group-title",
    "groupTitle", "section", "seccion", "folder", "carpeta"
)

CLAVES_SUBLISTAS = (
    "channels", "items", "streams", "links", "sublinks", "sub_links",
    "entries", "categories", "subcategories", "groups", "children", "nodes", "list"
)

CLAVES_CONTENEDOR = {
    "data", "result", "results", "paste", "content", "payload", "body",
    "versions", "items", "channels", "groups", "categories", "subcategories",
    "subcategorias", "streams", "list", "links", "sublinks", "sub_links",
    "entries", "records", "children", "nodes", "meta", "info"
}


def limpiar_hash(valor: str) -> str:
    s = str(valor or "").strip()
    if s.lower().startswith("acestream://"):
        s = s[len("acestream://"):].strip()
    m = re.search(r"\b([a-fA-F0-9]{40})\b", s)
    return m.group(1).lower() if m else ""


def _es_hash(valor: str) -> bool:
    s = str(valor or "").strip()
    if s.lower().startswith("acestream://"):
        s = s[len("acestream://"):].strip()
    return bool(re.fullmatch(r"[a-fA-F0-9]{40}", s))


def _a_texto_plano_unicode(texto: str) -> str:
    s = str(texto or "")
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    reemplazos = {
        "Δ": "A", "Λ": "A", "Γ": "R", "Ξ": "E", "Σ": "S",
        "Φ": "O", "Ψ": "PS", "Ω": "O", "Ŋ": "N", "Ѳ": "O",
        "⟆": "S", "—>": " ", "->": " ",
    }
    for k, v in reemplazos.items():
        s = s.replace(k, v)
    return s


def limpiar_emoticonos(texto: str) -> str:
    s = _a_texto_plano_unicode(texto)
    s = re.sub(r"[\u200d\ufe0e\ufe0f]", "", s)
    s = re.sub(
        r"[\U0001f1e6-\U0001f1ff\U0001f300-\U0001f9ff\U0001fa00-\U0001faff\u2600-\u27bf\u2b00-\u2bff\u25a0-\u25ff]",
        " ",
        s,
    )
    return re.sub(r"\s+", " ", s).strip()


def limpiar_nombre_estandar(texto: str) -> str:
    s = unicodedata.normalize("NFKD", str(texto or ""))
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = re.sub(r"\[[^\]]*\]|\([^)]*\)|<[^>]*>", " ", s)
    s = re.sub(
        r"\b(1080p?|720p?|FHDp?|SDp?|FHD|HD|4K|UHD|HDR|TR|Spain|TVE)\b",
        " ",
        s,
        flags=re.IGNORECASE,
    )
    s = re.sub(r"\s+", " ", s).strip()
    return s or "Canal"


def clave_match(texto: str) -> str:
    return limpiar_nombre_estandar(texto).lower()


def normalizar_grupo(grupo: str) -> str:
    limpio = limpiar_emoticonos(grupo)
    limpio = re.sub(r"[^\w\s-]", "", limpio, flags=re.UNICODE)
    limpio = re.sub(r"\s+", " ", limpio).strip()
    if not limpio:
        return GRUPO_POR_DEFECTO
    return limpio.upper().replace(" ", "_")


def _normalizar_nombre_orden(titulo: str) -> str:
    limpio = limpiar_emoticonos(str(titulo or ""))
    limpio = re.sub(r"[^\w\s+]", " ", limpio, flags=re.UNICODE)
    limpio = re.sub(r"\s+", " ", limpio).strip().lower()
    return limpio


def prioridad_canal(item: dict) -> tuple[int, str, str]:
    titulo = str(item.get("title") or item.get("canal_raw") or item.get("name") or "").strip()
    grupo = str(item.get("group") or item.get("group_title_lista") or "").strip()
    texto_busqueda = f"{titulo} {grupo}".upper()
    nombre_ord = _normalizar_nombre_orden(titulo)

    codigos = re.findall(r"\[([A-Z]{2,3})\]", texto_busqueda)
    if "ES" in codigos or "ESP" in codigos or any(
        k in texto_busqueda for k in (
            "ESPAÑA", "SPAIN", "MOVISTAR", "DAZN LALIGA", "LALIGA",
            "HYPERMOTION", "M+ ", "TDT", "RFEF", "TELEDEPORTE", "REAL MADRID TV", "ESPORT3"
        )
    ):
        return (0, nombre_ord, titulo.lower())
    if any(c in PAISES_EUROPA for c in codigos):
        return (1, nombre_ord, titulo.lower())
    if "RU" in codigos or "RUS" in codigos or re.search(r"[\u0400-\u04FF]", titulo):
        return (3, nombre_ord, titulo.lower())
    return (2, nombre_ord, titulo.lower())


def _obtener_valor_por_claves(diccionario: dict, claves: tuple[str, ...]) -> str:
    for k in claves:
        if k in diccionario and diccionario[k] is not None:
            val = str(diccionario[k]).strip()
            if val:
                return val
    mapa_lower = {str(k).lower(): v for k, v in diccionario.items()}
    for k in claves:
        kl = k.lower()
        if kl in mapa_lower and mapa_lower[kl] is not None:
            val = str(mapa_lower[kl]).strip()
            if val:
                return val
    return ""


def _es_texto_fecha_o_estado(texto: str) -> bool:
    t = re.sub(r"[^\w\s:/.-]", "", str(texto or ""), flags=re.UNICODE).strip().upper()
    if not t:
        return True
    if re.search(r"\bACTUALIZADO\b", t) or re.search(r"\bUTC\b", t) or re.search(r"\bGMT\b", t):
        return True
    if re.fullmatch(r"[\d\s:/.-]+", t):
        return True
    return False


def _extraer_nombre_de_dict(elem: dict) -> str:
    candidato = _obtener_valor_por_claves(elem, CLAVES_NOMBRE_CANAL)
    if candidato and not _es_hash(candidato):
        return candidato
    for k, v in elem.items():
        if str(k).lower() in {
            "url", "hash", "acestream", "link", "href", "logo", "image",
            "tvg_id", "updated", "date", "created_at", "updated_at", "type", "tipo"
        }:
            continue
        if isinstance(v, str):
            s = v.strip()
            if s and not _es_hash(s) and not s.startswith(("http://", "https://", "acestream://")):
                return s
    return ""


def _extraer_hash_de_dict(elem: dict) -> str:
    for k in CLAVES_URL_HASH:
        val = _obtener_valor_por_claves(elem, (k,))
        h = limpiar_hash(val)
        if h:
            return h
    for v in elem.values():
        if isinstance(v, str):
            h = limpiar_hash(v)
            if h:
                return h
    return ""


def parsear_m3u_bruto(contenido: str, grupo_default: str = "") -> list[dict]:
    entradas: list[dict] = []
    nombre_raw = ""
    grupo_raw = grupo_default
    extinf_line = ""

    for linea_raw in str(contenido or "").splitlines():
        linea = linea_raw.strip()
        if not linea:
            continue
        if linea.startswith("#EXTINF"):
            extinf_line = linea
            m_grp = re.search(r'group-title="([^"]*)"', linea, flags=re.IGNORECASE)
            grupo_raw = m_grp.group(1).strip() if m_grp else grupo_default
            partes = linea.split(",", 1)
            nombre_raw = partes[1].strip() if len(partes) > 1 else ""
            if not nombre_raw:
                m_tvg = re.search(r'tvg-name="([^"]*)"', linea, flags=re.IGNORECASE)
                nombre_raw = m_tvg.group(1).strip() if m_tvg else ""
            continue

        m_ace = re.search(r"(?:acestream://|[?&]id=)?([0-9a-fA-F]{40})", linea)
        if m_ace:
            h = m_ace.group(1).lower()
            nom = nombre_raw or linea[: m_ace.start()].strip(" :-|\t") or h
            entradas.append({
                "canal_raw": nom,
                "title": nom,
                "group": grupo_raw,
                "group_title_lista": grupo_raw,
                "acestream_id": h,
                "hash": h,
                "url": f"acestream://{h}",
                "extinf": extinf_line,
            })
            nombre_raw = ""
            grupo_raw = grupo_default
            extinf_line = ""

    return entradas


def _extraer_desde_estructura_json(obj, grupo_actual: str = "") -> list[dict]:
    canales: list[dict] = []
    if isinstance(obj, str):
        if "#EXTM3U" in obj or "#EXTINF" in obj or "acestream://" in obj:
            return parsear_m3u_bruto(obj, grupo_actual)
        return canales

    if isinstance(obj, list):
        for elem in obj:
            if isinstance(elem, dict):
                cat_elem = _obtener_valor_por_claves(elem, CLAVES_CATEGORIA)

                sublistas = [
                    k for k in elem.keys()
                    if str(k).lower() in {c.lower() for c in CLAVES_SUBLISTAS}
                    and isinstance(elem.get(k), list)
                ]
                if sublistas:
                    nombre_candidato = (
                        cat_elem
                        or _obtener_valor_por_claves(elem, CLAVES_NOMBRE_CANAL)
                    )
                    if nombre_candidato and not _es_texto_fecha_o_estado(nombre_candidato):
                        nombre_grupo_cont = nombre_candidato
                    else:
                        nombre_grupo_cont = grupo_actual

                    for k_sub in sublistas:
                        canales.extend(_extraer_desde_estructura_json(elem[k_sub], nombre_grupo_cont))
                    continue

                h = _extraer_hash_de_dict(elem)
                if h:
                    nombre_cat = cat_elem or grupo_actual
                    titulo_crudo = _extraer_nombre_de_dict(elem) or h
                    canales.append({
                        "canal_raw": titulo_crudo,
                        "title": titulo_crudo,
                        "group": nombre_cat,
                        "group_title_lista": nombre_cat,
                        "acestream_id": h,
                        "hash": h,
                        "url": f"acestream://{h}",
                        "extinf": "",
                    })
                    continue

                nombre_cat_dict = (
                    cat_elem
                    or _obtener_valor_por_claves(elem, CLAVES_NOMBRE_CANAL)
                    or grupo_actual
                )
                for k, v in elem.items():
                    k_str = str(k).strip()
                    if isinstance(v, str) and limpiar_hash(v) and k_str.lower() not in CLAVES_URL_HASH:
                        h_kv = limpiar_hash(v)
                        canales.append({
                            "canal_raw": k_str,
                            "title": k_str,
                            "group": nombre_cat_dict,
                            "group_title_lista": nombre_cat_dict,
                            "acestream_id": h_kv,
                            "hash": h_kv,
                            "url": f"acestream://{h_kv}",
                            "extinf": "",
                        })
                    elif isinstance(v, (dict, list)):
                        cat_next = (
                            k_str
                            if k_str.lower() not in CLAVES_CONTENEDOR
                            else nombre_cat_dict
                        )
                        canales.extend(_extraer_desde_estructura_json(v, cat_next))

            elif isinstance(elem, str):
                canales.extend(_extraer_desde_estructura_json(elem, grupo_actual))

    elif isinstance(obj, dict):
        cat_propia = (
            _obtener_valor_por_claves(obj, CLAVES_CATEGORIA)
            or _obtener_valor_por_claves(obj, CLAVES_NOMBRE_CANAL)
        )
        grupo_para_hijos = (
            cat_propia
            if (cat_propia and not _es_hash(cat_propia) and not _es_texto_fecha_o_estado(cat_propia))
            else grupo_actual
        )

        tiene_sublistas = any(
            str(k).lower() in {c.lower() for c in CLAVES_SUBLISTAS} and isinstance(v, list)
            for k, v in obj.items()
        )
        if not tiene_sublistas:
            h_directo = _extraer_hash_de_dict(obj)
            nombre_directo = _extraer_nombre_de_dict(obj)
            if h_directo and nombre_directo:
                cat_dir = _obtener_valor_por_claves(obj, CLAVES_CATEGORIA) or grupo_actual
                canales.append({
                    "canal_raw": nombre_directo,
                    "title": nombre_directo,
                    "group": cat_dir,
                    "group_title_lista": cat_dir,
                    "acestream_id": h_directo,
                    "hash": h_directo,
                    "url": f"acestream://{h_directo}",
                    "extinf": "",
                })
                return canales

        for clave, valor in obj.items():
            clave_str = str(clave).strip()
            if isinstance(valor, str):
                if "#EXTM3U" in valor or "#EXTINF" in valor:
                    canales.extend(parsear_m3u_bruto(valor, grupo_para_hijos))
                elif limpiar_hash(valor) and clave_str.lower() not in CLAVES_URL_HASH:
                    h_kv = limpiar_hash(valor)
                    canales.append({
                        "canal_raw": clave_str,
                        "title": clave_str,
                        "group": grupo_para_hijos,
                        "group_title_lista": grupo_para_hijos,
                        "acestream_id": h_kv,
                        "hash": h_kv,
                        "url": f"acestream://{h_kv}",
                        "extinf": "",
                    })
            elif isinstance(valor, (list, dict)):
                cat_hint = (
                    clave_str
                    if clave_str.lower() not in CLAVES_CONTENEDOR
                    else grupo_para_hijos
                )
                canales.extend(_extraer_desde_estructura_json(valor, cat_hint))

    return canales


def _deduplicar_canales(canales: list[dict]) -> list[dict]:
    unicos: list[dict] = []
    vistos: set[str] = set()
    for c in canales:
        h = limpiar_hash(c.get("acestream_id") or c.get("hash") or c.get("url") or "")
        if not h or h in vistos:
            continue
        vistos.add(h)
        unicos.append({**c, "acestream_id": h, "hash": h, "url": f"acestream://{h}"})
    return unicos


def _parsear_cuerpo_respuesta(cuerpo: str, codigo_debug: str = "") -> list[dict]:
    texto = str(cuerpo or "").strip()
    if not texto:
        return []
    try:
        parsed = json.loads(texto)
        extraidos = _extraer_desde_estructura_json(parsed, "")
        if extraidos:
            dedup = _deduplicar_canales(extraidos)
            if codigo_debug and all(_es_hash(c.get("canal_raw", "")) for c in dedup):
                print(f"  [DEBUG JSON {codigo_debug}] Muestra sin nombres: {texto[:300]}")
            return dedup
    except Exception:
        pass

    if "#EXTM3U" in texto or "#EXTINF" in texto or "acestream://" in texto:
        return parsear_m3u_bruto(texto, "")
    return []


def obtener_canales_codigo(page, codigo: str) -> list[dict]:
    codigo = str(codigo or "").strip()
    url_api = f"{BASE_MYLINKPASTE}/resolve/{codigo}"
    url_query = f"{BASE_MYLINKPASTE}/?code={codigo}"
    canales_red: list[dict] = []

    def al_recibir_respuesta(resp):
        try:
            url_resp = resp.url or ""
            if codigo not in url_resp and "resolve" not in url_resp:
                return
            ct = (resp.headers.get("content-type") or "").lower()
            if "json" in ct or "text/plain" in ct:
                cuerpo = resp.text()
                extraidos = _parsear_cuerpo_respuesta(cuerpo, codigo)
                if extraidos:
                    canales_red.clear()
                    canales_red.extend(extraidos)
        except Exception:
            pass

    page.on("response", al_recibir_respuesta)
    try:
        try:
            resp_api = page.context.request.get(
                url_api,
                headers={"Accept": "application/json"},
                timeout=20000,
            )
            if resp_api.ok:
                ct_api = (resp_api.headers.get("content-type") or "").lower()
                if "json" in ct_api:
                    extraidos_api = _parsear_cuerpo_respuesta(resp_api.text(), codigo)
                    if extraidos_api:
                        return extraidos_api
        except Exception:
            pass

        page.goto(url_api, wait_until="domcontentloaded", timeout=45000)
        try:
            page.wait_for_load_state("networkidle", timeout=15000)
        except Exception:
            pass

        if canales_red:
            return canales_red

        try:
            texto_body = page.locator("body").inner_text(timeout=3000)
            extraidos_body = _parsear_cuerpo_respuesta(texto_body, codigo)
            if extraidos_body:
                return extraidos_body
        except Exception:
            texto_body = ""

        if page.locator("input[name='code']").count() > 0 or "Just a moment" in texto_body:
            if "Just a moment" in texto_body:
                page.wait_for_timeout(5000)

            inp = page.locator("input[name='code']").first
            if inp.count() > 0:
                try:
                    inp.fill(codigo)
                    btn = page.locator("button[type='submit'], button:has-text('Resolver')").first
                    if btn.count() > 0:
                        btn.click()
                    else:
                        inp.press("Enter")
                    page.wait_for_load_state("domcontentloaded", timeout=20000)
                    page.wait_for_timeout(2500)
                except Exception:
                    pass

            if canales_red:
                return canales_red

            try:
                texto_tras_submit = page.locator("body").inner_text(timeout=3000)
                extraidos_submit = _parsear_cuerpo_respuesta(texto_tras_submit, codigo)
                if extraidos_submit:
                    return extraidos_submit
            except Exception:
                pass

        try:
            resp_q = page.context.request.get(
                url_query,
                headers={"Accept": "application/json"},
                timeout=20000,
            )
            if resp_q.ok:
                extraidos_q = _parsear_cuerpo_respuesta(resp_q.text(), codigo)
                if extraidos_q:
                    return extraidos_q
        except Exception:
            pass

        titulo_pag = ""
        try:
            titulo_pag = page.title()
            texto_body = page.locator("body").inner_text(timeout=2000)
        except Exception:
            pass
        snippet = re.sub(r"\s+", " ", texto_body)[:220]
        print(f"  [DEBUG {codigo}] Título: '{titulo_pag}' | Respuesta: '{snippet}'")
        return []
    finally:
        page.remove_listener("response", al_recibir_respuesta)


def cargar_logos_json(ruta: Path = ARCHIVO_LOGOS) -> list[dict]:
    if not ruta.is_file():
        return []
    with open(ruta, "r", encoding="utf-8-sig") as f:
        data = json.load(f)
    return data if isinstance(data, list) else []


def guardar_backup_json_original(
    carpeta_snapshot: str,
    entradas_originales: list[dict],
    timestamp_str: str,
) -> str:
    """Guarda el backup JSON original de la lista o de la unificada en listas/snapshots/json/<carpeta>/<timestamp>.json."""
    dir_destino = CARPETA_SNAPSHOTS_JSON / carpeta_snapshot
    dir_destino.mkdir(parents=True, exist_ok=True)
    ruta_fichero = dir_destino / f"{timestamp_str}.json"
    with open(ruta_fichero, "w", encoding="utf-8") as f:
        json.dump(entradas_originales, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return str(ruta_fichero.relative_to(BASE_DIR)).replace("\\", "/")


def guardar_m3u_con_backup_anterior(
    ruta_vigente: Path,
    carpeta_backup_m3u: Path,
    prefijo_backup: str,
    nuevo_contenido: str,
    timestamp_str: str,
) -> bool:
    """
    Si existía una lista vigente distinta a la nueva, guarda una copia .m3u de la anterior
    en listas/snapshots/m3u/<carpeta>/<prefijo>_<timestamp>.m3u y actualiza el fichero vigente.
    """
    ruta_vigente.parent.mkdir(parents=True, exist_ok=True)
    hubo_cambio = False

    if ruta_vigente.exists():
        contenido_anterior = ruta_vigente.read_text(encoding="utf-8", errors="replace")
        if contenido_anterior != nuevo_contenido:
            carpeta_backup_m3u.mkdir(parents=True, exist_ok=True)
            destino_m3u = carpeta_backup_m3u / f"{prefijo_backup}_{timestamp_str}.m3u"
            contador = 1
            while destino_m3u.exists():
                destino_m3u = carpeta_backup_m3u / f"{prefijo_backup}_{timestamp_str}_{contador}.m3u"
                contador += 1
            destino_m3u.write_text(contenido_anterior, encoding="utf-8")
            hubo_cambio = True
            print(f"Backup M3U de versión anterior guardado en '{destino_m3u.relative_to(BASE_DIR)}'.")

    ruta_vigente.write_text(nuevo_contenido, encoding="utf-8")
    return hubo_cambio


def construir_m3u_lista_unitaria(canales: list[dict]) -> str:
    canales_procesados = []
    for item in canales:
        h = limpiar_hash(item.get("acestream_id") or item.get("hash") or item.get("url") or "")
        if not h:
            continue
        titulo = str(item.get("canal_raw") or item.get("title") or h).strip() or h
        grupo = normalizar_grupo(item.get("group_title_lista") or item.get("group") or GRUPO_POR_DEFECTO)
        item_limpio = {**item, "title": titulo, "group": grupo, "hash": h}
        canales_procesados.append((prioridad_canal(item_limpio), item_limpio))

    canales_ordenados = [x[1] for x in sorted(canales_procesados, key=lambda x: x[0])]
    lineas: list[str] = ["#EXTM3U", ""]
    vistos: set[str] = set()

    for item in canales_ordenados:
        h = item["hash"]
        if h in vistos:
            continue
        vistos.add(h)
        titulo_seguro = str(item["title"]).replace('"', "'")
        grupo = item["group"]
        lineas.append(f'#EXTINF:-1 tvg-name="{titulo_seguro}" group-title="{grupo}",{item["title"]}')
        lineas.append(f"acestream://{h}")

    return "\n".join(lineas) + "\n"


def main() -> None:
    logos_previos = cargar_logos_json(ARCHIVO_LOGOS)

    por_raw: dict[str, dict] = {}
    por_norm: dict[str, dict] = {}
    for entry in logos_previos:
        if not isinstance(entry, dict):
            continue
        raw_k = str(entry.get("canal_raw") or "").strip().lower()
        est_k = clave_match(str(entry.get("canal_estandarizado") or entry.get("canal_raw") or ""))
        if raw_k and raw_k not in por_raw:
            por_raw[raw_k] = entry
        if est_k and est_k not in por_norm:
            por_norm[est_k] = entry

    ahora_utc = datetime.datetime.now(datetime.timezone.utc)
    timestamp_archivo = ahora_utc.strftime("%Y-%m-%d_%H-%M-%S")
    fecha_now = ahora_utc.strftime("%Y-%m-%d %H:%M:%S UTC")

    canales_recolectados: list[dict] = []
    snapshots_json_creados: list[str] = []
    backups_m3u_creados = 0

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=False,
            args=[
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--window-size=1920,1080",
            ],
        )
        context = browser.new_context(
            locale="es-ES",
            viewport={"width": 1920, "height": 1080},
            extra_http_headers={"Accept": "application/json, text/html;q=0.9, */*;q=0.8"},
        )
        page = context.new_page()

        try:
            page.goto(BASE_MYLINKPASTE, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(3000)
        except Exception:
            pass

        for cfg in LISTAS_CONFIG:
            lid = cfg["id"]
            nombre = cfg["nombre"]
            carpeta_lista = cfg["carpeta"]
            codigo = cfg["code"]
            etiqueta_lista = f"{lid} {nombre}"

            canales_lista = obtener_canales_codigo(page, codigo)
            print(f"[{etiqueta_lista}] -> {len(canales_lista)} canales")

            if not canales_lista:
                continue

            # 1. Backup del JSON original de la lista unitaria
            json_original_lista = [
                {
                    "canal_raw": item.get("canal_raw", ""),
                    "group_title_original": item.get("group_title_lista", ""),
                    "acestream_id": item.get("acestream_id", ""),
                    "url": item.get("url", ""),
                    "lista_origen": etiqueta_lista,
                    "codigo_lista": lid,
                    "capturado_en": timestamp_archivo,
                }
                for item in canales_lista
            ]
            snap_ruta = guardar_backup_json_original(
                carpeta_snapshot=carpeta_lista,
                entradas_originales=json_original_lista,
                timestamp_str=timestamp_archivo,
            )
            snapshots_json_creados.append(snap_ruta)

            # 2. Copia M3U de la anterior unitaria si había y cambia, y escritura de la vigente
            contenido_unitaria = construir_m3u_lista_unitaria(canales_lista)
            ruta_vigente_unitaria = CARPETA_VIGENTES / f"{carpeta_lista}_{codigo}"
            if guardar_m3u_con_backup_anterior(
                ruta_vigente=ruta_vigente_unitaria,
                carpeta_backup_m3u=CARPETA_SNAPSHOTS_M3U / carpeta_lista,
                prefijo_backup=carpeta_lista,
                nuevo_contenido=contenido_unitaria,
                timestamp_str=timestamp_archivo,
            ):
                backups_m3u_creados += 1

            for item in canales_lista:
                canales_recolectados.append({
                    **item,
                    "lista_origen": etiqueta_lista,
                    "codigo_lista": lid,
                })

        browser.close()

    if not canales_recolectados:
        print("AVISO: No se obtuvieron canales en esta ejecución. Se mantienen las listas y backups actuales.")
        return

    # 3. Backup del JSON original global recolectado
    json_original_unificada = [
        {
            "canal_raw": item.get("canal_raw", ""),
            "group_title_original": item.get("group_title_lista", ""),
            "acestream_id": item.get("acestream_id", ""),
            "url": item.get("url", ""),
            "lista_origen": item.get("lista_origen", ""),
            "codigo_lista": item.get("codigo_lista", ""),
            "capturado_en": timestamp_archivo,
        }
        for item in canales_recolectados
    ]
    snap_unificada = guardar_backup_json_original(
        carpeta_snapshot="2000_UNIFICADA",
        entradas_originales=json_original_unificada,
        timestamp_str=timestamp_archivo,
    )
    snapshots_json_creados.append(snap_unificada)

    # 4. Construcción de la nueva unificada aplicando logos.json
    lineas_m3u = ["#EXTM3U", ""]
    logos_actualizados: list[dict] = []
    vistos_en_logos: set[tuple[str, str]] = set()

    for item in canales_recolectados:
        raw = item["canal_raw"]
        ace_id = item["acestream_id"]
        grupo_lista = item["group_title_lista"]
        lista_origen = item["lista_origen"]

        cfg_canal = por_raw.get(raw.lower()) or por_norm.get(clave_match(raw)) or {}

        activo = bool(cfg_canal.get("activo", True)) if "activo" in cfg_canal else True
        if not activo:
            continue

        grupo_final = str(cfg_canal.get("group_title") or grupo_lista or "SIN ASIGNAR").strip() or "SIN ASIGNAR"
        nombre_base = str(cfg_canal.get("canal_estandarizado") or limpiar_nombre_estandar(raw)).strip()
        nombre_norm = limpiar_nombre_estandar(nombre_base)
        ultimos_4 = ace_id[-4:]
        nombre_unificada = f"{nombre_norm} {ultimos_4}".strip()
        logo_url = str(cfg_canal.get("logo") or "").strip()

        logo_attr = f' tvg-logo="{logo_url}"' if logo_url else ""
        lineas_m3u.append(f'#EXTINF:-1{logo_attr} group-title="{grupo_final}",{nombre_unificada}')
        lineas_m3u.append(f"acestream://{ace_id}")

        clave_dedup_logos = (raw.lower(), ace_id.lower())
        if clave_dedup_logos not in vistos_en_logos:
            vistos_en_logos.add(clave_dedup_logos)
            logos_actualizados.append({
                "canal_raw": raw,
                "canal_estandarizado": nombre_base,
                "group_title": grupo_final,
                "logo": logo_url,
                "acestream_id": ace_id,
                "lista_origen": lista_origen,
                "activo": True,
            })

    contenido_unificado = "\n".join(lineas_m3u) + "\n"

    # 5. Copia M3U de la anterior unificada si había y cambia, y escritura de la vigente
    if guardar_m3u_con_backup_anterior(
        ruta_vigente=CARPETA_VIGENTES / "2000_UNIFICADA",
        carpeta_backup_m3u=CARPETA_SNAPSHOTS_M3U / "2000_UNIFICADA",
        prefijo_backup="2000_UNIFICADA",
        nuevo_contenido=contenido_unificado,
        timestamp_str=timestamp_archivo,
    ):
        backups_m3u_creados += 1

    with open(ARCHIVO_LOGOS, "w", encoding="utf-8") as f:
        json.dump(logos_actualizados, f, ensure_ascii=False, indent=2)
        f.write("\n")

    with open(ARCHIVO_CHANGELOG, "w", encoding="utf-8") as f:
        f.write("# Registro 2000_UNIFICADA\n\n")
        f.write(f"- **Actualizado:** {fecha_now}\n")
        f.write(f"- **Entradas publicadas en 2000_UNIFICADA:** {len(logos_actualizados)}\n")
        f.write(f"- **Backups JSON originales:** `listas/snapshots/json/<carpeta>/{timestamp_archivo}.json`\n")
        f.write(f"- **Backups M3U anteriores:** `listas/snapshots/m3u/<carpeta>/<nombre>_{timestamp_archivo}.m3u` ({backups_m3u_creados} creados)\n")
        f.write(f"- **Snapshots JSON generados en esta ejecución:** {len(snapshots_json_creados)}\n")
        f.write("- **Regla de publicación:** Excluye desactivados en `logos.json`; mantiene hashes duplicados.\n")
        f.write("- **Formato de nombre:** `<nombre_normalizado> <4_ultimas_cifras_acestream_id>`\n")


if __name__ == "__main__":
    main()
