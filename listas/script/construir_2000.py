import datetime
import html
import json
import os
import re
import unicodedata
import urllib.error
import urllib.request

BASE_MYLINKPASTE = "https://test.bytokyo.dpdns.org"

LISTAS_CONFIG = [
    {"id": "2001", "nombre": "Elcano", "code": "681fc74c1833d17ffd9a9c59"},
    {"id": "2002", "nombre": "Mamandurrias", "code": "682cb7103451b27a40bc9aa2"},
    {"id": "2003", "nombre": "Shickat", "code": "68769ab93451b27a40bc9f6b"},
    {"id": "2004", "nombre": "Ordóñez", "code": "694a9cd6d05ee80b5cd7eb19"},
    {"id": "2005", "nombre": "Nanostreams", "code": "68a975d43451b27a40bca0b3"},
    {"id": "2006", "nombre": "Euphorbia", "code": "6983264cd05ee80b5cd83776"},
    {"id": "2008", "nombre": "Matteo", "code": "68b1dfe33451b27a40bca11d"},
    {"id": "2009", "nombre": "LucasTokyo Unificado", "code": "695d5309d05ee80b5cd7efad"},
    {"id": "2010", "nombre": "Euphorbia Champion", "code": "6a9fd362fa2693a3a8f5dcfd"},
    {"id": "2011", "nombre": "Euphorbia F1", "code": "6aa3c781fa2693a3a8f5de17"},
    {"id": "2012", "nombre": "Euphorbia MotoGP", "code": "6aa3b0eefa2693a3a8f5de10"},
]


# Diccionario opcional para asignar logos manualmente por nombre normalizado de canal o por grupo
# Ejemplo: {"dazn baloncesto": "https://...", "movistar plus": "https://..."}
LOGOS_MANUALES_CANAL: dict[str, str] = {}
LOGOS_MANUALES_GRUPO: dict[str, str] = {}

RAIZ_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CARPETA_LISTAS_BASE = os.path.join(RAIZ_REPO, "listas")
CARPETA_LISTAS_VIGENTES = os.path.join(CARPETA_LISTAS_BASE, "vigentes")
CARPETA_LOGOS_DESTINO = os.path.join(CARPETA_LISTAS_BASE, "logos")
RUTA_LOGOS_JSON = os.path.join(CARPETA_LOGOS_DESTINO, "logos.json")
URL_RAW_BASE_2000 = "https://raw.githubusercontent.com/barryteve/1/main"
URL_LOGOS_JSON = f"{URL_RAW_BASE_2000}/listas/logos/logos.json"
RUTA_CHANGELOG_2000 = os.path.join(RAIZ_REPO, "CHANGELOG_2000.md")
CARPETA_SNAPSHOTS_2000 = os.path.join(CARPETA_LISTAS_BASE, "snapshots")
CARPETA_SNAPSHOTS_JSON = os.path.join(CARPETA_SNAPSHOTS_2000, "json")
CARPETA_SNAPSHOTS_M3U = os.path.join(CARPETA_SNAPSHOTS_2000, "m3u")
IMAGEN_INDEX_2000 = "https://www.softzone.es/app/uploads-softzone.es/2020/07/ace-stream.jpg"


def construir_urls_paste(base_url: str, code: str) -> list[str]:
    base = str(base_url or "").rstrip("/")
    c = str(code or "").strip().strip("/")
    if not base or not c:
        return []
    return [
        f"{base}/raw/{c}",
        f"{base}/api/paste/{c}",
        f"{base}/{c}",
    ]


def consultar_url_cruda(base_url: str, code: str, timeout: int = 20) -> tuple[str, str]:
    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; 2000UnificadaBot/1.0)",
        "Accept": "*/*",
    }
    mejor_crudo = ""
    mejor_url = ""

    for url in construir_urls_paste(base_url, code):
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                crudo = resp.read().decode("utf-8", errors="replace").strip()
            if not crudo:
                continue
            if re.search(r"[0-9a-fA-F]{40}", crudo) or "#EXTINF" in crudo or crudo.lstrip().startswith("["):
                return crudo, url
            if not mejor_crudo:
                mejor_crudo = crudo
                mejor_url = url
        except urllib.error.HTTPError as e:
            print(f"[AVISO] HTTP {e.code} en {url}")
        except urllib.error.URLError as e:
            print(f"[AVISO] Error de red en {url}: {e}")
        except Exception as e:
            print(f"[AVISO] Error consultando {url}: {e}")

    return mejor_crudo, mejor_url


def desempaquetar_contenido_util(crudo: str) -> str:
    s = str(crudo or "").strip()
    if not s:
        return ""
    if s.startswith("{"):
        try:
            obj = json.loads(s)
            if isinstance(obj, dict):
                for clave in ("content", "data", "text", "paste", "raw", "body"):
                    val = obj.get(clave)
                    if isinstance(val, str) and val.strip():
                        return val.strip()
        except Exception:
            pass
    if "<html" in s.lower() or "<!doctype" in s.lower() or "<pre" in s.lower() or "<textarea" in s.lower():
        for tag in ("textarea", "pre", "code"):
            m = re.search(rf"<{tag}[^>]*>(.*?)</{tag}>", s, flags=re.IGNORECASE | re.DOTALL)
            if m:
                interno = html.unescape(m.group(1)).strip()
                if interno:
                    return interno
    return s


def nombre_carpeta_lista(lista_cfg: dict) -> str:
    lid = str(lista_cfg.get("id") or "").strip()
    nom = str(lista_cfg.get("nombre") or "").strip()
    etiqueta = f"{lid}_{nom}" if lid and nom else (nom or lid or "lista")
    limpio = re.sub(r'[<>:"/\\|?*]+', "_", etiqueta)
    limpio = re.sub(r"\s+", "_", limpio).strip("_")
    return limpio or "lista"


def nombre_archivo_lista_2000(lista_cfg: dict) -> str:
    lid = str(lista_cfg.get("id") or "").strip()
    nom = str(lista_cfg.get("nombre") or "").strip()
    code = str(lista_cfg.get("code") or "").strip()
    partes = [p for p in (lid, nom, code) if p]
    base = "_".join(partes) if partes else "lista"
    limpio = re.sub(r'[<>:"/\\|?*]+', "_", base)
    limpio = re.sub(r"\s+", "_", limpio).strip("_")
    return limpio or "lista"


def limpiar_nombre_clave(texto: str) -> str:
    s = unicodedata.normalize("NFKD", str(texto or ""))
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = re.sub(r"\s+", " ", s).strip().lower()
    return s


def _es_ruido_json_o_clave(texto: str) -> bool:
    t = str(texto or "").strip()
    if not t:
        return True
    if re.match(
        r'^["\']?(?:url|acestream|acestream_id|id|link|stream|extinf|group|group_title)["\']?\s*[:=]?\s*["\']?$',
        t,
        flags=re.IGNORECASE,
    ):
        return True
    if t in ("{", "}", "[", "]", '"', "'", ",", ":"):
        return True
    return False


