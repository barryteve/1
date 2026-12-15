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

CARPETA_LISTAS_DESTINO = os.path.join("listas", "unificada list", "ordoñez")
CARPETA_ANTIGUAS_DESTINO = os.path.join("listas", "antiguas", "ordoñez")

CARPETA_SNAPSHOTS_2000 = (
    os.environ.get("CARPETA_SNAPSHOTS_2000", "snapshots_2000").strip().strip("/")
    or "snapshots_2000"
)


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


def _extraer_de_lista_json(obj_lista: list) -> list[dict]:
    entradas: list[dict] = []
    for entry in obj_lista:
        if not isinstance(entry, dict):
            continue
        nom = str(
            entry.get("canal_raw")
            or entry.get("canal_estandarizado")
            or entry.get("name")
            or entry.get("title")
            or entry.get("canal")
            or entry.get("tvg_name")
            or ""
        ).strip()
        ace_raw = " ".join(
            str(entry.get(k) or "")
            for k in ("acestream_id", "acestream", "id", "url", "link", "stream")
        )
        m_ace = re.search(r"([0-9a-fA-F]{40})", ace_raw)
        if not m_ace:
            continue
        h = m_ace.group(1).lower()
        grp = str(
            entry.get("group_title_original")
            or entry.get("group_title")
            or entry.get("group")
            or entry.get("categoria")
            or ""
        ).strip()
        extinf = str(entry.get("extinf") or "").strip()
        if _es_ruido_json_o_clave(nom):
            nom = h
        entradas.append({
            "canal_raw": nom,
            "group_title_lista": grp,
            "acestream_id": h,
            "url": f"acestream://{h}",
            "extinf": extinf,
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
                for clave in ("canales", "channels", "items", "list", "data", "streams", "entries"):
                    sub = obj.get(clave)
                    if isinstance(sub, list):
                        entradas = _extraer_de_lista_json(sub)
                        if entradas:
                            return entradas
        except Exception:
            pass

    nombre_raw = ""
    grupo_raw = ""
    extinf_line = ""

    for linea_raw in texto_strip.splitlines():
        linea = linea_raw.strip()
        if not linea:
            continue

        if linea.startswith("#EXTINF"):
            extinf_line = linea
            m_grp = re.search(r'group-title="([^"]*)"', linea, flags=re.IGNORECASE)
            grupo_raw = m_grp.group(1).strip() if m_grp else ""
            partes = linea.split(",", 1)
            nombre_raw = partes[1].strip() if len(partes) > 1 else ""
            if not nombre_raw:
                m_tvg = re.search(r'tvg-name="([^"]*)"', linea, flags=re.IGNORECASE)
                nombre_raw = m_tvg.group(1).strip() if m_tvg else ""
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
                "acestream_id": h,
                "url": f"acestream://{h}",
                "extinf": extinf_line,
            })
            nombre_raw = ""
            grupo_raw = ""
            extinf_line = ""

    return entradas


def cargar_logos_json(ruta: str = "logos.json") -> list[dict]:
    if not os.path.isfile(ruta):
        return []
    with open(ruta, "r", encoding="utf-8-sig") as f:
        data = json.load(f)
    return data if isinstance(data, list) else []


def fase_1_guardar_json_originales(
    timestamp_str: str,
    carpeta_base: str = CARPETA_SNAPSHOTS_2000,
) -> tuple[list[dict], list[str]]:
    resultados_consulta: list[dict] = []
    rutas_guardadas: list[str] = []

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
        dir_destino = os.path.join(carpeta_base, subcarpeta)
        os.makedirs(dir_destino, exist_ok=True)
        nombre_lista_archivo = re.sub(r'[<>:"/\\|?*]+', "_", nom_lista or lid or "lista")
        nombre_lista_archivo = re.sub(r"\s+", "_", nombre_lista_archivo).strip("_") or "lista"
        nombre_fichero = f"{nombre_lista_archivo}_{timestamp_str}.json"
        ruta_fichero = os.path.join(dir_destino, nombre_fichero)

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
                    "acestream_id": e["acestream_id"],
                    "url": e["url"],
                    "extinf": e["extinf"],
                }
                for e in entradas
            ],
        }

        with open(ruta_fichero, "w", encoding="utf-8") as f:
            json.dump(documento_json, f, ensure_ascii=False, indent=2)
            f.write("\n")

        ruta_norm = ruta_fichero.replace("\\", "/")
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


