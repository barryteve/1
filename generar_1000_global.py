from pathlib import Path
from datetime import datetime
import urllib.parse
import unicodedata
import json
import re
from patchright.sync_api import sync_playwright

BASE_DIR = Path(__file__).resolve().parent
ARCHIVO_1000 = BASE_DIR / "1000"
ARCHIVO_UNIFICADA = BASE_DIR / "1000_UNIFICADA"
ARCHIVO_CANALES_UNICOS = BASE_DIR / "CANALES_UNICOS"
ARCHIVO_LOGOS = BASE_DIR / "logos.json"
CARPETA_ANTIGUAS_BASE = BASE_DIR / "antiguas"
CARPETA_ANTIGUAS_UNIFICADA = CARPETA_ANTIGUAS_BASE / "1000_UNIFICADA"
CHANGELOG_FILE = BASE_DIR / "CHANGELOG_1000.md"
GRUPO_POR_DEFECTO = "GENERAL"

IMAGEN_CARPETA = "https://www.softzone.es/app/uploads-softzone.es/2020/07/ace-stream.jpg"
RAW_BASE_REPO = "https://raw.githubusercontent.com/barryteve/1/main"
BASE_MYLINKPASTE = "https://test.bytokyo.dpdns.org"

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
        "Δ": "A",
        "Λ": "A",
        "Γ": "R",
        "Ξ": "E",
        "Σ": "S",
        "Φ": "O",
        "Ψ": "PS",
        "Ω": "O",
        "Ŋ": "N",
        "Ѳ": "O",
        "⟆": "S",
        "—>": " ",
        "->": " ",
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


def _clave_logo(texto: str) -> str:
    limpio = limpiar_emoticonos(str(texto or "")).lower()
    limpio = re.sub(r"[^\w\s+]", " ", limpio, flags=re.UNICODE)
    return re.sub(r"\s+", " ", limpio).strip()


def normalizar_grupo(grupo: str) -> str:
    limpio = limpiar_emoticonos(grupo)
    limpio = re.sub(r"[^\w\s-]", "", limpio, flags=re.UNICODE)
    limpio = re.sub(r"\s+", " ", limpio).strip()
    if not limpio:
        return GRUPO_POR_DEFECTO
    return limpio.upper().replace(" ", "_")


def _extraer_grupo_de_entrada_logo(elem: dict) -> str:
    for clave in ("group", "group-title", "group_title", "groupTitle", "grupo", "category", "categoria", "seccion", "section"):
        val = elem.get(clave)
        if val is not None and str(val).strip():
            return normalizar_grupo(str(val))
    return ""


def cargar_mapa_logos(ruta_logos: Path = ARCHIVO_LOGOS) -> tuple[dict[str, dict], dict[str, dict]]:
    por_exacto: dict[str, dict] = {}
    por_normalizado: dict[str, dict] = {}

    if not ruta_logos.exists():
        print(f"AVISO: No se encontró '{ruta_logos.name}'. Se creará con los nuevos canales.")
        return por_exacto, por_normalizado

    try:
        datos = json.loads(ruta_logos.read_text(encoding="utf-8"))
    except Exception as e:
        print(f"AVISO: No se pudo leer '{ruta_logos.name}': {e}")
        return por_exacto, por_normalizado

    if isinstance(datos, dict):
        lista_plana: list[dict] = []
        for k, v in datos.items():
            if isinstance(v, list):
                grupo_clave = "" if str(k).lower() in CLAVES_CONTENEDOR else normalizar_grupo(str(k))
                for item in v:
                    if isinstance(item, dict):
                        copia = dict(item)
                        if grupo_clave and not _extraer_grupo_de_entrada_logo(copia):
                            copia["group"] = grupo_clave
                        lista_plana.append(copia)
        datos = lista_plana

    if not isinstance(datos, list):
        return por_exacto, por_normalizado

    grupo_heredado = ""
    orden_grupos: list[str] = []
    por_grupo_items: dict[str, list[dict]] = {}

    for elem in datos:
        if not isinstance(elem, dict):
            continue
        raw = str(elem.get("canal_raw") or elem.get("name") or elem.get("title") or "").strip()
        std = str(elem.get("canal_estandarizado") or raw).strip()
        logo = str(elem.get("logo") or "").strip()
        grupo_elem = _extraer_grupo_de_entrada_logo(elem)
        if grupo_elem:
            grupo_heredado = grupo_elem
        grupo_final = grupo_elem or grupo_heredado or "SIN_ASIGNAR"

        if not raw and not std:
            continue

        if grupo_final not in por_grupo_items:
            orden_grupos.append(grupo_final)
            por_grupo_items[grupo_final] = []

        por_grupo_items[grupo_final].append({
            "raw": raw,
            "std": std or raw,
            "logo": logo,
            "grupo": grupo_final,
        })

    # Reconstruir respetando estrictamente el orden de grupos y canales del JSON
    orden_global = 0
    for grp in orden_grupos:
        for entry in por_grupo_items[grp]:
            info = {
                "nombre": entry["std"],
                "logo": entry["logo"],
                "grupo": entry["grupo"],
                "orden": orden_global,
            }
            orden_global += 1

            if entry["raw"] and entry["raw"] not in por_exacto:
                por_exacto[entry["raw"]] = info
            if entry["std"] and entry["std"] not in por_exacto:
                por_exacto[entry["std"]] = info

            for texto_clave in (entry["raw"], entry["std"]):
                clave = _clave_logo(texto_clave)
                if clave and clave not in por_normalizado:
                    por_normalizado[clave] = info

    return por_exacto, por_normalizado