def _extraer_atributo_extinf(linea: str, attr: str) -> str:
    m = re.search(rf'{re.escape(attr)}="([^"]*)"', linea, flags=re.IGNORECASE)
    return m.group(1).strip() if m else ""


def _extraer_de_lista_json(obj_lista: list, grupo_heredado: str = "") -> list[dict]:
    entradas: list[dict] = []
    for entry in obj_lista:
        if not isinstance(entry, dict):
            continue

        nombre_nodo = str(
            entry.get("canal_raw")
            or entry.get("name")
            or entry.get("title")
            or entry.get("canal")
            or entry.get("tvg_name")
            or entry.get("canal_estandarizado")
            or ""
        ).strip()

        grupo_actual = str(
            entry.get("group_title_original")
            or entry.get("group_title")
            or entry.get("group")
            or entry.get("categoria")
            or ""
        ).strip()

        es_contenedor = isinstance(entry.get("subLinks"), list) or isinstance(entry.get("ref_resolved"), list)
        grupo_para_hijos = grupo_actual or (nombre_nodo if es_contenedor and nombre_nodo else grupo_heredado)

        if isinstance(entry.get("ref_resolved"), list):
            entradas.extend(_extraer_de_lista_json(entry["ref_resolved"], grupo_heredado=grupo_para_hijos))

        if isinstance(entry.get("subLinks"), list):
            entradas.extend(_extraer_de_lista_json(entry["subLinks"], grupo_heredado=grupo_para_hijos))

        ace_raw = " ".join(
            str(entry.get(k) or "")
            for k in ("acestream_id", "acestream", "id", "url", "link", "stream")
        )
        m_ace = re.search(r"([0-9a-fA-F]{40})", ace_raw)
        if not m_ace:
            continue

        h = m_ace.group(1).lower()
        grp_final = grupo_actual or grupo_heredado
        tvg_id = str(entry.get("tvg_id") or entry.get("tvg-id") or "").strip()
        tvg_name = str(entry.get("tvg_name") or entry.get("tvg-name") or "").strip()
        tvg_logo = str(entry.get("tvg_logo") or entry.get("tvg-logo") or entry.get("logo") or "").strip()
        extinf = str(entry.get("extinf") or "").strip()

        nom = nombre_nodo
        if _es_ruido_json_o_clave(nom):
            nom = h

        entradas.append({
            "canal_raw": nom,
            "group_title_lista": grp_final,
            "tvg_id": tvg_id,
            "tvg_name": tvg_name,
            "tvg_logo": tvg_logo,
            "acestream_id": h,
            "url": f"acestream://{h}",
            "extinf": extinf,
            "raw_entry": entry,
        })
    return entradas


def parsear_contenido_a_entradas(contenido_util: str) -> list[dict]:
    entradas: list[dict] = []
    texto_strip = str(contenido_util or "").strip()
    if not texto_strip:
        return entradas

    if texto_strip.startswith("[") or texto_strip.startswith("{"):
        try:
            obj = json.loads(texto_strip)
            if isinstance(obj, list):
                entradas = _extraer_de_lista_json(obj)
                if entradas:
                    return entradas
            elif isinstance(obj, dict):
                for clave in ("canales", "channels", "items", "list", "data", "streams", "entries", "ref_resolved", "subLinks"):
                    sub = obj.get(clave)
                    if isinstance(sub, list):
                        entradas = _extraer_de_lista_json(sub)
                        if entradas:
                            return entradas
        except Exception:
            pass

    nombre_raw = ""
    grupo_raw = ""
    tvg_id = ""
    tvg_name = ""
    tvg_logo = ""
    extinf_line = ""

    for linea_raw in texto_strip.splitlines():
        linea = linea_raw.strip()
        if not linea:
            continue

        if linea.startswith("#EXTINF"):
            extinf_line = linea
            grupo_raw = _extraer_atributo_extinf(linea, "group-title")
            tvg_id = _extraer_atributo_extinf(linea, "tvg-id")
            tvg_name = _extraer_atributo_extinf(linea, "tvg-name")
            tvg_logo = _extraer_atributo_extinf(linea, "tvg-logo")
            partes = linea.split(",", 1)
            nombre_raw = partes[1].strip() if len(partes) > 1 else ""
            if not nombre_raw and tvg_name:
                nombre_raw = tvg_name
            continue

        if linea in ("{", "}", "[", "]", "},", "],"):
            continue

        m_ace = re.search(r"(?:acestream://|[?&]id=)?([0-9a-fA-F]{40})", linea)
        if m_ace:
            h = m_ace.group(1).lower()
            candidato_prefijo = linea[: m_ace.start()].strip()
            if _es_ruido_json_o_clave(candidato_prefijo):
                candidato_prefijo = ""
            else:
                candidato_prefijo = candidato_prefijo.strip(" :-|\t\"',")
                if _es_ruido_json_o_clave(candidato_prefijo):
                    candidato_prefijo = ""

            nom = nombre_raw or candidato_prefijo or h
            if _es_ruido_json_o_clave(nom):
                nom = h

            entradas.append({
                "canal_raw": nom,
                "group_title_lista": grupo_raw,
                "tvg_id": tvg_id,
                "tvg_name": tvg_name,
                "tvg_logo": tvg_logo,
                "acestream_id": h,
                "url": f"acestream://{h}",
                "extinf": extinf_line,
                "raw_entry": {
                    "canal_raw": nom,
                    "group_title": grupo_raw,
                    "tvg_id": tvg_id,
                    "tvg_name": tvg_name,
                    "tvg_logo": tvg_logo,
                    "acestream_id": h,
                    "url": f"acestream://{h}",
                    "extinf": extinf_line,
                },
            })
            nombre_raw = ""
            grupo_raw = ""
            tvg_id = ""
            tvg_name = ""
            tvg_logo = ""
            extinf_line = ""

    return entradas