def fase_2_crear_listas_2000_y_unificada(
    resultados_consulta: list[dict],
    timestamp_str: str,
    fecha_now: str,
    snapshots_creados: list[str],
) -> int:
    logos_previos = cargar_logos_json("logos.json")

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

    lineas_unificada = ["#EXTM3U", ""]
    logos_actualizados: list[dict] = []
    vistos_en_logos: set[tuple[str, str]] = set()
    listas_2000_creadas: list[str] = []

    for res in resultados_consulta:
        lid = res["id"]
        etiqueta_lista = res["etiqueta"]
        lineas_lista_individual = ["#EXTM3U", ""]

        for item in res["entradas"]:
            raw = item["canal_raw"]
            ace_id = item["acestream_id"]
            grupo_lista = item["group_title_lista"]

            cfg_canal = por_raw.get(raw.lower()) or por_norm.get(clave_match(raw)) or {}

            activo = bool(cfg_canal.get("activo", True)) if "activo" in cfg_canal else True
            if not activo:
                continue

            grupo_final = str(cfg_canal.get("group_title") or grupo_lista or "SIN ASIGNAR").strip() or "SIN ASIGNAR"
            nombre_base = str(cfg_canal.get("canal_estandarizado") or limpiar_nombre_estandar(raw)).strip()
            nombre_norm = limpiar_nombre_estandar(nombre_base)
            ultimos_4 = ace_id[-4:]
            nombre_formateado = f"{nombre_norm} {ultimos_4}".strip()
            logo_url = str(cfg_canal.get("logo") or "").strip()
            logo_attr = f' tvg-logo="{logo_url}"' if logo_url else ""

            extinf_linea = f'#EXTINF:-1{logo_attr} group-title="{grupo_final}",{nombre_formateado}'
            url_linea = f"acestream://{ace_id}"

            lineas_lista_individual.append(extinf_linea)
            lineas_lista_individual.append(url_linea)

            lineas_unificada.append(extinf_linea)
            lineas_unificada.append(url_linea)

            clave_dedup_logos = (raw.lower(), ace_id.lower())
            if clave_dedup_logos not in vistos_en_logos:
                vistos_en_logos.add(clave_dedup_logos)
                logos_actualizados.append({
                    "canal_raw": raw,
                    "canal_estandarizado": nombre_base,
                    "group_title": grupo_final,
                    "logo": logo_url,
                    "acestream_id": ace_id,
                    "lista_origen": etiqueta_lista,
                    "activo": True,
                })

        os.makedirs(CARPETA_LISTAS_DESTINO, exist_ok=True)
        if lid:
            ruta_ind = os.path.join(CARPETA_LISTAS_DESTINO, lid)
            contenido_nuevo_ind = "\n".join(lineas_lista_individual) + "\n"
            if os.path.isfile(ruta_ind):
                with open(ruta_ind, "r", encoding="utf-8") as f_prev:
                    contenido_prev_ind = f_prev.read()
                if contenido_prev_ind != contenido_nuevo_ind:
                    dir_backup_snap = os.path.join(CARPETA_ANTIGUAS_DESTINO, timestamp_str)
                    os.makedirs(dir_backup_snap, exist_ok=True)
                    with open(os.path.join(dir_backup_snap, lid), "w", encoding="utf-8") as f_bak:
                        f_bak.write(contenido_prev_ind)
            with open(ruta_ind, "w", encoding="utf-8") as f_ind:
                f_ind.write(contenido_nuevo_ind)
            listas_2000_creadas.append(ruta_ind.replace("\\", "/"))

    ruta_unif = os.path.join(CARPETA_LISTAS_DESTINO, "2000_UNIFICADA")
    contenido_nuevo_unif = "\n".join(lineas_unificada) + "\n"
    if os.path.isfile(ruta_unif):
        with open(ruta_unif, "r", encoding="utf-8") as f_prev_u:
            contenido_prev_unif = f_prev_u.read()
        if contenido_prev_unif != contenido_nuevo_unif:
            dir_backup_snap = os.path.join(CARPETA_ANTIGUAS_DESTINO, timestamp_str)
            os.makedirs(dir_backup_snap, exist_ok=True)
            with open(os.path.join(dir_backup_snap, "2000_UNIFICADA"), "w", encoding="utf-8") as f_bak_u:
                f_bak_u.write(contenido_prev_unif)
    with open(ruta_unif, "w", encoding="utf-8") as f_unif:
        f_unif.write(contenido_nuevo_unif)

    with open("logos.json", "w", encoding="utf-8") as f_logos:
        json.dump(logos_actualizados, f_logos, ensure_ascii=False, indent=2)
        f_logos.write("\n")

    with open("CHANGELOG_2000.md", "w", encoding="utf-8") as f_md:
        f_md.write("# Registro 2000_UNIFICADA\n\n")
        f_md.write(f"- **Actualizado:** {fecha_now}\n")
        f_md.write(f"- **Fase 1 (JSON originales guardados):** {len(snapshots_creados)} en `{CARPETA_SNAPSHOTS_2000}/<id>_<nombre>/<nombre>_{timestamp_str}.json`\n")
        f_md.write(f"- **Fase 2 (Listas unitarias y unificada en `listas/unificada list/ordoñez/`):** {', '.join(listas_2000_creadas) if listas_2000_creadas else 'ninguna'}\n")
        f_md.write(f"- **Entradas publicadas en 2000_UNIFICADA:** {len(logos_actualizados)}\n")
        f_md.write("- **Regla de publicación:** Excluye desactivados en `logos.json`; mantiene hashes duplicados.\n")
        f_md.write("- **Formato de nombre:** `<nombre_normalizado> <4_ultimas_cifras_acestream_id>`\n")

    return len(logos_actualizados)


def main() -> None:
    ahora_utc = datetime.datetime.now(datetime.timezone.utc)
    timestamp_archivo = ahora_utc.strftime("%Y-%m-%d_%H-%M-%S")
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
    )


if __name__ == "__main__":
    main()
