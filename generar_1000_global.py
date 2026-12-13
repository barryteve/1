from pathlib import Path
from datetime import datetime
import urllib.parse
import unicodedata
import json
import re
from bs4 import BeautifulSoup
from patchright.sync_api import sync_playwright

BASE_DIR = Path(__file__).resolve().parent
ARCHIVO_1000 = BASE_DIR / "1000"
ARCHIVO_UNIFICADA = BASE_DIR / "1000_UNIFICADA"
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

CANALES_CANONICOS = [
    (r"\bDAZN\s*LALIGA\b", "DAZN LaLiga"),
    (r"\bDAZN\s*F1\b|\bDAZN\s*FORMULA\s*1\b", "DAZN F1"),
    (r"\bDAZN\s*MOTOGP\b|\bDAZN\s*MOTO\s*GP\b", "DAZN MotoGP"),
    (r"\bDAZN\s*BALONCESTO\b|\bDAZN\s*BASKET\b", "DAZN Baloncesto"),
    (r"\bLALIGA\s*HYPERMOTION\b|\bLIGA\s*HYPERMOTION\b|\bLALIGA\s*TV\s*HYPERMOTION\b|\bLALIGA\s*HYPER\b", "LaLiga Hypermotion"),
    (r"\bPRIMERA\s*FEDERACION\b|\bPRIMERA\s*FEDERACIÓN\b|\bRFEF\s*TV\b|\b1RFEF\b", "Primera Federación"),
    (r"\bLIGA\s*DE\s*CAMPEONES\b|\bM\+?\s*LIGA\s*DE\s*CAMPEONES\b|\bM\.?\s*LIGA\s*DE\s*CAMP(?:EONES)?\b", "M+ Liga de Campeones"),
    (r"\bM\+?\s*LALIGA\b|\bM\.?\s*LALIGA\b|\bMOVISTAR\s*LA\s*LIGA\b", "M+ LaLiga"),
    (r"\bM\+?\s*DEPORTES\b|\bM\.?\s*DEPORTES\b|\bMOVISTAR\s*DEPORTES\b", "M+ Deportes"),
    (r"\bM\+?\s*BALONCESTO\b|\bM\.?\s*BALONCESTO\b|\bMOVISTAR\s*BALONCESTO\b", "M+ Baloncesto"),
    (r"\bM\+?\s*VAMOS\b|\bMOVISTAR\s*VAMOS\b|\bVAMOS\b", "M+ Vamos"),
    (r"\bM\+?\s*GOLF\b|\bMOVISTAR\s*GOLF\b|\bGOLF\b", "M+ Golf"),
    (r"\bM\+?\s*ESTRENOS\b|\bMOVISTAR\s*ESTRENOS\b", "M+ Estrenos"),
    (r"\bM\+?\s*ACCION\b|\bMOVISTAR\s*ACCION\b", "M+ Acción"),
    (r"\bM\+?\s*COMEDIA\b|\bMOVISTAR\s*COMEDIA\b|\bMOVISTAR\s*CINE\s*COMEDIA\b", "M+ Comedia"),
    (r"\bM\+?\s*DRAMA\b|\bMOVISTAR\s*DRAMA\b", "M+ Drama"),
    (r"\bM\+?\s*DOCUMENTALES\b|\bMOVISTAR\s*DOCUMENTALES\b", "M+ Documentales"),
    (r"\bM\+?\s*ORIGINALES\b|\bMOVISTAR\s*ORIGINALES\b", "M+ Originales"),
    (r"\bM\+?\s*HITS\b|\bMOVISTAR\s*HITS\b|\bMOVISTAR\s*CINE\s*HITS\b", "M+ Hits"),
    (r"\bM\+?\s*INDIE\b|\bMOVISTAR\s*INDIE\b", "M+ Indie"),
    (r"\bM\+?\s*CLASICOS\b|\bMOVISTAR\s*CLASICOS\b", "M+ Clásicos"),
    (r"\bM\+?\s*0\b|\bMOVISTAR\s*PLUS\b|\bMOVISTAR\s*PLUS\+", "Movistar Plus+"),
    (r"\bEUROSPORT\s*1\b", "Eurosport 1"),
    (r"\bEUROSPORT\s*2\b", "Eurosport 2"),
    (r"\bTELEDEPORTE\b|\bTDP\b", "Teledeporte"),
    (r"\bREAL\s*MADRID\s*TV\b", "Real Madrid TV"),
    (r"\bESPORT\s*3\b|\bESPORT3\b", "Esport3"),
    (r"\bLA\s*1\b|\bLA\s*1\s*TVE\b", "La 1"),
    (r"\bLA\s*2\b", "La 2"),
    (r"\bANTENA\s*3\b", "Antena 3"),
    (r"\bCUATRO\b", "Cuatro"),
    (r"\bTELECINCO\b", "Telecinco"),
    (r"\bLA\s*SEXTA\b|\bLASEXTA\b", "La Sexta"),
    (r"\b24\s*HORAS\b|\b24H\b", "24 Horas"),
    (r"\bA\s*PUNT\b", "À Punt"),
    (r"\bTENNIS\s*CHANNEL\b", "Tennis Channel"),
    (r"\bUFC\s*FIGHT\s*PASS\b", "UFC Fight Pass"),
    (r"\bNBA\s*LEAGUE\s*PASS\b", "NBA League Pass"),
]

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