def cargar_logos_json(ruta: str = RUTA_LOGOS_JSON, url_fallback: str = URL_LOGOS_JSON) -> list[dict]:
    if os.path.isfile(ruta):
        with open(ruta, "r", encoding="utf-8-sig") as f:
            data = json.load(f)
        if isinstance(data, list) and data:
            return data
        if isinstance(data, dict) and isinstance(data.get("logos"), list) and data.get("logos"):
            return data["logos"]

    if url_fallback:
        req = urllib.request.Request(
            url_fallback,
            headers={
                "User-Agent": "Mozilla/5.0 (compatible; 2000UnificadaBot/1.0)",
                "Accept": "application/json, */*",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                raw_json = resp.read().decode("utf-8", errors="replace").strip()
            if raw_json:
                obj = json.loads(raw_json)
                if isinstance(obj, list):
                    return obj
                if isinstance(obj, dict) and isinstance(obj.get("logos"), list):
                    return obj["logos"]
        except Exception:
            pass

    return []


def construir_nombre_backup_fecha_nombre_codigo(
    timestamp_str: str,
    nombre: str,
    codigo: str = "",
) -> str:
    ts = str(timestamp_str or "").strip()
    nom_limpio = re.sub(r'[<>:"/\\|?*]+', "_", str(nombre or "").strip())
    nom_limpio = re.sub(r"\s+", "_", nom_limpio).strip("_") or "lista"
    cod_limpio = re.sub(r'[<>:"/\\|?*\s]+', "_", str(codigo or "").strip()).strip("_")
    partes = [p for p in (ts, nom_limpio, cod_limpio) if p]
    return "_".join(partes) or ts


def parsear_nombre_backup_fecha_nombre_codigo(
    nombre_archivo: str,
    patron_prefijo: str = "",
) -> tuple[str, str, str]:
    sin_ext = re.sub(r"\.json$", "", str(nombre_archivo or "").strip(), flags=re.IGNORECASE)
    if sin_ext.endswith(".m3u"):
        sin_ext = sin_ext[:-4]

    m_ts = re.match(r"^(\d{8}_\d{6}|\d{4}-\d{2}-\d{2}_\d{2}-\d{2}(?:-\d{2})?)(?:_(.*))?$", sin_ext)
    if m_ts:
        ts = m_ts.group(1)
        resto = (m_ts.group(2) or "").strip("_")
        if not resto:
            return ts, "", ""
        partes_resto = resto.rsplit("_", 1)
        if len(partes_resto) == 2 and re.fullmatch(r"[A-Za-z0-9-]+", partes_resto[1]) and len(partes_resto[1]) >= 12:
            return ts, partes_resto[0], partes_resto[1]
        return ts, resto, ""

    if patron_prefijo:
        m_pref = re.match(rf"^{re.escape(patron_prefijo)}_(.+)$", sin_ext)
        if m_pref:
            return m_pref.group(1), patron_prefijo, ""

    return sin_ext, "", ""


def _extraer_timestamp_iso_y_hm(ts_parte: str) -> tuple[str, str] | None:
    m_compact = re.match(r"^(\d{4})(\d{2})(\d{2})_(\d{2})(\d{2})(\d{2})$", ts_parte)
    if m_compact:
        fecha_iso = f"{m_compact.group(1)}-{m_compact.group(2)}-{m_compact.group(3)}"
        hm = f"{m_compact.group(4)}:{m_compact.group(5)}"
        return fecha_iso, hm

    m_guiones = re.match(r"^(\d{4}-\d{2}-\d{2})_(\d{2})-(\d{2})(?:-(\d{2}))?$", ts_parte)
    if m_guiones:
        return m_guiones.group(1), f"{m_guiones.group(2)}:{m_guiones.group(3)}"

    return None


def fase_1_guardar_json_originales(
    timestamp_str: str,
    carpeta_base: str = CARPETA_SNAPSHOTS_2000,
) -> tuple[list[dict], list[str]]:
    resultados_consulta: list[dict] = []
    rutas_guardadas: list[str] = []
    logos_init = cargar_logos_json(RUTA_LOGOS_JSON)
    por_raw_init: dict[str, dict] = {}
    por_norm_init: dict[str, dict] = {}
    por_ace_logo_init: dict[str, str] = {}
    por_nombre_logo_init: dict[str, str] = {}
    for entry_i in logos_init:
        if not isinstance(entry_i, dict):
            continue
        rk_i = str(entry_i.get("canal_raw") or "").strip().lower()
        ek_i = limpiar_nombre_clave(entry_i.get("canal_estandarizado") or entry_i.get("canal_raw") or "")
        if rk_i and rk_i not in por_raw_init:
            por_raw_init[rk_i] = entry_i
        if ek_i and ek_i not in por_norm_init:
            por_norm_init[ek_i] = entry_i
        lp_i = _extraer_logo_de_dict(entry_i)
        ap_i = str(entry_i.get("acestream_id") or "").strip().lower()
        if lp_i:
            if ap_i and ap_i not in por_ace_logo_init:
                por_ace_logo_init[ap_i] = lp_i
            bp_i = limpiar_nombre_clave(normalizar_nombre_canal(entry_i.get("tvg_name") or entry_i.get("canal_raw") or ""))
            if bp_i and bp_i not in por_nombre_logo_init:
                por_nombre_logo_init[bp_i] = lp_i

    for lista_cfg in LISTAS_CONFIG:
        lid = str(lista_cfg.get("id") or "").strip()
        nom_lista = str(lista_cfg.get("nombre") or "").strip()
        code = str(lista_cfg.get("code") or "").strip()
        etiqueta_lista = f"{lid} {nom_lista}".strip()

        crudo, url_usada = consultar_url_cruda(BASE_MYLINKPASTE, code)
        if not crudo.strip():
            continue

        contenido_util = desempaquetar_contenido_util(crudo)
        entradas = parsear_contenido_a_entradas(contenido_util)
        if not entradas:
            continue

        json_original_parseado = None
        for candidato_json in (contenido_util.strip(), crudo.strip()):
            if candidato_json.startswith("[") or candidato_json.startswith("{"):
                try:
                    json_original_parseado = json.loads(candidato_json)
                    break
                except Exception:
                    pass

        subcarpeta = nombre_carpeta_lista(lista_cfg)
        etiqueta_lista_backup = f"{lid}_{nom_lista}".strip("_") if lid and nom_lista else (nom_lista or lid or "lista")
        base_fichero = construir_nombre_backup_fecha_nombre_codigo(
            timestamp_str=timestamp_str,
            nombre=etiqueta_lista_backup,
            codigo=code,
        )

        # 1) Snapshot JSON dentro de listas/snapshots/json/<id>_<nombre>/
        dir_json = os.path.join(carpeta_base, "json", subcarpeta)
        os.makedirs(dir_json, exist_ok=True)
        ruta_fichero_json = os.path.join(dir_json, f"{base_fichero}.json")

        documento_json = {
            "id": lid,
            "nombre": nom_lista,
            "code": code,
            "url_consulta": url_usada,
            "fecha_hora_consulta": timestamp_str,
            "json_original": json_original_parseado if json_original_parseado is not None else contenido_util,
            "canales_parseados": [
                {
                    "canal_raw": e["canal_raw"],
                    "group_title_original": e["group_title_lista"],
                    "tvg_id": e["tvg_id"],
                    "tvg_name": e["tvg_name"],
                    "tvg_logo": e["tvg_logo"],
                    "acestream_id": e["acestream_id"],
                    "url": e["url"],
                    "extinf": e["extinf"],
                    "info_completa": e["raw_entry"],
                }
                for e in entradas
            ],
        }

        with open(ruta_fichero_json, "w", encoding="utf-8") as f:
            json.dump(documento_json, f, ensure_ascii=False, indent=2)
            f.write("\n")

        # 2) Snapshot M3U dentro de listas/snapshots/m3u/<id>_<nombre>/
        dir_m3u = os.path.join(carpeta_base, "m3u", subcarpeta)
        os.makedirs(dir_m3u, exist_ok=True)
        ruta_fichero_m3u = os.path.join(dir_m3u, base_fichero)

        lineas_m3u_snap = ["#EXTM3U", ""]
        for e in entradas:
            raw_s = str(e.get("canal_raw") or "").strip()
            grp_s = str(e.get("group_title_lista") or "").strip()
            nom_s = str(e.get("tvg_name") or e.get("canal_raw") or "Canal").strip()
            ace_s = str(e.get("acestream_id") or "").strip()
            url_s = str(e.get("url") or f"acestream://{ace_s}").strip()
            raw_entry_s = e.get("raw_entry") if isinstance(e.get("raw_entry"), dict) else {}
            nom_base_s = limpiar_sufijos_hex_finales(normalizar_nombre_canal(nom_s or raw_s, grupo=grp_s))
            grp_norm_s = normalizar_grupo_canal(grp_s, nom_base_s)
            logo_res_s, _ = _resolver_logo_entrada_2000(
                raw=raw_s,
                nombre_base_canal=nom_base_s,
                grupo_nombre=grp_norm_s,
                ace_id=ace_s,
                tvg_logo_item=str(e.get("tvg_logo") or "").strip(),
                raw_entry_item=raw_entry_s,
                por_raw=por_raw_init,
                por_norm=por_norm_init,
                por_ace_logo=por_ace_logo_init,
                por_nombre_logo=por_nombre_logo_init,
            )
            if logo_res_s and not e.get("tvg_logo"):
                e["tvg_logo"] = logo_res_s
            nom_mostrado_s = formatear_nombre_con_sufijo_ace(nom_s or raw_s, ace_s, grupo=grp_norm_s)
            attr_grp_s = f' group-title="{_escapar_atributo_m3u(grp_s)}"' if grp_s else ""
            logo_esc_s = _escapar_atributo_m3u(logo_res_s)
            attr_logo_s = f' tvg-logo="{logo_esc_s}"'
            attr_tvlogo_s = ""
            attr_tvgid_s = f' tvg-id="{_escapar_atributo_m3u(e.get("tvg_id") or "")}"' if e.get("tvg_id") else ""
            attr_raw_s = f' canal-raw="{_escapar_atributo_m3u(raw_s)}"' if raw_s else ""
            attr_norm_s = f' canal-norm="{_escapar_atributo_m3u(nom_base_s)}"' if nom_base_s else ""
            lineas_m3u_snap.append(f"#EXTINF:-1{attr_tvgid_s}{attr_logo_s}{attr_tvlogo_s}{attr_grp_s}{attr_raw_s}{attr_norm_s},{nom_mostrado_s}")
            lineas_m3u_snap.append(url_s)

        with open(ruta_fichero_m3u, "w", encoding="utf-8") as f_m3u:
            f_m3u.write("\n".join(lineas_m3u_snap) + "\n")

        ruta_norm = ruta_fichero_json.replace("\\", "/")
        rutas_guardadas.append(ruta_norm)
        resultados_consulta.append({
            "id": lid,
            "nombre": nom_lista,
            "etiqueta": etiqueta_lista,
            "code": code,
            "url_consulta": url_usada,
            "ruta_snapshot": ruta_norm,
            "entradas": entradas,
        })

    return resultados_consulta, rutas_guardadas


def _escapar_atributo_m3u(val: str) -> str:
    return str(val or "").replace('"', "'").strip()


RES_REGEX = re.compile(
    r"\b(?:4K|UHD|FHD|1080p|720p|480p|SD|1080|720)\b",
    flags=re.IGNORECASE,
)

RES_CANON_MAP = {
    "4K": "4K",
    "UHD": "UHD",
    "FHD": "FHD",
    "1080P": "1080p",
    "1080": "1080p",
    "720P": "720p",
    "720": "720p",
    "480P": "480p",
    "SD": "SD",
}

CANAL_CANON_RULES = [
    (r"\bMOVISTAR\s*\+?\s*PLUS\b|\bM\+\s*PLUS\b", "Movistar Plus+"),
    (r"\bMOVISTAR\s+VAMOS\b|\bM\+\s*VAMOS\b|\bM\s+VAMOS\b", "Movistar Vamos"),
    (r"\bDAZN\s+F1\b|\bDAZN\s+FORMULA\s*1\b", "DAZN F1"),
    (r"\bDAZN\s+MOTOGP\b", "DAZN MotoGP"),
    (r"\bDAZN\s+LALIGA\s*2\b", "DAZN LaLiga 2"),
    (r"\bDAZN\s+LALIGA\b", "DAZN LaLiga"),
    (r"\bDAZN\s+BALONCESTO\s*2\b", "DAZN Baloncesto 2"),
    (r"\bDAZN\s+BALONCESTO\b", "DAZN Baloncesto"),
    (r"\bDAZN\s*(\d+)\b", lambda m: f"DAZN {m.group(1)}"),
    (r"\bLALIGA\s+TV\s+HYPERMOTION\b|\bHYPERMOTION\b", "LaLiga TV Hypermotion"),
    (
        r"\b(?:LIGA\s+DE\s+CAMPEONES|LCAMPEONES)\s*(\d+)\b",
        lambda m: f"Liga de Campeones {m.group(1)}",
    ),
    (r"\b(?:LIGA\s+DE\s+CAMPEONES|LCAMPEONES)\b", "Liga de Campeones"),
    (
        r"\b(?:M\+|M)\s+BALONCESTO\s*(\d+)\b",
        lambda m: f"M+ Baloncesto {m.group(1)}",
    ),
    (r"\b(?:M\+|M)\s+BALONCESTO\b", "M+ Baloncesto"),
]

GRUPO_CANON_MAP = {
    "LIGA DE CAMPEONES": "LA LIGA DE CAMPEONES",
    "LA LIGA DE CAMPEONES": "LA LIGA DE CAMPEONES",
    "TDT": "TDT Y GENERALISTAS",
    "TDT Y GENERALISTAS": "TDT Y GENERALISTAS",
    "LA TDT": "TDT Y GENERALISTAS",
    "MOVISTAR DEPORTES": "MOVISTAR DEPORTES",
    "MOVISTAR": "MOVISTAR DEPORTES",
    "MAS DEPORTE": "MAS DEPORTE",
    "MÁS DEPORTE": "MAS DEPORTE",
    "HYPERMOTION": "HYPERMOTION",
}


def _extraer_resolucion_limpia(texto: str) -> str:
    m = RES_REGEX.search(str(texto or ""))
    if not m:
        return ""
    matched_txt = m.group(0)
    return RES_CANON_MAP.get(matched_txt.upper(), matched_txt)


def _quitar_prefijo_repetido_grupo(texto: str, grupo: str = "") -> str:
    s = str(texto or "").strip()
    if not s:
        return s
    if " -> " in s:
        izq, der = s.split(" -> ", 1)
        if not grupo or limpiar_nombre_clave(izq) == limpiar_nombre_clave(grupo) or limpiar_nombre_clave(der).startswith(limpiar_nombre_clave(izq)):
            s = der.strip()
    m_dash = re.match(r"^([A-Za-z0-9+]+)\s*-\s*(.+)$", s)
    if m_dash:
        pref, resto = m_dash.group(1).strip(), m_dash.group(2).strip()
        if re.match(rf"^{re.escape(pref)}\b", resto, flags=re.IGNORECASE):
            s = resto
    if grupo:
        g_clean = re.sub(r"[^\w\s]+", " ", str(grupo)).strip()
        if g_clean:
            s = re.sub(rf"^(?:{re.escape(g_clean)}\s+)+(?={re.escape(g_clean)}\b)", "", s, flags=re.IGNORECASE).strip()
    s = re.sub(r"^([A-Za-z0-9+]+)(?:\s+\1\b)+", r"\1", s, flags=re.IGNORECASE).strip()
    return s


def normalizar_nombre_canal(texto: str, conservar_resolucion: bool = True, grupo: str = "") -> str:
    s = unicodedata.normalize("NFKC", str(texto or ""))
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = re.sub(r"[🔹🟧⭐✨🔥📺🎬📌•·]+", " ", s)
    s = re.sub(r"\s*\*+\s*$", "", s)
    s = re.sub(r"(?<!\w)\*+(?!\w)", " ", s)
    s = re.sub(r"[*_~`]+", " ", s)
    s = re.sub(r"\s*[—–-]+\s*>\s*", " -> ", s)
    s = _quitar_prefijo_repetido_grupo(s, grupo=grupo)
    s = re.sub(r"[^\w\s.->]+", " ", s, flags=re.UNICODE)
    s = re.sub(r"\s+", " ", s).strip(" -.")
    s = _quitar_prefijo_repetido_grupo(s, grupo=grupo)

    resolucion = _extraer_resolucion_limpia(s)
    base = RES_REGEX.sub(" ", s)
    base = re.sub(r"\s+", " ", base).strip(" -.")

    canonico = None
    for patron, reemplazo in CANAL_CANON_RULES:
        m = re.search(patron, base, flags=re.IGNORECASE)
        if m:
            canonico = reemplazo(m) if callable(reemplazo) else reemplazo
            break

    nombre_base = canonico if canonico else base
    if conservar_resolucion and resolucion and nombre_base:
        resultado = f"{nombre_base} {resolucion}".strip()
    else:
        resultado = nombre_base
    return re.sub(r"\s+", " ", resultado).strip(" -.")


def normalizar_grupo_canal(grupo_title: str, nombre_canal: str = "") -> str:
    g = unicodedata.normalize("NFKC", str(grupo_title or ""))
    g = "".join(ch for ch in g if not unicodedata.combining(ch))
    g = re.sub(r"[🔹🟧⭐✨🔥📺🎬📌•·]+", " ", g)
    g = re.sub(r"\s+", " ", g).strip().upper()

    if g in GRUPO_CANON_MAP:
        return GRUPO_CANON_MAP[g]

    if not g or g == "SIN ASIGNAR":
        ch = str(nombre_canal or "").upper()
        if "BALONCESTO" in ch or "NBA" in ch:
            return "BALONCESTO"
        if "F1" in ch or "FORMULA 1" in ch or "MOTOGP" in ch:
            return "F1 Y MOTO GP"
        if "LALIGA" in ch:
            return "LA LIGA"
        if "CAMPEONES" in ch:
            return "LA LIGA DE CAMPEONES"
        return "OTROS"

    return g


def limpiar_sufijos_hex_finales(texto: str) -> str:
    s = str(texto or "").strip()
    s = re.sub(r"(?:[\s_-]+[0-9a-fA-F]{4})+$", "", s).strip(" -.")
    return s


def formatear_nombre_con_sufijo_ace(nombre: str, ace_id: str, grupo: str = "") -> str:
    limpio_raw = str(nombre or "").strip()
    base = limpiar_sufijos_hex_finales(normalizar_nombre_canal(limpio_raw, grupo=grupo))
    sufijo = str(ace_id or "").strip()[-4:].lower()
    if not base:
        return sufijo
    if sufijo:
        return f"{base} {sufijo}"
    return base


def _extraer_logo_de_dict(datos: dict) -> str:
    if not isinstance(datos, dict):
        return ""
    for clave in (
        "logo", "tvg_logo", "tvg-logo", "tv_logo", "tv-logo",
        "logo_url", "logoUrl", "image", "image_url", "imageUrl",
        "img", "img_url", "imgUrl", "icon", "icon_url", "iconUrl",
        "thumbnail", "thumb", "thumb_url", "poster", "pic", "picture", "avatar", "banner",
    ):
        val = datos.get(clave)
        if isinstance(val, str) and val.strip():
            return val.strip()
    return ""


def _resolver_logo_entrada_2000(
    raw: str,
    nombre_base_canal: str,
    grupo_nombre: str,
    ace_id: str,
    tvg_logo_item: str,
    raw_entry_item: dict,
    por_raw: dict[str, dict],
    por_norm: dict[str, dict],
    por_ace_logo: dict[str, str],
    por_nombre_logo: dict[str, str],
) -> tuple[str, dict]:
    cfg_canal = por_raw.get(str(raw or "").strip().lower()) or por_norm.get(limpiar_nombre_clave(raw)) or {}
    ace_k = str(ace_id or "").strip().lower()
    base_norm_k = limpiar_nombre_clave(normalizar_nombre_canal(nombre_base_canal))
    grupo_norm_k = limpiar_nombre_clave(grupo_nombre)
    logo_url = (
        LOGOS_MANUALES_CANAL.get(base_norm_k, "").strip()
        or _extraer_logo_de_dict(cfg_canal)
        or str(tvg_logo_item or "").strip()
        or _extraer_logo_de_dict(raw_entry_item)
        or por_ace_logo.get(ace_k, "")
        or por_nombre_logo.get(base_norm_k, "")
        or LOGOS_MANUALES_GRUPO.get(grupo_norm_k, "").strip()
    )
    return logo_url, cfg_canal


def _construir_extinf_con_info_completa(
    raw: str,
    grupo_nombre: str,
    tvg_id: str,
    tvg_name: str,
    logo_url: str,
    ace_id: str,
    lista_origen: str,
    code_lista: str,
    info_extra: dict,
    canal_norm: str = "",
) -> str:
    atributos: list[str] = []
    if tvg_id:
        atributos.append(f'tvg-id="{_escapar_atributo_m3u(tvg_id)}"')
    if tvg_name or raw:
        atributos.append(f'tvg-name="{_escapar_atributo_m3u(tvg_name or raw)}"')
    logo_limpio = _escapar_atributo_m3u(logo_url)
    atributos.append(f'tvg-logo="{logo_limpio}"')
    if grupo_nombre:
        atributos.append(f'group-title="{_escapar_atributo_m3u(grupo_nombre)}"')
    if ace_id:
        atributos.append(f'acestream-id="{_escapar_atributo_m3u(ace_id)}"')
    if lista_origen:
        atributos.append(f'lista-origen="{_escapar_atributo_m3u(lista_origen)}"')
    if code_lista:
        atributos.append(f'paste-code="{_escapar_atributo_m3u(code_lista)}"')
    if raw:
        raw_esc = _escapar_atributo_m3u(raw)
        atributos.append(f'canal-raw="{raw_esc}"')
    canal_norm_limpio = _escapar_atributo_m3u(
        canal_norm or limpiar_sufijos_hex_finales(normalizar_nombre_canal(str(tvg_name or raw).strip(), grupo=grupo_nombre))
    )
    if canal_norm_limpio:
        atributos.append(f'canal-norm="{canal_norm_limpio}"')

    for k, v in sorted((info_extra or {}).items()):
        if k in {
            "canal_raw", "canal_estandarizado", "name", "title", "canal",
            "group_title", "group_title_original", "group", "categoria",
            "tvg_id", "tvg-id", "tvg_name", "tvg-name",
            "tvg_logo", "tvg-logo", "logo",
            "acestream_id", "acestream", "id", "url", "link", "stream", "extinf",
        }:
            continue
        if isinstance(v, (str, int, float, bool)) and str(v).strip() != "":
            clave_attr = re.sub(r"[^a-zA-Z0-9_-]+", "-", str(k).strip()).strip("-")
            if clave_attr:
                atributos.append(f'{clave_attr}="{_escapar_atributo_m3u(str(v))}"')

    attrs_str = (" " + " ".join(atributos)) if atributos else ""
    nombre_base = str(tvg_name or raw or "Canal").strip()
    nombre_mostrado = formatear_nombre_con_sufijo_ace(nombre_base, ace_id, grupo=grupo_nombre)
    return f"#EXTINF:-1{attrs_str},{nombre_mostrado}"


def fase_2_crear_listas_2000_y_unificada(
    resultados_consulta: list[dict],
    timestamp_str: str,
    fecha_now: str,
    snapshots_creados: list[str],
    carpeta_vigentes: str = CARPETA_LISTAS_VIGENTES,
    carpeta_snapshots: str = CARPETA_SNAPSHOTS_2000,
) -> int:
    logos_previos = cargar_logos_json(RUTA_LOGOS_JSON)

    por_raw: dict[str, dict] = {}
    por_norm: dict[str, dict] = {}
    por_ace_logo: dict[str, str] = {}
    por_nombre_logo: dict[str, str] = {}
    for entry in logos_previos:
        if not isinstance(entry, dict):
            continue
        raw_k = str(entry.get("canal_raw") or "").strip().lower()
        est_k = limpiar_nombre_clave(entry.get("canal_estandarizado") or entry.get("canal_raw") or "")
        if raw_k and raw_k not in por_raw:
            por_raw[raw_k] = entry
        if est_k and est_k not in por_norm:
            por_norm[est_k] = entry
        logo_prev = _extraer_logo_de_dict(entry)
        ace_prev = str(entry.get("acestream_id") or "").strip().lower()
        if logo_prev:
            if ace_prev and ace_prev not in por_ace_logo:
                por_ace_logo[ace_prev] = logo_prev
            base_prev_k = limpiar_nombre_clave(normalizar_nombre_canal(entry.get("tvg_name") or entry.get("canal_raw") or ""))
            if base_prev_k and base_prev_k not in por_nombre_logo:
                por_nombre_logo[base_prev_k] = logo_prev

    lineas_unificada = ["#EXTM3U", ""]
    vistos_ace_unificada: set[str] = set()
    logos_actualizados: list[dict] = []
    vistos_en_logos: set[tuple[str, str]] = set()
    listas_2000_creadas: list[str] = []

    os.makedirs(carpeta_vigentes, exist_ok=True)
    snap_json_base = os.path.join(carpeta_snapshots, "json")
    snap_m3u_base = os.path.join(carpeta_snapshots, "m3u")

    for res in resultados_consulta:
        etiqueta_lista = res["etiqueta"]
        code_lista = res["code"]
        nombre_fichero_lista = nombre_archivo_lista_2000(res)
        lineas_lista_individual = ["#EXTM3U", ""]

        for item in res["entradas"]:
            raw = item["canal_raw"]
            ace_id = item["acestream_id"]
            grupo_lista = item["group_title_lista"]
            tvg_id_item = item.get("tvg_id") or ""
            tvg_name_item = item.get("tvg_name") or ""
            tvg_logo_item = item.get("tvg_logo") or ""
            raw_entry_item = item.get("raw_entry") if isinstance(item.get("raw_entry"), dict) else {}

            nombre_base_canal = limpiar_sufijos_hex_finales(
                normalizar_nombre_canal(str(tvg_name_item or raw).strip(), grupo=grupo_lista)
            )
            grupo_nombre = normalizar_grupo_canal(grupo_lista, nombre_base_canal)
            logo_url, cfg_canal = _resolver_logo_entrada_2000(
                raw=raw,
                nombre_base_canal=nombre_base_canal,
                grupo_nombre=grupo_nombre,
                ace_id=ace_id,
                tvg_logo_item=tvg_logo_item,
                raw_entry_item=raw_entry_item,
                por_raw=por_raw,
                por_norm=por_norm,
                por_ace_logo=por_ace_logo,
                por_nombre_logo=por_nombre_logo,
            )

            activo = bool(cfg_canal.get("activo", True)) if "activo" in cfg_canal else True
            if not activo:
                continue

            tvg_id = str(cfg_canal.get("tvg_id") or tvg_id_item or raw_entry_item.get("tvg_id") or raw_entry_item.get("tvg-id") or "").strip()
            tvg_name = formatear_nombre_con_sufijo_ace(nombre_base_canal, ace_id, grupo=grupo_nombre)

            info_extra_con_raw = dict(raw_entry_item)
            extinf_linea = _construir_extinf_con_info_completa(
                raw=raw,
                grupo_nombre=grupo_nombre,
                tvg_id=tvg_id,
                tvg_name=tvg_name,
                logo_url=logo_url,
                ace_id=ace_id,
                lista_origen=etiqueta_lista,
                code_lista=code_lista,
                info_extra=info_extra_con_raw,
                canal_norm=nombre_base_canal,
            )
            url_linea = f"acestream://{ace_id}"

            lineas_lista_individual.append(extinf_linea)
            lineas_lista_individual.append(url_linea)

            ace_clave = str(ace_id or "").strip().lower()
            if ace_clave and ace_clave not in vistos_ace_unificada:
                vistos_ace_unificada.add(ace_clave)
                lineas_unificada.append(extinf_linea)
                lineas_unificada.append(url_linea)

            clave_dedup_logos = (raw.lower(), ace_id.lower())
            if clave_dedup_logos not in vistos_en_logos:
                vistos_en_logos.add(clave_dedup_logos)
                logos_actualizados.append({
                    "canal_raw": raw,
                    "canal_estandarizado": nombre_base_canal,
                    "group_title": grupo_nombre,
                    "tvg_id": tvg_id,
                    "tvg_name": nombre_base_canal,
                    "logo": logo_url,
                    "acestream_id": ace_id,
                    "url": url_linea,
                    "lista_origen": etiqueta_lista,
                    "code": code_lista,
                    "info_completa": raw_entry_item,
                    "activo": True,
                })

        if nombre_fichero_lista:
            ruta_ind = os.path.join(carpeta_vigentes, nombre_fichero_lista)
            contenido_nuevo_ind = "\n".join(lineas_lista_individual) + "\n"
            with open(ruta_ind, "w", encoding="utf-8") as f_ind:
                f_ind.write(contenido_nuevo_ind)
            listas_2000_creadas.append(ruta_ind.replace("\\", "/"))

    ruta_unif = os.path.join(carpeta_vigentes, "2000_UNIFICADA")
    contenido_nuevo_unif = "\n".join(lineas_unificada) + "\n"
    with open(ruta_unif, "w", encoding="utf-8") as f_unif:
        f_unif.write(contenido_nuevo_unif)

    # Snapshot M3U y JSON de 2000_UNIFICADA
    dir_snap_m3u_unif = os.path.join(snap_m3u_base, "2000_UNIFICADA")
    os.makedirs(dir_snap_m3u_unif, exist_ok=True)
    nombre_snap_unif = construir_nombre_backup_fecha_nombre_codigo(
        timestamp_str=timestamp_str,
        nombre="2000_UNIFICADA",
        codigo="",
    )
    ruta_snap_m3u_unif = os.path.join(dir_snap_m3u_unif, nombre_snap_unif)

    dir_snap_json_unif = os.path.join(snap_json_base, "2000_UNIFICADA")
    os.makedirs(dir_snap_json_unif, exist_ok=True)
    ruta_snap_json_unif = os.path.join(dir_snap_json_unif, f"{nombre_snap_unif}.json")
    documento_snap_unif = {
        "nombre": "2000_UNIFICADA",
        "fecha_hora_consulta": timestamp_str,
        "total_entradas": len(logos_actualizados),
        "m3u": contenido_nuevo_unif,
        "entradas": logos_actualizados,
    }
    with open(ruta_snap_json_unif, "w", encoding="utf-8") as f_snap_json_unif:
        json.dump(documento_snap_unif, f_snap_json_unif, ensure_ascii=False, indent=2)
        f_snap_json_unif.write("\n")
    with open(ruta_snap_m3u_unif, "w", encoding="utf-8") as f_snap_unif:
        f_snap_unif.write(contenido_nuevo_unif)
    print(f"[SNAPSHOT M3U 2000_UNIFICADA] Creado en: {ruta_snap_m3u_unif}")

    os.makedirs(os.path.dirname(RUTA_LOGOS_JSON), exist_ok=True)
    with open(RUTA_LOGOS_JSON, "w", encoding="utf-8") as f_logos:
        json.dump(logos_actualizados, f_logos, ensure_ascii=False, indent=2)
        f_logos.write("\n")

    with open(RUTA_CHANGELOG_2000, "w", encoding="utf-8") as f_md:
        f_md.write("# Registro 2000_UNIFICADA\n\n")
        f_md.write(f"- **Actualizado:** {fecha_now}\n")
        f_md.write(f"- **Fase 1 (Snapshots guardados):** {len(snapshots_creados)} en `{snap_json_base}/<id>_<nombre>/{timestamp_str}_<nombre>_<code>.json` y `{snap_m3u_base}/<id>_<nombre>/{timestamp_str}_<nombre>_<code>`\n")
        f_md.write(f"- **Fase 2 (Listas vigentes en `listas/vigentes/`):** {', '.join(listas_2000_creadas) if listas_2000_creadas else 'ninguna'}\n")
        f_md.write(f"- **Entradas publicadas en `listas/vigentes/2000_UNIFICADA`:** {len(logos_actualizados)}\n")
        f_md.write("- **Grupo por canal:** Se extrae directamente de cada categoría/`ref_resolved` y `subLinks` del JSON sin aplicarlo a todos.\n")

    actualizar_index_2000_en_listas(
        timestamp_str=timestamp_str,
        ahora_utc=datetime.datetime.now(datetime.timezone.utc),
        carpeta_vigentes=carpeta_vigentes,
        carpeta_snapshots_m3u=snap_m3u_base,
    )

    return len(logos_actualizados)


def _formatear_etiqueta_snapshot(prefijo: str, nombre_base_backup: str, fecha_hoy_iso: str) -> str:
    limpio = str(nombre_base_backup or "").strip()
    ts_parte, nom_parte, cod_parte = parsear_nombre_backup_fecha_nombre_codigo(limpio)
    extraido = _extraer_timestamp_iso_y_hm(ts_parte)
    if extraido:
        fecha_parte, hm = extraido
        sufijo_hoy = " (hoy)" if fecha_parte == fecha_hoy_iso else ""
        partes_nombre = [p for p in (ts_parte, nom_parte or prefijo, cod_parte) if p]
        nombre_fichero_fmt = "_".join(partes_nombre)
        return f"{prefijo} · {nombre_fichero_fmt} ({fecha_parte} {hm}{sufijo_hoy})"
    return f"{prefijo} · {limpio}"


def _recolectar_antiguas_de_carpeta(
    dir_snap_m3u: str,
    subcarpeta_url: str,
    patron_prefijo: str,
    etiqueta_base: str,
    fecha_hoy_iso: str,
    previas_por_url: dict[str, dict],
) -> list[dict]:
    entradas_por_url: dict[str, dict] = {}
    for u, item in previas_por_url.items():
        if f"/listas/snapshots/m3u/{subcarpeta_url}/" in u:
            entradas_por_url[u] = dict(item)

    if os.path.isdir(dir_snap_m3u):
        archivos_m3u = sorted(
            [fn for fn in os.listdir(dir_snap_m3u) if os.path.isfile(os.path.join(dir_snap_m3u, fn))],
            reverse=True,
        )
        for fn in archivos_m3u:
            fn_sin_ext = fn[:-4] if fn.endswith(".m3u") else fn
            ts_p, nom_p, cod_p = parsear_nombre_backup_fecha_nombre_codigo(fn_sin_ext, patron_prefijo=patron_prefijo)
            if ts_p and (nom_p or cod_p):
                nombre_backup_canon = construir_nombre_backup_fecha_nombre_codigo(
                    timestamp_str=ts_p,
                    nombre=nom_p or etiqueta_base,
                    codigo=cod_p,
                )
            elif ts_p:
                nombre_backup_canon = construir_nombre_backup_fecha_nombre_codigo(
                    timestamp_str=ts_p,
                    nombre=etiqueta_base,
                    codigo="",
                )
            else:
                nombre_backup_canon = fn_sin_ext
            url_raw_snap = f"{URL_RAW_BASE_2000}/listas/snapshots/m3u/{subcarpeta_url}/{fn}"
            entradas_por_url[url_raw_snap] = {
                "name": _formatear_etiqueta_snapshot(etiqueta_base, nombre_backup_canon, fecha_hoy_iso),
                "image": IMAGEN_INDEX_2000,
                "url": url_raw_snap,
                "import": True,
            }

    return sorted(
        entradas_por_url.values(),
        key=lambda x: x.get("name") or "",
        reverse=True,
    )


def actualizar_index_2000_en_listas(
    timestamp_str: str,
    ahora_utc: datetime.datetime,
    carpeta_vigentes: str = CARPETA_LISTAS_VIGENTES,
    carpeta_snapshots_m3u: str = CARPETA_SNAPSHOTS_M3U,
) -> str:
    os.makedirs(carpeta_vigentes, exist_ok=True)
    ruta_index_2000 = os.path.join(carpeta_vigentes, "2000")

    fecha_corta = ahora_utc.strftime("%d/%m/%y")
    fecha_hoy_iso = ahora_utc.strftime("%Y-%m-%d")

    previas_por_url: dict[str, dict] = {}
    if os.path.isfile(ruta_index_2000):
        try:
            with open(ruta_index_2000, "r", encoding="utf-8") as f_prev:
                data_prev = json.load(f_prev)
            if isinstance(data_prev, dict):
                def _extraer_prev(nodos: list) -> None:
                    for nodo in nodos:
                        if not isinstance(nodo, dict):
                            continue
                        u = str(nodo.get("url") or "").strip()
                        if u and "/snapshots/m3u/" in u:
                            previas_por_url[u] = {
                                "name": str(nodo.get("name") or "").strip(),
                                "image": str(nodo.get("image") or IMAGEN_INDEX_2000).strip(),
                                "url": u,
                                "import": bool(nodo.get("import", True)),
                            }
                        if isinstance(nodo.get("groups"), list):
                            _extraer_prev(nodo["groups"])
                if isinstance(data_prev.get("groups"), list):
                    _extraer_prev(data_prev["groups"])
        except Exception as e:
            print(f"[AVISO] No se pudo leer historial previo de {ruta_index_2000}: {e}")

    dir_snap_unif = os.path.join(carpeta_snapshots_m3u, "2000_UNIFICADA")
    os.makedirs(dir_snap_unif, exist_ok=True)
    antiguas_unif = _recolectar_antiguas_de_carpeta(
        dir_snap_m3u=dir_snap_unif,
        subcarpeta_url="2000_UNIFICADA",
        patron_prefijo="2000_UNIFICADA",
        etiqueta_base="2000_UNIFICADA",
        fecha_hoy_iso=fecha_hoy_iso,
        previas_por_url=previas_por_url,
    )

    num_listas = len(LISTAS_CONFIG)
    grupos_raiz: list[dict] = [
        {
            "name": f"2000 Unificada Global ({num_listas} Listas)",
            "image": IMAGEN_INDEX_2000,
            "groups": [
                {
                    "name": "Lista Unificada Global",
                    "image": IMAGEN_INDEX_2000,
                    "url": f"{URL_RAW_BASE_2000}/listas/vigentes/2000_UNIFICADA",
                    "import": True,
                },
                {
                    "name": f"Antiguas ({len(antiguas_unif)})",
                    "image": IMAGEN_INDEX_2000,
                    "groups": antiguas_unif,
                },
            ],
        }
    ]

    grupos_listas_individuales: list[dict] = []
    for lista_cfg in LISTAS_CONFIG:
        lid = str(lista_cfg.get("id") or "").strip()
        nom = str(lista_cfg.get("nombre") or "").strip()
        titulo_lista = f"{lid} · {nom}".strip(" ·")
        nombre_fichero_lista = nombre_archivo_lista_2000(lista_cfg)
        subcarpeta_snap = nombre_carpeta_lista(lista_cfg)

        antiguas_lista = _recolectar_antiguas_de_carpeta(
            dir_snap_m3u=os.path.join(carpeta_snapshots_m3u, subcarpeta_snap),
            subcarpeta_url=subcarpeta_snap,
            patron_prefijo="",
            etiqueta_base=f"{lid}_{nom}".strip("_"),
            fecha_hoy_iso=fecha_hoy_iso,
            previas_por_url=previas_por_url,
        )

        sub_items: list[dict] = [
            {
                "name": titulo_lista,
                "image": IMAGEN_INDEX_2000,
                "url": f"{URL_RAW_BASE_2000}/listas/vigentes/{nombre_fichero_lista}",
                "import": True,
            }
        ]
        if antiguas_lista:
            sub_items.append({
                "name": f"Antiguas ({len(antiguas_lista)})",
                "image": IMAGEN_INDEX_2000,
                "groups": antiguas_lista,
            })

        grupos_listas_individuales.append({
            "name": titulo_lista,
            "image": IMAGEN_INDEX_2000,
            "groups": sub_items,
        })

    grupos_raiz.append({
        "name": f"Listas M3U Individuales ({num_listas})",
        "image": IMAGEN_INDEX_2000,
        "groups": grupos_listas_individuales,
    })

    index_obj = {
        "name": "2000 · Mylinkpaste Index",
        "author": f"Actualizada {fecha_corta}",
        "image": IMAGEN_INDEX_2000,
        "groups": grupos_raiz,
    }

    with open(ruta_index_2000, "w", encoding="utf-8") as f_idx:
        json.dump(index_obj, f_idx, ensure_ascii=False, indent=2)
        f_idx.write("\n")

    print(f"[INDEX 2000] Actualizado en: {ruta_index_2000} con {num_listas} listas M3U y {len(antiguas_unif)} antiguas de 2000_UNIFICADA.")
    return ruta_index_2000


def main() -> None:
    ahora_utc = datetime.datetime.now(datetime.timezone.utc)
    timestamp_archivo = ahora_utc.strftime("%Y%m%d_%H%M%S")
    fecha_now = ahora_utc.strftime("%Y-%m-%d %H:%M:%S UTC")

    resultados_consulta, snapshots_creados = fase_1_guardar_json_originales(
        timestamp_str=timestamp_archivo,
        carpeta_base=CARPETA_SNAPSHOTS_2000,
    )

    fase_2_crear_listas_2000_y_unificada(
        resultados_consulta=resultados_consulta,
        timestamp_str=timestamp_archivo,
        fecha_now=fecha_now,
        snapshots_creados=snapshots_creados,
        carpeta_vigentes=CARPETA_LISTAS_VIGENTES,
        carpeta_snapshots=CARPETA_SNAPSHOTS_2000,
    )

    sincronizar_git_remoto()


def sincronizar_git_remoto() -> None:
    import subprocess
    import sys

    activar = ("--git-sync" in sys.argv) or (os.environ.get("GIT_SYNC", "").strip() in ("1", "true", "yes"))
    if not activar:
        return

    try:
        subprocess.run(["git", "pull", "--rebase", "origin", "main"], cwd=RAIZ_REPO, check=True)
        subprocess.run(["git", "push", "origin", "main"], cwd=RAIZ_REPO, check=True)
        print("[GIT] Sincronización con origin/main completada.")
    except subprocess.CalledProcessError as e:
        print(f"[GIT][AVISO] Error al sincronizar con origin/main (código {e.returncode}): {e}")


if __name__ == "__main__":
    main()
