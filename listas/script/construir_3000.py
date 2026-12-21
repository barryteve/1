import datetime
from zoneinfo import ZoneInfo
import json
import os
import re
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

# El script está en <REPO>/listas/script/construir_3000.py -> parents[2] es la raíz del repo
REPO_ROOT = Path(__file__).resolve().parents[2]

CARPETA_LISTAS = REPO_ROOT / "listas"
CARPETA_VIGENTES = CARPETA_LISTAS / "vigentes"
CARPETA_SNAPSHOTS_JSON = CARPETA_LISTAS / "snapshots" / "json"
CARPETA_SNAPSHOTS_M3U = CARPETA_LISTAS / "snapshots" / "m3u"

ARCHIVO_INDEX_VIGENTE = CARPETA_VIGENTES / "3000"
ARCHIVO_LOGOS = (
    CARPETA_LISTAS / "logos" / "logos_3000.json"
    if (CARPETA_LISTAS / "logos" / "logos_3000.json").exists()
    else REPO_ROOT / "logos_3000.json"
)
ARCHIVO_CHANGELOG = REPO_ROOT / "CHANGELOG_3000.md"
ARCHIVO_ORDEN_GRUPOS = CARPETA_LISTAS / "logos" / "orden_grupos_3000.json"
ARCHIVO_000 = REPO_ROOT / "000"

IMAGEN_CARPETA = "https://www.softzone.es/app/uploads-softzone.es/2020/07/ace-stream.jpg"
IMAGEN_UNIFICADA = "https://sports.inquirer.net/files/2021/05/2021-05-14T134828Z_1_LYNXMPEH4D0S9_RTROPTP_4_SOCCER-SPAIN-ESPN-scaled.jpg"
RAW_BASE_REPO = "https://raw.githubusercontent.com/barryteve/1/main"

GRUPO_POR_DEFECTO = "GENERAL"
BASE_MYLINKPASTE = "https://test.bytokyo.dpdns.org"

IPNS_KEY_2007 = "k51qzi5uqu5di462t7j4vu4akwfhvtjhy88qbupktvoacqfqe9uforjvhyi4wr"
URLS_2007_IPNS = [
    f"https://ipfs.io/ipns/{IPNS_KEY_2007}/",
    f"https://ipfs.io/ipns/{IPNS_KEY_2007}/hashes_acestream.m3u",
    f"https://{IPNS_KEY_2007}.ipns.dweb.link/hashes_acestream.m3u",
    f"https://{IPNS_KEY_2007}.ipns.inbrowser.link/hashes_acestream.m3u",
]
ARCHIVO_LOCAL_2007 = Path(
    os.environ.get("IPNS_2007_FILE", str(CARPETA_LISTAS / "entradas" / "2007_manual.m3u"))
)