def registrar_nuevos_canales_en_logos_json(
    canales_globales: list[dict],
    mapa_logos: tuple[dict[str, dict], dict[str, dict]],
    ruta_logos: Path = ARCHIVO_LOGOS,
) -> int:
    por_exacto, por_normalizado = mapa_logos

    datos_actuales: list[dict] = []
    if ruta_logos.exists():
        try:
            contenido = json.loads(ruta_logos.read_text(encoding="utf-8"))
            if isinstance(contenido, list):
                datos_actuales = contenido
        except Exception as e:
            print(f"AVISO: No se pudo leer '{ruta_logos.name}' para añadir nuevos canales: {e}")
            return 0

    claves_vistas_en_json: set[str] = set()
    raws_vistos_en_json: set[str] = set()
    for elem in datos_actuales:
        if not isinstance(elem, dict):
            continue
        r = str(elem.get("canal_raw") or elem.get("name") or elem.get("title") or "").strip()
        s = str(elem.get("canal_estandarizado") or r).strip()
        if r:
            raws_vistos_en_json.add(r)
            claves_vistas_en_json.add(_clave_logo(r))
        if s:
            raws_vistos_en_json.add(s)
            claves_vistas_en_json.add(_clave_logo(s))

    nuevos_agregados = 0
    for item in canales_globales:
        raw = str(item.get("title_raw") or item.get("title") or "").strip()
        if not raw or _es_hash(raw):
            continue

        clave = _clave_logo(raw)
        ya_existe = (
            raw in por_exacto
            or raw in raws_vistos_en_json
            or (clave and (clave in por_normalizado or clave in claves_vistas_en_json))
        )
        if ya_existe:
            continue

        datos_actuales.append({
            "canal_raw": raw,
            "canal_estandarizado": raw,
            "group_title": "SIN ASIGNAR",
            "logo": "",
        })
        raws_vistos_en_json.add(raw)
        if clave:
            claves_vistas_en_json.add(clave)
        nuevos_agregados += 1

    if nuevos_agregados > 0:
        ruta_logos.write_text(
            json.dumps(datos_actuales, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        print(f"Se añadieron {nuevos_agregados} canales nuevos a '{ruta_logos.name}' con grupo 'SIN ASIGNAR'.")

    return nuevos_agregados


def resolver_info_logo(
    titulo_actual: str,
    titulo_raw: str,
    mapa_logos: tuple[dict[str, dict], dict[str, dict]] | None,
) -> dict:
    nombre_base = str(titulo_actual or titulo_raw or "").strip()
    if not mapa_logos:
        return {"nombre": nombre_base, "logo": "", "grupo": "", "orden": None}

    por_exacto, por_normalizado = mapa_logos
    for candidato in (titulo_raw, titulo_actual):
        cand = str(candidato or "").strip()
        if cand in por_exacto:
            entry = por_exacto[cand]
            return {
                "nombre": entry["nombre"] or nombre_base,
                "logo": entry["logo"],
                "grupo": entry.get("grupo", ""),
                "orden": entry.get("orden"),
            }

    for candidato in (titulo_raw, titulo_actual):
        clave = _clave_logo(candidato)
        if clave and clave in por_normalizado:
            entry = por_normalizado[clave]
            return {
                "nombre": entry["nombre"] or nombre_base,
                "logo": entry["logo"],
                "grupo": entry.get("grupo", ""),
                "orden": entry.get("orden"),
            }

    return {"nombre": nombre_base, "logo": "", "grupo": "", "orden": None}


def resolver_nombre_y_logo(
    titulo_actual: str,
    titulo_raw: str,
    mapa_logos: tuple[dict[str, dict], dict[str, dict]] | None,
) -> tuple[str, str]:
    info = resolver_info_logo(titulo_actual, titulo_raw, mapa_logos)
    return info["nombre"], info["logo"]


def clasificar_grupo_unificado(item: dict) -> str:
    titulo = str(item.get("title_raw") or item.get("title") or item.get("name") or "").upper()
    grupo_orig = normalizar_grupo(item.get("group") or "")

    if any(k in titulo for k in ("HYPERMOTION", "PRIMERA FEDERACIÓN", "PRIMERA FEDERACION", "RFEF")):
        return "HYPERMOTION"
    if any(k in titulo for k in ("CAMPEONES", "CHAMPIONS")):
        return "LIGA_DE_CAMPEONES"
    if any(k in titulo for k in ("LALIGA", "LA LIGA")):
        return "LA_LIGA"

    if any(k in titulo for k in ("F1", "FORMULA 1", "FÓRMULA 1", "MOTOGP", "MOTO GP")):
        return "F1_Y_MOTOR"
    if "DAZN" in titulo:
        return "DAZN"

    if any(k in titulo for k in ("BALONCESTO", "NBA", "EUROLIGA", "ACB")):
        return "BALONCESTO"
    if "GOLF" in titulo:
        return "GOLF"
    if any(k in titulo for k in (
        "DEPORTES", "VAMOS", "EUROSPORT", "TELEDEPORTE", "TDP",
        "REAL MADRID TV", "ESPORT3", "BARÇA", "BETIS TV", "SEVILLA FC"
    )):
        if "DAZN" in grupo_orig and ("BALONCESTO" in grupo_orig or "NBA" in grupo_orig or "ACB" in grupo_orig):
            return "BALONCESTO"
        return "MOVISTAR_DEPORTES"

    if any(k in titulo for k in ("DOCUMENTAL", "CAZA Y PESCA", "NAT GEO", "DISCOVERY", "HISTORIA")):
        return "DOCUMENTALES"
    if any(k in titulo for k in (
        "CINE", "ESTRENOS", "ACCIÓN", "ACCION", "COMEDIA", "DRAMA", "CLÁSICOS", "CLASICOS",
        "INDIE", "HITS", "THRILLER", "ORIGINALES", "NAVIDAD", "TEMÁTICO", "TEMATICO",
        "AXN", "CALLE 13", "HBO", "WARNER", "STAR CHANNEL", "SYFY", "COSMO", "AMC"
    )):
        return "CINE_Y_SERIES"

    if any(k in titulo for k in (
        "LA 1", "LA 2", "ANTENA 3", "CUATRO", "TELECINCO", "LA SEXTA", "LASEXTA",
        "24 HORAS", "24H", "A PUNT", "TV3", "TELEMADRID", "CANAL SUR", "ETB",
        "MOVISTAR PLUS", "M+ PLUS", "M+ 0", "MOVISTAR 0"
    )):
        return "TDT_Y_GENERALISTAS"

    grupos_ignorar = {
        "GENERAL", "SUBLINKS", "ELCANO", "MAMANDURRIAS", "SHICKAT", "ORDÓÑEZ", "ORDONEZ",
        "NANOSTREAMS", "EUPHORBIA", "MATTEO", "LUCASTOKYO", "LUCASTOKYO_UNIFICADO",
        "EUPHORBIA_CHAMPION", "EUPHORBIA_F1", "EUPHORBIA_MOTOGP", "AYUDANOS"
    }
    if grupo_orig and grupo_orig not in grupos_ignorar:
        return grupo_orig

    return "GENERAL"


def homogeneizar_grupo_lista(item: dict, es_unificada: bool = False, grupo_logo: str = "") -> str:
    if es_unificada:
        if grupo_logo:
            return normalizar_grupo(grupo_logo)
        return normalizar_grupo(clasificar_grupo_unificado(item))
    return normalizar_grupo(item.get("group") or GRUPO_POR_DEFECTO)


def _normalizar_nombre_orden(titulo: str) -> str:
    limpio = limpiar_emoticonos(str(titulo or ""))
    limpio = re.sub(r"[^\w\s+]", " ", limpio, flags=re.UNICODE)
    limpio = re.sub(r"\s+", " ", limpio).strip().lower()
    return limpio


def prioridad_canal(item: dict) -> tuple[int, str, str]:
    titulo = str(item.get("title") or item.get("name") or "").strip()
    grupo = str(item.get("group") or item.get("group-title") or item.get("group_title") or "").strip()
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


def _parsear_texto_m3u(texto: str, grupo_default: str = GRUPO_POR_DEFECTO) -> list[dict]:
    canales: list[dict] = []
    vistos: set[str] = set()
    titulo_pendiente = ""
    grupo_pendiente = grupo_default
    tvg_id_pendiente = ""

    for linea_raw in str(texto or "").splitlines():
        linea = linea_raw.strip()
        if not linea:
            continue
        if linea.startswith("#EXTINF"):
            m_grupo = re.search(r'group-title="([^"]*)"', linea, flags=re.IGNORECASE)
            if m_grupo and m_grupo.group(1).strip():
                grupo_pendiente = normalizar_grupo(m_grupo.group(1))
            m_tvg = re.search(r'tvg-id="([^"]*)"', linea, flags=re.IGNORECASE)
            tvg_id_pendiente = m_tvg.group(1).strip() if m_tvg else ""
            if "," in linea:
                titulo_pendiente = linea.split(",", 1)[1].strip()
        elif not linea.startswith("#"):
            if ":" in linea and not linea.lower().startswith(("acestream://", "http://", "https://")):
                posible_nombre, resto = linea.split(":", 1)
                h = limpiar_hash(resto)
                if h and h not in vistos:
                    vistos.add(h)
                    raw_t = posible_nombre.strip() or titulo_pendiente or h
                    canales.append({
                        "title_raw": raw_t,
                        "title": raw_t,
                        "hash": h,
                        "group": grupo_pendiente,
                        "logo": "",
                        "tvg_id": tvg_id_pendiente,
                    })
                    titulo_pendiente = ""
                    continue

            h = limpiar_hash(linea)
            if h and h not in vistos:
                vistos.add(h)
                raw_t = titulo_pendiente or h
                canales.append({
                    "title_raw": raw_t,
                    "title": raw_t,
                    "hash": h,
                    "group": grupo_pendiente,
                    "logo": "",
                    "tvg_id": tvg_id_pendiente,
                })
            titulo_pendiente = ""
            grupo_pendiente = grupo_default
            tvg_id_pendiente = ""
    return canales


def _extraer_desde_estructura_json(obj, grupo_actual: str = GRUPO_POR_DEFECTO) -> list[dict]:
    canales: list[dict] = []
    if isinstance(obj, str):
        if "#EXTM3U" in obj or "#EXTINF" in obj or "acestream://" in obj:
            return _parsear_texto_m3u(obj, grupo_actual)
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
                        "title_raw": titulo_crudo,
                        "title": titulo_crudo,
                        "hash": h,
                        "group": normalizar_grupo(nombre_cat),
                        "logo": "",
                        "tvg_id": str(elem.get("tvg_id") or ""),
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
                            "title_raw": k_str,
                            "title": k_str,
                            "hash": h_kv,
                            "group": normalizar_grupo(nombre_cat_dict),
                            "logo": "",
                            "tvg_id": "",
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
                    "title_raw": nombre_directo,
                    "title": nombre_directo,
                    "hash": h_directo,
                    "group": normalizar_grupo(cat_dir),
                    "logo": "",
                    "tvg_id": str(obj.get("tvg_id") or ""),
                })
                return canales

        for clave, valor in obj.items():
            clave_str = str(clave).strip()
            if isinstance(valor, str):
                if "#EXTM3U" in valor or "#EXTINF" in valor:
                    canales.extend(_parsear_texto_m3u(valor, grupo_para_hijos))
                elif limpiar_hash(valor) and clave_str.lower() not in CLAVES_URL_HASH:
                    h_kv = limpiar_hash(valor)
                    canales.append({
                        "title_raw": clave_str,
                        "title": clave_str,
                        "hash": h_kv,
                        "group": normalizar_grupo(grupo_para_hijos),
                        "logo": "",
                        "tvg_id": "",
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
        h = limpiar_hash(c.get("hash") or "")
        if not h or h in vistos:
            continue
        vistos.add(h)
        unicos.append({**c, "hash": h})
    return unicos


def _parsear_cuerpo_respuesta(cuerpo: str, codigo_debug: str = "") -> list[dict]:
    texto = str(cuerpo or "").strip()
    if not texto:
        return []
    try:
        parsed = json.loads(texto)
        extraidos = _extraer_desde_estructura_json(parsed, GRUPO_POR_DEFECTO)
        if extraidos:
            dedup = _deduplicar_canales(extraidos)
            if codigo_debug and all(_es_hash(c.get("title_raw", "")) for c in dedup):
                print(f"  [DEBUG JSON {codigo_debug}] Muestra sin nombres: {texto[:300]}")
            return dedup
    except Exception:
        pass

    if "#EXTM3U" in texto or "#EXTINF" in texto or "acestream://" in texto:
        return _parsear_texto_m3u(texto, GRUPO_POR_DEFECTO)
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


def construir_m3u(
    canales: list[dict],
    es_unificada: bool = False,
    mapa_logos: tuple[dict[str, dict], dict[str, dict]] | None = None,
) -> list[str]:
    canales_procesados = []
    for idx_entrada, item in enumerate(canales):
        h = limpiar_hash(item.get("hash") or item.get("url") or "")
        titulo_raw = str(item.get("title_raw") or item.get("title") or item.get("name") or "").strip()
        if not titulo_raw or _es_hash(titulo_raw):
            titulo_raw = str(item.get("title") or "").strip() or h

        item_con_raw = {**item, "title_raw": titulo_raw, "hash": h}
        info_logo = resolver_info_logo(titulo_raw, titulo_raw, mapa_logos)
        nombre_final = info_logo["nombre"]
        logo_final = info_logo["logo"]
        grupo_logo = info_logo["grupo"] if es_unificada else ""
        orden_logo = info_logo["orden"]

        grupo_resuelto = homogeneizar_grupo_lista(
            item_con_raw,
            es_unificada=es_unificada,
            grupo_logo=grupo_logo,
        )

        if es_unificada:
            if orden_logo is not None:
                orden_resuelto = (0, orden_logo, _normalizar_nombre_orden(nombre_final), idx_entrada)
            else:
                prio_base = prioridad_canal({**item_con_raw, "title": nombre_final, "group": grupo_resuelto})
                orden_resuelto = (1, prio_base[0], prio_base[1], idx_entrada)
        else:
            orden_resuelto = prioridad_canal({**item_con_raw, "title": nombre_final, "group": grupo_resuelto})

        canales_procesados.append({
            **item_con_raw,
            "title": nombre_final,
            "group": grupo_resuelto,
            "logo": logo_final,
            "_orden": orden_resuelto,
        })

    canales_ordenados = sorted(canales_procesados, key=lambda x: x["_orden"])
    lineas: list[str] = ["#EXTM3U"]
    vistos_hash: set[str] = set()

    for item in canales_ordenados:
        titulo = str(item.get("title") or "").strip()
        if not titulo:
            continue
        tvg_id = str(item.get("tvg_id") or "").strip()
        grupo = str(item.get("group") or GRUPO_POR_DEFECTO).strip() or GRUPO_POR_DEFECTO
        logo = str(item.get("logo") or "").strip()
        h = limpiar_hash(item.get("hash") or item.get("url") or "")
        if not h or h in vistos_hash:
            continue
        vistos_hash.add(h)

        tvg_name_seguro = titulo.replace('"', "'")
        tvg_logo_seguro = logo.replace('"', "%22")
        lineas.append(
            f'#EXTINF:-1 tvg-id="{tvg_id}" '
            f'tvg-name="{tvg_name_seguro}" '
            f'tvg-logo="{tvg_logo_seguro}" '
            f'group-title="{grupo}",{titulo}'
        )
        lineas.append(f"acestream://{h}")
    return lineas


def guardar_lista_canales_unicos(
    canales_globales: list[dict],
    mapa_logos: tuple[dict[str, dict], dict[str, dict]] | None = None,
) -> int:
    nombres_unicos: set[str] = set()
    for item in canales_globales:
        raw = str(item.get("title_raw") or item.get("title") or "").strip()
        nombre, _ = resolver_nombre_y_logo(raw, raw, mapa_logos)
        nombre_final = (nombre or raw).strip()
        if nombre_final and not _es_hash(nombre_final):
            nombres_unicos.add(nombre_final)

    ordenados = sorted(
        nombres_unicos,
        key=lambda n: (_normalizar_nombre_orden(n), n.lower()),
    )
    ARCHIVO_CANALES_UNICOS.write_text(
        "\n".join(ordenados) + ("\n" if ordenados else ""),
        encoding="utf-8",
    )
    return len(ordenados)


def archivar_si_cambia(archivo_salida: Path, nuevo_contenido: str, carpeta_destino: Path, prefijo: str, marca_tiempo: str) -> None:
    if archivo_salida.exists():
        anterior = archivo_salida.read_text(encoding="utf-8", errors="replace")
        if anterior != nuevo_contenido:
            carpeta_destino.mkdir(parents=True, exist_ok=True)
            destino_backup = carpeta_destino / f"{prefijo}_{marca_tiempo}"
            contador = 1
            while destino_backup.exists():
                destino_backup = carpeta_destino / f"{prefijo}_{marca_tiempo}_{contador}"
                contador += 1
            archivo_salida.rename(destino_backup)
            print(f"Archivo anterior movido a '{destino_backup.relative_to(BASE_DIR)}'.")
    archivo_salida.write_text(nuevo_contenido, encoding="utf-8")


def guardar_lista_individual(
    ruta_lista: Path,
    canales: list[dict],
    marca_tiempo: str,
    mapa_logos: tuple[dict[str, dict], dict[str, dict]] | None = None,
) -> None:
    lineas = construir_m3u(canales, es_unificada=False, mapa_logos=mapa_logos)
    if len(lineas) > 1:
        contenido = "\n".join(lineas) + "\n"
        carpeta_antiguas = CARPETA_ANTIGUAS_BASE / ruta_lista.name
        archivar_si_cambia(ruta_lista, contenido, carpeta_antiguas, ruta_lista.name, marca_tiempo)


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


def _construir_items_antiguas(carpeta: Path, prefijo: str, ruta_web_rel: str, ahora: datetime) -> list[dict]:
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

    return [
        {
            "name": titulo,
            "image": IMAGEN_CARPETA,
            "url": url_raw,
            "import": True,
        }
        for _, titulo, url_raw in entradas
    ]


def _construir_bloque_lista(
    titulo_grupo: str,
    nombre_actual: str,
    archivo_rel: str,
    carpeta_antiguas: Path,
    prefijo_antiguas: str,
    ruta_web_antiguas: str,
    ahora: datetime,
) -> dict:
    items_antiguas = _construir_items_antiguas(carpeta_antiguas, prefijo_antiguas, ruta_web_antiguas, ahora)
    subgrupos: list[dict] = [
        {
            "name": nombre_actual,
            "image": IMAGEN_CARPETA,
            "url": f"{RAW_BASE_REPO}/{archivo_rel}",
            "import": True,
        }
    ]
    if items_antiguas:
        subgrupos.append({
            "name": f"Antiguas ({len(items_antiguas)})",
            "image": IMAGEN_CARPETA,
            "groups": items_antiguas,
        })

    return {
        "name": titulo_grupo,
        "image": IMAGEN_CARPETA,
        "groups": subgrupos,
    }


def construir_json_1000(ahora: datetime) -> dict:
    groups = [
        _construir_bloque_lista(
            titulo_grupo="1000 Unificada Global (11 Listas)",
            nombre_actual="Lista Unificada Global",
            archivo_rel="1000_UNIFICADA",
            carpeta_antiguas=CARPETA_ANTIGUAS_UNIFICADA,
            prefijo_antiguas="1000_UNIFICADA",
            ruta_web_antiguas="antiguas/1000_UNIFICADA",
            ahora=ahora,
        )
    ]

    for cfg in LISTAS_CONFIG:
        lid = cfg["id"]
        nombre = cfg["nombre"]
        groups.append(
            _construir_bloque_lista(
                titulo_grupo=f"{lid} {nombre}",
                nombre_actual=f"Lista {lid} ({nombre})",
                archivo_rel=lid,
                carpeta_antiguas=CARPETA_ANTIGUAS_BASE / lid,
                prefijo_antiguas=lid,
                ruta_web_antiguas=f"antiguas/{lid}",
                ahora=ahora,
            )
        )

    return {
        "name": "1000 · Mylinkpaste Index",
        "author": f"Actualizada {ahora.strftime('%d/%m/%y')}",
        "image": IMAGEN_CARPETA,
        "groups": groups,
    }


def main() -> None:
    ahora = datetime.now()
    marca_tiempo = ahora.strftime("%Y-%m-%d_%H-%M")
    mapa_logos = cargar_mapa_logos()
    canales_globales: list[dict] = []
    resumen_listas: list[str] = []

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
            codigo = cfg["code"]

            canales_lista = obtener_canales_codigo(page, codigo)
            print(f"[{lid} {nombre}] -> {len(canales_lista)} canales")
            resumen_listas.append(f"- **{lid} {nombre}** (`{codigo}`): **{len(canales_lista)}** canales")
            if canales_lista:
                guardar_lista_individual(BASE_DIR / lid, canales_lista, marca_tiempo, mapa_logos=mapa_logos)
                canales_globales.extend(canales_lista)

        browser.close()

    if not canales_globales:
        print("AVISO: No se obtuvieron canales en esta ejecución (posible bloqueo temporal o caída de la fuente). Se mantienen las listas actuales.")
        return

    nuevos_en_logos = registrar_nuevos_canales_en_logos_json(canales_globales, mapa_logos)
    if nuevos_en_logos > 0:
        mapa_logos = cargar_mapa_logos()

    lineas_unificadas = construir_m3u(
        canales_globales,
        es_unificada=True,
        mapa_logos=mapa_logos,
    )
    contenido_unificado = "\n".join(lineas_unificadas) + "\n"
    total_unificados = (len(lineas_unificadas) - 1) // 2

    archivar_si_cambia(
        ARCHIVO_UNIFICADA,
        contenido_unificado,
        CARPETA_ANTIGUAS_UNIFICADA,
        "1000_UNIFICADA",
        marca_tiempo,
    )

    total_nombres_unicos = guardar_lista_canales_unicos(canales_globales, mapa_logos=mapa_logos)

    nuevo_json = json.dumps(construir_json_1000(ahora), indent=2, ensure_ascii=False) + "\n"
    ARCHIVO_1000.write_text(nuevo_json, encoding="utf-8")

    fecha_legible = ahora.strftime("%Y-%m-%d %H:%M:%S")
    entrada_log = [
        f"## {fecha_legible} — Actualización global Index `1000`",
        f"- Canales únicos en `1000_UNIFICADA`: **{total_unificados}** (de {len(canales_globales)} totales)",
        f"- Nombres únicos de canal en `CANALES_UNICOS`: **{total_nombres_unicos}**",
        f"- Canales nuevos añadidos a `logos.json` (`SIN ASIGNAR`): **{nuevos_en_logos}**",
        *resumen_listas,
        "",
    ]
    CHANGELOG_FILE.write_text("\n".join(entrada_log) + "\n", encoding="utf-8")
    print(f"Index '1000', '1000_UNIFICADA' ({total_unificados} enlaces) y 'CANALES_UNICOS' ({total_nombres_unicos} nombres) actualizados.")


if __name__ == "__main__":
    main()
