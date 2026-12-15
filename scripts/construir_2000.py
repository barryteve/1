import datetime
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
        f"{base}/{c}",
        f"{base}/raw/{c}",
        f"{base}/api/paste/{c}",
    ]


def descargar_contenido_paste(base_url: str, code: str, timeout: int = 20) -> tuple[str, str]:
    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; 2000UnificadaBot/1.0)",
        "Accept": "*/*",
    }
    for url in construir_urls_paste(base_url, code):
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                cuerpo = resp.read().decode("utf-8", errors="replace").strip()
            if not cuerpo:
                continue
            if cuerpo.startswith("{"):
                try:
                    obj = json.loads(cuerpo)
                    if isinstance(obj, dict):
                        for clave in ("content", "data", "text", "paste", "raw"):
                            val = obj.get(clave)
                            if isinstance(val, str) and val.strip():
                                return val, url
                except Exception:
                    pass
            return cuerpo, url
        except urllib.error.HTTPError as e:
            print(f"[AVISO] HTTP {e.code} en {url}")
        except urllib.error.URLError as e:
            print(f"[AVISO] Error de red en {url}: {e}")
        except Exception as e:
            print(f"[AVISO] Error leyendo {url}: {e}")
    return "", ""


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


def parsear_lista_externa(contenido: str) -> list[dict]:
    entradas: list[dict] = []
    texto_strip = str(contenido or "").strip()
    if not texto_strip:
        return entradas

    if texto_strip.startswith("[") or texto_strip.startswith("{"):
        try:
            obj = json.loads(texto_strip)
            if isinstance(obj, list):
                for entry in obj:
                    if not isinstance(entry, dict):
                        continue
                    nom = str(
                        entry.get("canal_raw")
                        or entry.get("name")
                        or entry.get("title")
                        or entry.get("canal")
                        or ""
                    ).strip()
                    ace_raw = str(
                        entry.get("acestream_id")
                        or entry.get("acestream")
                        or entry.get("id")
                        or entry.get("url")
                        or ""
                    ).strip()
                    m_ace = re.search(r"([0-9a-fA-F]{40})", ace_raw)
                    if m_ace:
                        h = m_ace.group(1).lower()
                        grp = str(entry.get("group_title") or entry.get("group") or "").strip()
                        entradas.append({
                            "canal_raw": nom or h,
                            "group_title_lista": grp,
                            "acestream_id": h,
                            "url": f"acestream://{h}",
                            "extinf": "",
                        })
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

        m_ace = re.search(r"(?:acestream://|[?&]id=)?([0-9a-fA-F]{40})", linea)
        if m_ace:
            h = m_ace.group(1).lower()
            nom = nombre_raw or linea[: m_ace.start()].strip(" :-|\t") or h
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


def guardar_json_original_listas_externas(
    snapshots_por_lista: dict[str, dict],
    timestamp_str: str,
    carpeta_base: str = CARPETA_SNAPSHOTS_2000,
) -> list[str]:
    rutas_guardadas: list[str] = []
    for subcarpeta, payload in snapshots_por_lista.items():
        entradas = payload.get("entradas") or []
        if not entradas:
            continue
        dir_destino = os.path.join(carpeta_base, subcarpeta)
        os.makedirs(dir_destino, exist_ok=True)
        nombre_fichero = f"{timestamp_str}.json"
        ruta_fichero = os.path.join(dir_destino, nombre_fichero)
        documento_json = {
            "id": payload.get("id", ""),
            "nombre": payload.get("nombre", ""),
            "code": payload.get("code", ""),
            "url_origen": payload.get("url_origen", ""),
            "capturado_en": timestamp_str,
            "total_canales": len(entradas),
            "canales": entradas,
        }
        with open(ruta_fichero, "w", encoding="utf-8") as f:
            json.dump(documento_json, f, ensure_ascii=False, indent=2)
            f.write("\n")
        rutas_guardadas.append(ruta_fichero.replace("\\", "/"))
    return rutas_guardadas


def main() -> None:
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

    ahora_utc = datetime.datetime.now(datetime.timezone.utc)
    timestamp_archivo = ahora_utc.strftime("%Y-%m-%d_%H-%M-%S")
    fecha_now = ahora_utc.strftime("%Y-%m-%d %H:%M:%S UTC")

    canales_recolectados: list[dict] = []
    snapshots_por_lista: dict[str, dict] = {}
    fuentes_usadas: list[str] = []

    for lista_cfg in LISTAS_CONFIG:
        lid = str(lista_cfg.get("id") or "").strip()
        nom_lista = str(lista_cfg.get("nombre") or "").strip()
        code = str(lista_cfg.get("code") or "").strip()
        etiqueta_lista = f"{lid} {nom_lista}".strip()

        contenido_remoto, url_usada = descargar_contenido_paste(BASE_MYLINKPASTE, code)
        if not contenido_remoto.strip():
            continue

        entradas = parsear_lista_externa(contenido_remoto)
        if not entradas:
            continue

        subcarpeta = nombre_carpeta_lista(lista_cfg)
        entradas_json = [
            {
                "canal_raw": e["canal_raw"],
                "group_title_original": e["group_title_lista"],
                "acestream_id": e["acestream_id"],
                "url": e["url"],
                "extinf": e["extinf"],
            }
            for e in entradas
        ]
        snapshots_por_lista[subcarpeta] = {
            "id": lid,
            "nombre": nom_lista,
            "code": code,
            "url_origen": url_usada,
            "entradas": entradas_json,
        }
        fuentes_usadas.append(f"{etiqueta_lista} ({url_usada})")

        for item in entradas:
            item["lista_origen"] = etiqueta_lista
            item["codigo_lista"] = lid
            item["code_externo"] = code
            item["url_origen"] = url_usada
            canales_recolectados.append(item)

    snapshots_creados = guardar_json_original_listas_externas(
        snapshots_por_lista=snapshots_por_lista,
        timestamp_str=timestamp_archivo,
        carpeta_base=CARPETA_SNAPSHOTS_2000,
    )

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

    with open("2000_UNIFICADA", "w", encoding="utf-8") as f:
        f.write("\n".join(lineas_m3u) + "\n")

    with open("logos.json", "w", encoding="utf-8") as f:
        json.dump(logos_actualizados, f, ensure_ascii=False, indent=2)
        f.write("\n")

    with open("CHANGELOG_2000.md", "w", encoding="utf-8") as f:
        f.write("# Registro 2000_UNIFICADA\n\n")
        f.write(f"- **Actualizado:** {fecha_now}\n")
        f.write(f"- **Entradas publicadas en 2000_UNIFICADA:** {len(logos_actualizados)}\n")
        f.write(f"- **Listas externas con datos:** {len(fuentes_usadas)}/{len(LISTAS_CONFIG)}\n")
        for fu in fuentes_usadas:
            f.write(f"  - {fu}\n")
        f.write(f"- **Carpeta de JSON por lista y fecha/hora:** `{CARPETA_SNAPSHOTS_2000}/<id>_<nombre>/{timestamp_archivo}.json`\n")
        f.write(f"- **JSON guardados en esta ejecución:** {len(snapshots_creados)}\n")
        f.write("- **Regla de publicación:** Excluye desactivados en `logos.json`; mantiene hashes duplicados.\n")
        f.write("- **Formato de nombre:** `<nombre_normalizado> <4_ultimas_cifras_acestream_id>`\n")


if __name__ == "__main__":
    main()