LISTAS_CONFIG = [
    {"id": "2001", "nombre": "Elcano", "carpeta": "2001_Elcano", "code": "681fc74c1833d17ffd9a9c59"},
    {"id": "2002", "nombre": "Mamandurrias", "carpeta": "2002_Mamandurrias", "code": "682cb7103451b27a40bc9aa2"},
    {"id": "2003", "nombre": "Shickat", "carpeta": "2003_Shickat", "code": "68769ab93451b27a40bc9f6b"},
    {"id": "2004", "nombre": "Ordóñez", "carpeta": "2004_Ordóñez", "code": "694a9cd6d05ee80b5cd7eb19"},
    {"id": "2005", "nombre": "Nanostreams", "carpeta": "2005_Nanostreams", "code": "68a975d43451b27a40bca0b3"},
    {"id": "2006", "nombre": "Euphorbia", "carpeta": "2006_Euphorbia", "code": "6983264cd05ee80b5cd83776"},
    {
        "id": "2007",
        "nombre": "IPNS Hashes",
        "carpeta": "2007_IPNS_Hashes",
        "code": "ipns_hashes",
        "urls": URLS_2007_IPNS,
        "local_fallback": ARCHIVO_LOCAL_2007,
    },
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

PATRON_CALIDADES = re.compile(
    r"\b(SDp?|TR|Spain|TVE)\b",
    flags=re.IGNORECASE,
)

PATRON_CALIDADES_CONSERVAR = re.compile(
    r"\b(4K|UHD|FHDp?|FHD|1080p?|720p?|HDR|HD)\b",
    flags=re.IGNORECASE,
)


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
    s = limpiar_emoticonos(texto)
    s = re.sub(r"\[[^\]]*\]|\([^)]*\)|<[^>]*>", " ", s)
    s = PATRON_CALIDADES.sub(" ", s)
    s = re.sub(r"\*+", " ", s)
    s = re.sub(r"[^\w\s+]", " ", s, flags=re.UNICODE)
    s = re.sub(r"\s+", " ", s).strip()
    return s or "Canal"


def extraer_calidades_raw(texto: str) -> list[str]:
    """Extrae calidades a conservar (720, 1080, FHD, HDR, etc.) en orden canónico."""
    s = limpiar_emoticonos(texto)
    encontrados = [m.group(0).upper() for m in PATRON_CALIDADES_CONSERVAR.finditer(s)]
    mapa = {
        "720P": "720",
        "720": "720",
        "1080P": "1080",
        "1080": "1080",
        "FHDP": "FHD",
        "FHD": "FHD",
        "HDR": "HDR",
        "UHD": "4K",
        "4K": "4K",
        "HD": "HD",
    }
    orden_canon = ["4K", "HDR", "FHD", "1080", "720", "HD"]
    normalizados = {mapa.get(tok, tok) for tok in encontrados}
    return [tok for tok in orden_canon if tok in normalizados]


def sugerir_nombre_estandar(raw: str) -> str:
    """Sugiere un nombre base estándar conservando 720, 1080, FHD, HDR."""
    base = limpiar_nombre_estandar(raw)
    calidades = extraer_calidades_raw(raw)
    base_sin_cal = re.sub(r"\b(4K|UHD|FHDP?|FHD|1080P?|720P?|HDR|HD)\b", " ", base, flags=re.IGNORECASE)
    base_sin_cal = re.sub(r"\s+", " ", base_sin_cal).strip() or base
    if calidades:
        return f"{base_sin_cal} {' '.join(calidades)}".strip()
    return base_sin_cal


def sugerir_categoria_estandar(raw: str, grupo_lista: str = "") -> str:
    """Sugiere una categoría estándar a partir del grupo de origen o del nombre del canal."""
    candidato = str(grupo_lista or "").strip()
    if candidato and not _es_texto_fecha_o_estado(candidato):
        return normalizar_grupo(candidato)
    t = f"{raw} {grupo_lista}".upper()
    if any(k in t for k in ("F1", "FORMULA 1", "MOTOGP", "DAZN", "LALIGA", "MOVISTAR", "CHAMPIONS", "GOL", "DEPORTE", "SPORT")):
        return "DEPORTES"
    if any(k in t for k in ("SERIES", "PELICULAS", "CINE", "ESTRENOS", "HBO", "NETFLIX", "DISNEY")):
        return "CINE_Y_SERIES"
    if any(k in t for k in ("TDT", "LA 1", "LA 2", "ANTENA 3", "CUATRO", "TELECINCO", "LASEXTA")):
        return "TDT_ESPANA"
    return GRUPO_POR_DEFECTO


def formar_nombre_final(nombre_base: str, raw: str = "", ace_id: str = "") -> str:
    """Compone el nombre final estándar: <base con calidades 720/1080/FHD/HDR> <4 últimos chars del hash>."""
    base_limpio = limpiar_emoticonos(nombre_base or "")
    base_limpio = re.sub(r"\[[^\]]*\]|\([^)]*\)|<[^>]*>", " ", base_limpio)
    base_limpio = PATRON_CALIDADES.sub(" ", base_limpio)
    base_limpio = re.sub(r"\s+[0-9a-fA-F]{4}$", "", base_limpio).strip()
    base_limpio = re.sub(r"\s+", " ", base_limpio).strip()

    if not base_limpio:
        base_limpio = sugerir_nombre_estandar(raw)

    calidades_raw = extraer_calidades_raw(raw)
    base_upper = f" {base_limpio.upper()} "
    faltantes = [c for c in calidades_raw if f" {c} " not in base_upper]
    if faltantes:
        base_limpio = f"{base_limpio} {' '.join(faltantes)}".strip()

    sufijo = limpiar_hash(ace_id)[-4:]
    if sufijo:
        base_limpio = re.sub(rf"(?:\s+{re.escape(sufijo)})+$", "", base_limpio, flags=re.IGNORECASE).strip()
        return f"{base_limpio} {sufijo}".strip()
    return base_limpio


def normalizar_nombre_coherente(raw: str, estandarizado: str = "", ace_id: str = "") -> str:
    base = str(estandarizado or "").strip() or sugerir_nombre_estandar(raw)
    return formar_nombre_final(base, raw=raw, ace_id=ace_id)


def clave_match(texto: str) -> str:
    s = limpiar_nombre_estandar(texto).lower()
    s = re.sub(r"\b(movistar|m\+|dazn|es|esp)\b", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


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
    if re.fullmatch(r"\d{1,2}[/.-]\d{1,2}(?:[/.-]\d{2,4})?(?:\s+\d{1,2}:\d{2}(?::\d{2})?)?", t):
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
        nombre_c = str(c.get("canal_raw") or c.get("title") or h).strip() or h
        unicos.append({
            **c,
            "canal_raw": nombre_c,
            "title": nombre_c,
            "acestream_id": h,
            "hash": h,
            "url": f"acestream://{h}",
        })
    return unicos


def _es_html_consentimiento_o_banner(texto: str) -> bool:
    muestra = texto[:4000].lower()
    if "<html" in muestra or "<!doctype html" in muestra:
        if "#extm3u" not in muestra and "#extinf" not in muestra:
            return True
    return False


def _parsear_contenido_descargado(cuerpo: str) -> tuple[list[dict], object | None]:
    texto = str(cuerpo or "").strip()
    if not texto or _es_html_consentimiento_o_banner(texto):
        return [], None

    try:
        parsed = json.loads(texto)
        extraidos = _extraer_desde_estructura_json(parsed, "")
        if extraidos:
            return _deduplicar_canales(extraidos), parsed
    except Exception:
        pass

    if "#EXTM3U" in texto or "#EXTINF" in texto or "acestream://" in texto:
        extraidos_m3u = parsear_m3u_bruto(texto, "")
        if extraidos_m3u:
            return _deduplicar_canales(extraidos_m3u), texto

    return [], None


def descargar_lista_web(codigo_o_cfg: str | dict) -> tuple[list[dict], object | None]:
    headers = {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
        "Accept": "application/json, text/plain, text/html;q=0.9, */*;q=0.8",
        "Accept-Language": "es-ES,es;q=0.9,en;q=0.8",
    }

    if isinstance(codigo_o_cfg, dict):
        etiqueta = str(codigo_o_cfg.get("id") or codigo_o_cfg.get("code") or "lista").strip()
        urls_directas: list[str] = []
        if isinstance(codigo_o_cfg.get("urls"), list):
            urls_directas.extend(str(u).strip() for u in codigo_o_cfg["urls"] if str(u).strip())
        if codigo_o_cfg.get("url"):
            u_single = str(codigo_o_cfg["url"]).strip()
            if u_single and u_single not in urls_directas:
                urls_directas.append(u_single)

        if urls_directas:
            for url_directa in urls_directas:
                try:
                    req = urllib.request.Request(url_directa, headers=headers)
                    with urllib.request.urlopen(req, timeout=30) as resp:
                        cuerpo = resp.read().decode("utf-8", errors="replace")
                        if _es_html_consentimiento_o_banner(cuerpo):
                            print(f"  [AVISO {etiqueta}] Gateway devolvió HTML/banner en {url_directa}")
                            continue
                        canales, payload = _parsear_contenido_descargado(cuerpo)
                        if canales:
                            return canales, payload
                except Exception as e:
                    print(f"  [AVISO {etiqueta}] Error consultando {url_directa}: {e}")

            local_fb = codigo_o_cfg.get("local_fallback")
            if local_fb:
                ruta_fb = Path(local_fb)
                if ruta_fb.is_file():
                    try:
                        cuerpo_fb = ruta_fb.read_text(encoding="utf-8", errors="replace")
                        canales, payload = _parsear_contenido_descargado(cuerpo_fb)
                        if canales:
                            print(f"  [INFO {etiqueta}] Usando respaldo local '{ruta_fb}'.")
                            return canales, payload
                    except Exception as e:
                        print(f"  [AVISO {etiqueta}] Error leyendo respaldo local '{ruta_fb}': {e}")

            return [], None

        codigo = str(codigo_o_cfg.get("code") or "").strip()
    else:
        codigo = str(codigo_o_cfg or "").strip()

    urls = [
        f"{BASE_MYLINKPASTE}/resolve/{codigo}",
        f"{BASE_MYLINKPASTE}/?code={codigo}",
    ]

    for url in urls:
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=25) as resp:
                cuerpo = resp.read().decode("utf-8", errors="replace")
                canales, payload = _parsear_contenido_descargado(cuerpo)
                if canales:
                    return canales, payload
        except Exception as e:
            print(f"  [AVISO {codigo}] Error consultando {url}: {e}")

    return [], None


def cargar_orden_grupos(ruta: Path = ARCHIVO_ORDEN_GRUPOS) -> list[str]:
    if not ruta.is_file():
        return []
    try:
        data = json.loads(ruta.read_text(encoding="utf-8-sig"))
        if isinstance(data, list):
            return [str(x).strip() for x in data if str(x).strip()]
    except Exception:
        pass
    return []


def _norm_grupo_key(g: str) -> str:
    return re.sub(r"[\s_]+", " ", limpiar_emoticonos(str(g or "")).strip().lower())


def cargar_logos_json(ruta: Path = ARCHIVO_LOGOS) -> list[dict]:
    if not ruta.is_file():
        return []
    with open(ruta, "r", encoding="utf-8-sig") as f:
        data = json.load(f)
    return data if isinstance(data, list) else []


def construir_indices_logos(
    logos_previos: list[dict],
) -> tuple[dict[str, dict], dict[str, dict], dict[str, dict], list[tuple[str, dict]]]:
    por_hash: dict[str, dict] = {}
    por_exacto: dict[str, dict] = {}
    por_norm: dict[str, dict] = {}
    candidatos_prefijo: list[tuple[str, dict]] = []

    for idx, entry in enumerate(logos_previos):
        if not isinstance(entry, dict):
            continue

        entry_con_orden = {**entry, "_orden_logos": idx}

        h = limpiar_hash(entry.get("acestream_id") or entry.get("hash") or entry.get("url") or "")
        if h and h not in por_hash:
            por_hash[h] = entry_con_orden

        raw_txt = str(entry.get("canal_raw") or entry.get("name") or entry.get("title") or "").strip()
        est_txt = str(entry.get("canal_estandarizado") or "").strip()

        if raw_txt:
            exact_k = limpiar_emoticonos(raw_txt).lower()
            if exact_k and exact_k not in por_exacto:
                por_exacto[exact_k] = entry_con_orden

        for txt in (raw_txt, est_txt):
            if not txt:
                continue
            norm_k = clave_match(txt)
            if norm_k and norm_k not in por_norm:
                por_norm[norm_k] = entry_con_orden
            if est_txt and entry_con_orden.get("logo"):
                est_k = clave_match(est_txt)
                if len(est_k) >= 6:
                    candidatos_prefijo.append((est_k, entry_con_orden))

    candidatos_prefijo.sort(key=lambda x: len(x[0]), reverse=True)
    return por_hash, por_exacto, por_norm, candidatos_prefijo


def buscar_config_canal(
    raw: str,
    ace_id: str,
    por_hash: dict[str, dict],
    por_exacto: dict[str, dict],
    por_norm: dict[str, dict],
    lista_ordenada: list[tuple[str, dict]],
) -> dict:
    exact_k = limpiar_emoticonos(raw).lower()
    if exact_k in por_exacto:
        return por_exacto[exact_k]

    norm_k = clave_match(raw)
    if norm_k in por_norm:
        return por_norm[norm_k]

    if norm_k:
        for clave_ref, entry_ref in lista_ordenada:
            if norm_k == clave_ref or norm_k.startswith(clave_ref + " ") or clave_ref.startswith(norm_k + " "):
                return entry_ref

    por_h = por_hash.get(ace_id.lower())
    if por_h and (por_h.get("canal_estandarizado") or por_h.get("group_title")):
        return por_h

    return {}


def guardar_backup_json_original(
    carpeta_snapshot: str,
    contenido_json_original: object,
    timestamp_str: str,
) -> str:
    dir_destino = CARPETA_SNAPSHOTS_JSON / carpeta_snapshot
    dir_destino.mkdir(parents=True, exist_ok=True)
    ruta_fichero = dir_destino / f"{timestamp_str}.json"
    with open(ruta_fichero, "w", encoding="utf-8") as f:
        if isinstance(contenido_json_original, str):
            f.write(contenido_json_original)
            if not contenido_json_original.endswith("\n"):
                f.write("\n")
        else:
            json.dump(contenido_json_original, f, ensure_ascii=False, indent=2)
            f.write("\n")
    return str(ruta_fichero.relative_to(REPO_ROOT)).replace("\\", "/")


def guardar_m3u_con_backup_anterior(
    ruta_vigente: Path,
    carpeta_backup_m3u: Path,
    prefijo_backup: str,
    nuevo_contenido: str,
    timestamp_str: str,
) -> bool:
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
            print(f"Backup M3U anterior guardado en '{destino_m3u.relative_to(REPO_ROOT)}'.")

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


def _parsear_fecha_backup_m3u(nombre_archivo: str, prefijo: str) -> datetime.datetime | None:
    sin_ext = nombre_archivo[:-4] if nombre_archivo.endswith(".m3u") else nombre_archivo
    marca = f"{prefijo}_"
    sin_prefijo = sin_ext[len(marca):] if sin_ext.startswith(marca) else sin_ext
    m = re.match(r"^(\d{4})-?(\d{2})-?(\d{2})[_-](\d{2})-?(\d{2})(?:-?(\d{2}))?", sin_prefijo)
    if not m:
        return None
    anio, mes, dia, hora, minuto = int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4)), int(m.group(5))
    segundo = int(m.group(6)) if m.group(6) else 0
    try:
        return datetime.datetime(anio, mes, dia, hora, minuto, segundo)
    except ValueError:
        return None