def _resolver_archivo_logos() -> Path:
    for candidato in ("logos.json", "LOGOS.JSON", "Logos.json"):
        ruta = BASE_DIR / candidato
        if ruta.exists():
            return ruta
    return BASE_DIR / "LOGOS.JSON"


LOGOS_FILE = _resolver_archivo_logos()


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


def _extraer_calidad(texto: str) -> str:
    s = texto.upper()
    if re.search(r"\b4K\b", s):
        return "4K"
    if re.search(r"\b(FHD|FHDP|1080|1080P)\b", s):
        return "1080p"
    if re.search(r"\b(720|720P)\b", s):
        return "720p"
    if re.search(r"\b(SD|SDP)\b", s):
        return "SD"
    return ""


def homogeneizar_nombre_canal(titulo: str) -> str:
    base = limpiar_emoticonos(titulo)
    if not base:
        return ""
    if re.fullmatch(r"[a-fA-F0-9]{40}", base):
        return base.lower()

    calidad = _extraer_calidad(base)

    sin_fuente = re.sub(r"\[[^\]]*\]", " ", base)
    sin_fuente = re.sub(r"\s*\*+\s*$", "", sin_fuente).strip()
    sin_fuente = re.sub(r"\s+", " ", sin_fuente).strip()

    clave_busqueda = re.sub(r"[^A-Z0-9+]+", " ", sin_fuente.upper()).strip()
    nombre_base = None
    for patron, canonico in CANALES_CANONICOS:
        if re.search(patron, clave_busqueda):
            nombre_base = canonico
            if not re.search(r"\s+\d+$", canonico):
                m_num = re.search(
                    patron + r"\s+(\d{1,2})\b",
                    re.sub(r"\b(4K|FHD|FHDP|1080P?|720P?|SDP?)\b", " ", clave_busqueda),
                )
                if m_num:
                    nombre_base = f"{canonico} {m_num.group(1)}"
            break

    if not nombre_base:
        limpio = re.sub(r"\b(4K|FHD|FHDP|1080P?|720P?|SDP?)\b", " ", sin_fuente, flags=re.IGNORECASE)
        limpio = re.sub(r"\s+", " ", limpio).strip(" -_")
        nombre_base = limpio if limpio else sin_fuente

    if calidad and calidad.lower() not in nombre_base.lower():
        return f"{nombre_base} {calidad}"
    return nombre_base


def limpiar_titulo(titulo: str) -> str:
    return homogeneizar_nombre_canal(titulo)