def _construir_items_antiguas_m3u(carpeta: Path, prefijo: str, ruta_web_rel: str, ahora: datetime.datetime) -> list[dict]:
    if not carpeta.is_dir():
        return []

    entradas: list[tuple[datetime.datetime, str, str]] = []
    for ruta in carpeta.iterdir():
        if not ruta.is_file():
            continue
        dt = _parsear_fecha_backup_m3u(ruta.name, prefijo)
        if dt is None:
            continue
        dias = max(0, (ahora.date() - dt.date()).days)
        etiqueta_dias = "hoy" if dias == 0 else ("hace 1 día" if dias == 1 else f"hace {dias} días")
        titulo = f"{prefijo} · {dt.strftime('%Y-%m-%d %H:%M')} ({etiqueta_dias})"
        url_raw = f"{RAW_BASE_REPO}/{ruta_web_rel}/{urllib.parse.quote(ruta.name)}"
        entradas.append((dt, titulo, url_raw))

    entradas.sort(key=lambda x: x[0], reverse=True)

    return [
        {
            "name": titulo,
            "image": IMAGEN_CARPETA,
            "url": url_raw,
            "import": True,
        }
        for _, titulo, url_raw in entradas
    ]


def actualizar_fecha_archivo_000(ahora: datetime.datetime, ruta: Path = ARCHIVO_000) -> bool:
    if not ruta.is_file():
        print(f"AVISO: No se encontró {ruta}; no se actualiza la fecha.")
        return False

    contenido = ruta.read_text(encoding="utf-8")
    ahora_es = ahora.astimezone(ZoneInfo("Europe/Madrid"))
    fecha_hora = ahora_es.strftime("%d/%m/%y %H:%M")

    nuevo_contenido, count_author = re.subn(
        r'("author"\s*:\s*")Actualizada\s+[^"]*(")',
        rf'\g<1>Actualizada {fecha_hora}\g<2>',
        contenido,
        count=1,
    )

    nuevo_contenido, count_name = re.subn(
        r'("name"\s*:\s*")(.*?)(\s+\d{2}/\d{2}/\d{2}(?:\s+\d{2}:\d{2})?)?(")',
        rf'\g<1>\g<2> {fecha_hora}\g<4>',
        nuevo_contenido,
        count=1,
    )

    if count_author == 0 and count_name == 0:
        print(f"AVISO: No se encontraron los campos author/name en {ruta}; no se actualiza la fecha.")
        return False

    if nuevo_contenido != contenido:
        ruta.write_text(nuevo_contenido, encoding="utf-8")
        print(f"Fecha y hora actualizadas en {ruta.relative_to(REPO_ROOT)}: {fecha_hora}")
        return True

    print(f"Fecha y hora en {ruta.relative_to(REPO_ROOT)} ya están en {fecha_hora}.")
    return False


def construir_index_3000(ahora: datetime.datetime) -> dict:
    antiguas_unificada = _construir_items_antiguas_m3u(
        carpeta=CARPETA_SNAPSHOTS_M3U / "3000_UNIFICADA",
        prefijo="3000_UNIFICADA",
        ruta_web_rel="listas/snapshots/m3u/3000_UNIFICADA",
        ahora=ahora,
    )

    subgrupos_unificada: list[dict] = [
        {
            "name": "Unificada",
            "image": IMAGEN_UNIFICADA,
            "url": f"{RAW_BASE_REPO}/listas/vigentes/3000_UNIFICADA",
            "import": True,
        }
    ]
    if antiguas_unificada:
        subgrupos_unificada.append(
            {
                "name": f"Antiguas ({len(antiguas_unificada)})",
                "image": IMAGEN_CARPETA,
                "groups": antiguas_unificada,
            }
        )

    groups: list[dict] = [
        {
            "name": "Unificada",
            "image": IMAGEN_UNIFICADA,
            "groups": subgrupos_unificada,
        }
    ]

    for cfg in LISTAS_CONFIG:
        lid = cfg["id"]
        nombre = cfg["nombre"]
        carpeta_lista = cfg["carpeta"]
        codigo = cfg["code"]
        nombre_vigente = f"{carpeta_lista}_{codigo}"

        antiguas_lista = _construir_items_antiguas_m3u(
            carpeta=CARPETA_SNAPSHOTS_M3U / carpeta_lista,
            prefijo=carpeta_lista,
            ruta_web_rel=f"listas/snapshots/m3u/{carpeta_lista}",
            ahora=ahora,
        )

        subgrupos_lista: list[dict] = [
            {
                "name": f"Lista {lid} ({nombre})",
                "image": IMAGEN_CARPETA,
                "url": f"{RAW_BASE_REPO}/listas/vigentes/{urllib.parse.quote(nombre_vigente)}",
                "import": True,
            }
        ]
        if antiguas_lista:
            subgrupos_lista.append(
                {
                    "name": f"Antiguas ({len(antiguas_lista)})",
                    "image": IMAGEN_CARPETA,
                    "groups": antiguas_lista,
                }
            )

        groups.append(
            {
                "name": f"{lid} {nombre}",
                "image": IMAGEN_CARPETA,
                "groups": subgrupos_lista,
            }
        )

    ahora_es = ahora.astimezone(ZoneInfo("Europe/Madrid"))
    fecha_hora = ahora_es.strftime("%d/%m/%y %H:%M")
    return {
        "name": f"TEBASTV 3000 {fecha_hora}",
        "author": f"Actualizada {fecha_hora}",
        "image": IMAGEN_UNIFICADA,
        "groups": groups,
    }