def _clave_logo(texto: str) -> str:
    s = limpiar_emoticonos(texto).upper()
    s = s.replace("M+", "M").replace("M.", "M").replace("MOVISTAR", "M")
    s = re.sub(r"\[[^\]]*\]|\([^)]*\)", " ", s)
    s = re.sub(
        r"\b(TR|DE|EL|SAT|FHD|FHDP|UHD|HD|SD|4K|1080P?|720P?|MULTIAUDIO|MULTIADUIO|SPAIN|ESP|TVE)\b",
        " ",
        s,
    )
    s = re.sub(r"\b0+(\d+)\b", r"\1", s)
    s = re.sub(r"[^A-Z0-9]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _familia_y_numero_logo(texto: str) -> tuple[str, str]:
    s = _clave_logo(texto)
    m_num = re.search(r"\b(\d{1,2})\b", s)
    num = m_num.group(1) if m_num else ""
    sin_num = re.sub(r"\b\d{1,2}\b", " ", s)
    sin_num = re.sub(r"\s+", " ", sin_num).strip()
    return (sin_num, num)


def cargar_mapa_logos() -> dict:
    ruta_logos = _resolver_archivo_logos()
    exactos: dict[str, str] = {}
    por_clave: dict[str, str] = {}
    por_familia_num: dict[tuple[str, str], str] = {}
    por_familia: dict[str, str] = {}

    if not ruta_logos.exists():
        print(f"AVISO: No se encontró archivo de logos en {BASE_DIR} (buscado: logos.json / LOGOS.JSON).")
        return {
            "exactos": exactos,
            "por_clave": por_clave,
            "por_familia_num": por_familia_num,
            "por_familia": por_familia,
        }

    try:
        data = json.loads(ruta_logos.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            for nombre, url in data.items():
                url_limpia = str(url or "").strip()
                if not url_limpia or not url_limpia.startswith(("http://", "https://")):
                    continue
                nombre_limpio = str(nombre or "").strip()
                if not nombre_limpio:
                    continue

                exactos[nombre_limpio.upper()] = url_limpia

                clave = _clave_logo(nombre_limpio)
                if clave and clave not in por_clave:
                    por_clave[clave] = url_limpia

                fam, num = _familia_y_numero_logo(nombre_limpio)
                if fam and num and (fam, num) not in por_familia_num:
                    por_familia_num[(fam, num)] = url_limpia
                if fam and fam not in por_familia:
                    por_familia[fam] = url_limpia

        print(f"Cargados {len(exactos)} logos desde '{ruta_logos.name}'.")
    except Exception as e:
        print(f"Error al leer '{ruta_logos.name}': {e}")

    return {
        "exactos": exactos,
        "por_clave": por_clave,
        "por_familia_num": por_familia_num,
        "por_familia": por_familia,
    }


def obtener_logo_canal(titulo_original: str, titulo_homogeneo: str, mapa_logos: dict) -> str:
    candidatos = [str(titulo_original or "").strip(), str(titulo_homogeneo or "").strip()]

    for cand in candidatos:
        if cand and cand.upper() in mapa_logos["exactos"]:
            return mapa_logos["exactos"][cand.upper()]

    for cand in candidatos:
        if not cand:
            continue
        clave = _clave_logo(cand)
        if clave in mapa_logos["por_clave"]:
            return mapa_logos["por_clave"][clave]

    for cand in candidatos:
        if not cand:
            continue
        fam, num = _familia_y_numero_logo(cand)
        if fam and num and (fam, num) in mapa_logos["por_familia_num"]:
            return mapa_logos["por_familia_num"][(fam, num)]

    for cand in candidatos:
        if not cand:
            continue
        fam, _ = _familia_y_numero_logo(cand)
        if fam and fam in mapa_logos["por_familia"]:
            return mapa_logos["por_familia"][fam]

    for cand in candidatos:
        clave_cand = _clave_logo(cand)
        if not clave_cand:
            continue
        for clave_logo, url in sorted(mapa_logos["por_clave"].items(), key=lambda x: len(x[0]), reverse=True):
            if len(clave_logo) >= 4 and clave_logo in clave_cand:
                return url

    return ""


def normalizar_grupo(grupo: str) -> str:
    limpio = limpiar_emoticonos(grupo)
    limpio = re.sub(r"[^\w\s-]", "", limpio, flags=re.UNICODE)
    limpio = re.sub(r"\s+", " ", limpio).strip()
    if not limpio:
        return GRUPO_POR_DEFECTO
    return limpio.upper().replace(" ", "_")


def clasificar_grupo_unificado(item: dict) -> str:
    titulo = str(item.get("title") or item.get("name") or "").upper()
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


def homogeneizar_grupo_lista(item: dict, es_unificada: bool = False) -> str:
    if es_unificada:
        return normalizar_grupo(clasificar_grupo_unificado(item))
    return normalizar_grupo(item.get("group") or GRUPO_POR_DEFECTO)


def _normalizar_nombre_orden(titulo: str) -> str:
    sin_prefijo = re.sub(r"^\d{2}\s+", "", str(titulo or ""))
    limpio = re.sub(r"[^\w\s+]", " ", sin_prefijo, flags=re.UNICODE)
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
    logo_pendiente = ""
    tvg_id_pendiente = ""

    for linea_raw in str(texto or "").splitlines():
        linea = linea_raw.strip()
        if not linea:
            continue
        if linea.startswith("#EXTINF"):
            m_grupo = re.search(r'group-title="([^"]*)"', linea, flags=re.IGNORECASE)
            if m_grupo and m_grupo.group(1).strip():
                grupo_pendiente = normalizar_grupo(m_grupo.group(1))
            m_logo = re.search(r'tvg-logo="([^"]*)"', linea, flags=re.IGNORECASE)
            logo_pendiente = m_logo.group(1).strip() if m_logo else ""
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
                        "title": limpiar_titulo(raw_t) or raw_t,
                        "hash": h,
                        "group": grupo_pendiente,
                        "logo": logo_pendiente,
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
                    "title": limpiar_titulo(raw_t) or raw_t,
                    "hash": h,
                    "group": grupo_pendiente,
                    "logo": logo_pendiente,
                    "tvg_id": tvg_id_pendiente,
                })
            titulo_pendiente = ""
            grupo_pendiente = grupo_default
            logo_pendiente = ""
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

                # Caso 1: Objeto categoría con sublistas ('sublinks', 'channels', 'items', 'categories', etc.)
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

                # Caso 2: Objeto de canal individual (p. ej. {"name": "DAZN 1", "url": "acestream://..."})
                h = _extraer_hash_de_dict(elem)
                if h:
                    nombre_cat = cat_elem or grupo_actual
                    titulo_crudo = _extraer_nombre_de_dict(elem) or h
                    titulo = limpiar_titulo(titulo_crudo) or titulo_crudo
                    canales.append({
                        "title_raw": titulo_crudo,
                        "title": titulo,
                        "hash": h,
                        "group": normalizar_grupo(nombre_cat),
                        "logo": str(elem.get("logo") or elem.get("image") or ""),
                        "tvg_id": str(elem.get("tvg_id") or ""),
                    })
                    continue

                # Caso 3: Diccionario mapeando {"Nombre Canal": "acestream://hash"} dentro de una lista
                nombre_cat_dict = (
                    cat_elem
                    or _obtener_valor_por_claves(elem, CLAVES_NOMBRE_CANAL)
                    or grupo_actual
                )
                for k, v in elem.items():
                    k_str = str(k).strip()
                    if isinstance(v, str) and limpiar_hash(v) and k_str.lower() not in CLAVES_URL_HASH:
                        h_kv = limpiar_hash(v)
                        titulo = limpiar_titulo(k_str) or k_str
                        canales.append({
                            "title_raw": k_str,
                            "title": titulo,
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
        # Detectar si este diccionario es una categoría con su propio 'name'/'title' y sublistas ('sublinks', 'channels', etc.)
        cat_propia = (
            _obtener_valor_por_claves(obj, CLAVES_CATEGORIA)
            or _obtener_valor_por_claves(obj, CLAVES_NOMBRE_CANAL)
        )
        grupo_para_hijos = (
            cat_propia
            if (cat_propia and not _es_hash(cat_propia) and not _es_texto_fecha_o_estado(cat_propia))
            else grupo_actual
        )

        # Si el propio dict es un canal individual con claves de nombre + url/hash (y sin sublistas)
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
                    "title": limpiar_titulo(nombre_directo) or nombre_directo,
                    "hash": h_directo,
                    "group": normalizar_grupo(cat_dir),
                    "logo": str(obj.get("logo") or obj.get("image") or ""),
                    "tvg_id": str(obj.get("tvg_id") or ""),
                })
                return canales

        # Recorrer claves del diccionario respetando grupo_para_hijos e ignorando claves estructurales ('sublinks', etc.)
        for clave, valor in obj.items():
            clave_str = str(clave).strip()
            if isinstance(valor, str):
                if "#EXTM3U" in valor or "#EXTINF" in valor:
                    canales.extend(_parsear_texto_m3u(valor, grupo_para_hijos))
                elif limpiar_hash(valor) and clave_str.lower() not in CLAVES_URL_HASH:
                    h_kv = limpiar_hash(valor)
                    canales.append({
                        "title_raw": clave_str,
                        "title": limpiar_titulo(clave_str) or clave_str,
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
        # 1. Petición directa como cliente API (Accept: application/json)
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

        # 2. Navegar a /resolve/{codigo}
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

        # 3. Formulario HTML con casilla name="code" y botón "Resolver"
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

        # 4. Último intento vía query /?code={codigo}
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
    mapa_logos: dict,
    es_unificada: bool = False,
) -> list[str]:
    canales_procesados = []
    for item in canales:
        h = limpiar_hash(item.get("hash") or item.get("url") or "")
        titulo_raw = str(item.get("title_raw") or item.get("title") or item.get("name") or "").strip()
        if not titulo_raw or _es_hash(titulo_raw):
            titulo_raw = str(item.get("title") or "").strip() or h

        titulo_homogeneo = homogeneizar_nombre_canal(titulo_raw)
        logo = obtener_logo_canal(titulo_raw, titulo_homogeneo, mapa_logos) or str(item.get("logo") or "").strip()

        if es_unificada:
            prefijo = str(item.get("lista_num") or "").strip()
            titulo_final = f"{prefijo} {titulo_homogeneo}".strip() if prefijo else titulo_homogeneo
        else:
            titulo_final = titulo_raw

        canales_procesados.append({
            **item,
            "hash": h,
            "title": titulo_final,
            "group": homogeneizar_grupo_lista(
                {**item, "title": titulo_homogeneo},
                es_unificada=es_unificada,
            ),
            "logo": logo,
        })

    canales_ordenados = sorted(canales_procesados, key=prioridad_canal)
    lineas: list[str] = ["#EXTM3U"]
    vistos_hash: set[str] = set()

    for item in canales_ordenados:
        titulo = str(item.get("title") or "").strip()
        if not titulo:
            continue
        tvg_id = str(item.get("tvg_id") or "").strip()
        logo = str(item.get("logo") or "").strip()
        grupo = str(item.get("group") or GRUPO_POR_DEFECTO).strip() or GRUPO_POR_DEFECTO
        h = limpiar_hash(item.get("hash") or item.get("url") or "")
        if not h or h in vistos_hash:
            continue
        vistos_hash.add(h)

        tvg_name_seguro = titulo.replace('"', "'")
        lineas.append(
            f'#EXTINF:-1 tvg-id="{tvg_id}" '
            f'tvg-name="{tvg_name_seguro}" '
            f'tvg-logo="{logo}" '
            f'group-title="{grupo}",{titulo}'
        )
        lineas.append(f"acestream://{h}")
    return lineas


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


def guardar_lista_individual(ruta_lista: Path, canales: list[dict], marca_tiempo: str, mapa_logos: dict) -> None:
    lineas = construir_m3u(canales, mapa_logos=mapa_logos, es_unificada=False)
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
    canales_globales: list[dict] = []
    resumen_listas: list[str] = []
    mapa_logos = cargar_mapa_logos()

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
            lista_num = lid[-2:]  # "1001" -> "01", ..., "1012" -> "12"

            canales_lista = obtener_canales_codigo(page, codigo)
            print(f"[{lid} {nombre}] -> {len(canales_lista)} canales")
            resumen_listas.append(f"- **{lid} {nombre}** (`{codigo}`): **{len(canales_lista)}** canales")
            if canales_lista:
                guardar_lista_individual(BASE_DIR / lid, canales_lista, marca_tiempo, mapa_logos)
                for c in canales_lista:
                    canales_globales.append({**c, "lista_num": lista_num})

        browser.close()

    if not canales_globales:
        print("AVISO: No se obtuvieron canales en esta ejecución (posible bloqueo temporal o caída de la fuente). Se mantienen las listas actuales.")
        return

    lineas_unificadas = construir_m3u(
        canales_globales,
        mapa_logos=mapa_logos,
        es_unificada=True,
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

    nuevo_json = json.dumps(construir_json_1000(ahora), indent=2, ensure_ascii=False) + "\n"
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