def main() -> None:
    print(f"Raíz del repositorio: {REPO_ROOT}")
    print(f"Usando logos desde: {ARCHIVO_LOGOS}")

    logos_previos = cargar_logos_json(ARCHIVO_LOGOS)
    orden_grupos_guardado = cargar_orden_grupos(ARCHIVO_ORDEN_GRUPOS)
    if not orden_grupos_guardado and logos_previos:
        vistos_g: list[str] = []
        for entry in logos_previos:
            if isinstance(entry, dict):
                g_e = str(entry.get("group_title") or "").strip()
                if g_e and g_e not in vistos_g:
                    vistos_g.append(g_e)
        orden_grupos_guardado = vistos_g
    orden_grupos_map = {_norm_grupo_key(g): i for i, g in enumerate(orden_grupos_guardado)}
    por_hash, por_exacto, por_norm, lista_ordenada = construir_indices_logos(logos_previos)

    ahora_utc = datetime.datetime.now(datetime.timezone.utc)
    timestamp_archivo = ahora_utc.strftime("%Y-%m-%d_%H-%M-%S")
    fecha_now = ahora_utc.strftime("%Y-%m-%d %H:%M:%S UTC")

    canales_recolectados: list[dict] = []
    snapshots_json_creados: list[str] = []
    backups_m3u_creados = 0

    for cfg in LISTAS_CONFIG:
        lid = cfg["id"]
        nombre = cfg["nombre"]
        carpeta_lista = cfg["carpeta"]
        codigo = cfg["code"]
        etiqueta_lista = f"{lid} {nombre}"

        canales_lista, payload_original = descargar_lista_web(cfg)
        print(f"[{etiqueta_lista}] -> {len(canales_lista)} canales")

        if not canales_lista:
            continue

        snap_ruta = guardar_backup_json_original(
            carpeta_snapshot=carpeta_lista,
            contenido_json_original=payload_original if payload_original is not None else canales_lista,
            timestamp_str=timestamp_archivo,
        )
        snapshots_json_creados.append(snap_ruta)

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

    if not canales_recolectados:
        print("AVISO: No se obtuvieron canales de la web en esta ejecución. Se mantienen las listas y backups actuales.")
        return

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
        carpeta_snapshot="3000_UNIFICADA",
        contenido_json_original=json_original_unificada,
        timestamp_str=timestamp_archivo,
    )
    snapshots_json_creados.append(snap_unificada)

    entradas_unificadas: list[tuple[tuple, dict, dict]] = []

    for idx_rec, item in enumerate(canales_recolectados):
        raw = item["canal_raw"]
        ace_id = item["acestream_id"]
        grupo_lista = item["group_title_lista"]
        lista_origen = item["lista_origen"]

        cfg_canal = buscar_config_canal(raw, ace_id, por_hash, por_exacto, por_norm, lista_ordenada)

        es_manual = bool(cfg_canal.get("manual") or cfg_canal.get("bloqueado_manual"))
        activo = bool(cfg_canal.get("activo", True)) if "activo" in cfg_canal else True
        if not activo:
            continue

        grupo_final = (
            str(cfg_canal.get("group_title") or "").strip()
            if es_manual and str(cfg_canal.get("group_title") or "").strip()
            else str(cfg_canal.get("group_title") or grupo_lista or "SIN ASIGNAR").strip()
        ) or "SIN ASIGNAR"
        logo_url = str(cfg_canal.get("logo") or "").strip()
        tvg_id = str(cfg_canal.get("tvg-id") or cfg_canal.get("tvg_id") or "").strip()

        exact_match = por_exacto.get(limpiar_emoticonos(raw).lower())
        if exact_match:
            grupo_final = (
                str(exact_match.get("group_title") or "").strip()
                or grupo_final
            )
            logo_url = str(exact_match.get("logo") or logo_url or "").strip()
            tvg_id = str(exact_match.get("tvg-id") or exact_match.get("tvg_id") or tvg_id or "").strip()
            nombre_base_cfg = str(exact_match.get("canal_estandarizado") or "").strip()
            nombre_base_limpio = formar_nombre_final(nombre_base_cfg or sugerir_nombre_estandar(raw), raw=raw, ace_id="")
        else:
            grupo_final = grupo_final if grupo_final != "SIN ASIGNAR" else sugerir_categoria_estandar(raw, grupo_lista)
            nombre_base_cfg = str(cfg_canal.get("canal_estandarizado") or "").strip()
            nombre_base_limpio = formar_nombre_final(nombre_base_cfg or sugerir_nombre_estandar(raw), raw=raw, ace_id="")

        nombre_unificada = formar_nombre_final(nombre_base_limpio, raw=raw, ace_id=ace_id)

        rank_grupo = orden_grupos_map.get(grupo_final, 999999)
        canal_num_val = cfg_canal.get("canal_num")
        try:
            canal_num_ord = int(canal_num_val) if canal_num_val not in (None, "") else 999999
        except Exception:
            canal_num_ord = 999999
        orden_logos = cfg_canal.get("_orden_logos")
        if orden_logos is not None:
            clave_orden = (0, rank_grupo, canal_num_ord, orden_logos, idx_rec)
        else:
            clave_orden = (1, rank_grupo, canal_num_ord, 999999, idx_rec)

        codigo_lista = str(item.get("codigo_lista") or cfg_canal.get("codigo_lista") or "").strip()

        entrada_m3u = {
            "nombre_unificada": nombre_unificada,
            "grupo_final": grupo_final,
            "logo_url": logo_url,
            "tvg_id": tvg_id,
            "ace_id": ace_id,
            "origin_list": codigo_lista,
        }

        entrada_logo = {
            **{k: v for k, v in cfg_canal.items() if not str(k).startswith("_") and k not in {
                "canal_raw", "canal_estandarizado", "group_title", "logo",
                "acestream_id", "lista_origen", "activo"
            }},
            "canal_raw": raw,
            "canal_estandarizado": nombre_base_limpio,
            "group_title": grupo_final,
            "logo": logo_url,
            "acestream_id": ace_id,
            "lista_origen": lista_origen,
            "codigo_lista": codigo_lista or str(cfg_canal.get("codigo_lista") or "").strip(),
            "activo": True,
        }
        if tvg_id:
            entrada_logo["tvg-id"] = tvg_id

        entradas_unificadas.append((clave_orden, entrada_m3u, entrada_logo))

    entradas_unificadas.sort(key=lambda x: x[0])

    lineas_m3u = ["#EXTM3U", ""]
    logos_actualizados: list[dict] = []
    vistos_hash: set[str] = set()

    for _, m3u_info, logo_info in entradas_unificadas:
        ace_clave = m3u_info["ace_id"].lower()
        if ace_clave in vistos_hash:
            continue
        vistos_hash.add(ace_clave)

        atributos = []
        if m3u_info["tvg_id"]:
            atributos.append(f'tvg-id="{m3u_info["tvg_id"]}"')
        if m3u_info["logo_url"]:
            atributos.append(f'tvg-logo="{m3u_info["logo_url"]}"')
        origin_val = str(m3u_info.get("origin_list") or "").strip()
        if origin_val:
            atributos.append(f'origin-list="{origin_val}"')
        atributos.append(f'group-title="{m3u_info["grupo_final"]}"')
        attrs_str = (" " + " ".join(atributos)) if atributos else ""

        lineas_m3u.append(f'#EXTINF:-1{attrs_str},{m3u_info["nombre_unificada"]}')
        lineas_m3u.append(f'acestream://{m3u_info["ace_id"]}')

        if logo_info is not None:
            logo_con_num = {**logo_info, "canal_num": len(logos_actualizados) + 1}
            logos_actualizados.append(logo_con_num)

    # Conservar historial de entradas previas no presentes en la tanda actual
    for entry in logos_previos:
        if not isinstance(entry, dict):
            continue
        h_prev = limpiar_hash(entry.get("acestream_id") or entry.get("hash") or entry.get("url") or "")
        es_manual_prev = bool(entry.get("manual") or entry.get("bloqueado_manual"))
        if h_prev and h_prev not in vistos_hash:
            vistos_hash.add(h_prev)
            if es_manual_prev:
                logos_actualizados.append(dict(entry))
            else:
                logos_actualizados.append({**entry, "activo": False})
        elif not h_prev and es_manual_prev:
            logos_actualizados.append(dict(entry))

    contenido_unificado = "\n".join(lineas_m3u) + "\n"

    if guardar_m3u_con_backup_anterior(
        ruta_vigente=CARPETA_VIGENTES / "3000_UNIFICADA",
        carpeta_backup_m3u=CARPETA_SNAPSHOTS_M3U / "3000_UNIFICADA",
        prefijo_backup="3000_UNIFICADA",
        nuevo_contenido=contenido_unificado,
        timestamp_str=timestamp_archivo,
    ):
        backups_m3u_creados += 1

    ARCHIVO_INDEX_VIGENTE.parent.mkdir(parents=True, exist_ok=True)
    contenido_index = json.dumps(construir_index_3000(ahora_utc), indent=2, ensure_ascii=False) + "\n"
    ARCHIVO_INDEX_VIGENTE.write_text(contenido_index, encoding="utf-8")
    actualizar_fecha_archivo_000(ahora_utc)

    ARCHIVO_LOGOS.parent.mkdir(parents=True, exist_ok=True)
    with open(ARCHIVO_LOGOS, "w", encoding="utf-8") as f:
        json.dump(logos_actualizados, f, ensure_ascii=False, indent=2)
        f.write("\n")

    with open(ARCHIVO_CHANGELOG, "w", encoding="utf-8") as f:
        f.write("# Registro 3000_UNIFICADA\n\n")
        f.write(f"- **Actualizado:** {fecha_now}\n")
        f.write("- **Index vigente actualizado:** `listas/vigentes/3000`\n")
        f.write(f"- **Entradas publicadas en 3000_UNIFICADA:** {max(0, (len(lineas_m3u) - 2) // 2)}\n")
        f.write(f"- **Backups JSON originales:** `listas/snapshots/json/<carpeta>/{timestamp_archivo}.json`\n")
        f.write(f"- **Backups M3U anteriores:** `listas/snapshots/m3u/<carpeta>/<nombre>_{timestamp_archivo}.m3u` ({backups_m3u_creados} creados)\n")
        f.write(f"- **Snapshots JSON generados en esta ejecución:** {len(snapshots_json_creados)}\n")
        f.write("- **Regla de publicación:** Ordenado según `logos_3000.json`, deduplicado por `acestream_id`, nombres normalizados y con los 4 últimos caracteres del ID.\n")


if __name__ == "__main__":
    main()
