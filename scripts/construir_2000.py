
import datetime
import json
import os
import re
import unicodedata

LISTAS_FUENTE_2000 = {
    "2001": "2001 Elcano",
    "2002": "2002 Mamandurrias",
    "2003": "2003 Shickat",
    "2004": "2004 Ordóñez",
    "2005": "2005 Nanostreams",
    "2006": "2006 Euphorbia",
    "2008": "2008 Matteo",
    "2009": "2009 LucasTokyo Unificado",
    "2010": "2010 Euphorbia Champion",
    "2011": "2011 Euphorbia F1",
    "2012": "2012 Euphorbia MotoGP",
}

CARPETA_SNAPSHOTS_2000 = os.environ.get("CARPETA_SNAPSHOTS_2000", "snapshots_2000").strip().strip("/") or "snapshots_2000"


def nombre_carpeta_lista(codigo_lista: str, etiqueta_lista: str) -> str:
    limpio = re.sub(r'[<>:"/\\|?*]+', "_", str(etiqueta_lista or codigo_lista).strip())
    limpio = re.sub(r"\s+", "_", limpio).strip("_")
    return limpio or f"lista_{codigo_lista}"


def limpiar_nombre_estandar(texto: str) -> str:
    s = unicodedata.normalize("NFKD", str(texto or ""))
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = re.sub(r"\[[^\]]*\]|\([^)]*\)|<[^>]*>", " ", s)
    s = re.sub(r"\b(1080p?|720p?|FHDp?|SDp?|FHD|HD|4K|UHD|HDR|TR|Spain|TVE)\b", " ", s, flags=re.IGNORECASE)
    s = re.sub(r"\s+", " ", s).strip()
    return s or "Canal"


def clave_match(texto: str) -> str:
    return limpiar_nombre_estandar(texto).lower()


def parsear_m3u_bruto(contenido: str) -> list[dict]:
    entradas: list[dict] = []
    nombre_raw = ""
    grupo_raw = ""
    extinf_line = ""

    for linea_raw in str(contenido or "").splitlines():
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
    canales_recolectados: list[dict],
    timestamp_str: str,
    carpeta_base: str = CARPETA_SNAPSHOTS_2000,
) -> list[str]:
    rutas_guardadas: list[str] = []
    por_lista: dict[tuple[str, str], list[dict]] = {}

    for item in canales_recolectados:
        cod = str(item.get("codigo_lista") or "")
        etiq = str(item.get("lista_origen") or cod)
        clave = (cod, etiq)
        por_lista.setdefault(clave, []).append({
            "canal_raw": item.get("canal_raw", ""),
            "group_title_original": item.get("group_title_lista", ""),
            "acestream_id": item.get("acestream_id", ""),
            "url": item.get("url", ""),
            "lista_origen": etiq,
            "codigo_lista": cod,
            "capturado_en": timestamp_str,
        })

    for (cod, etiq), entries in por_lista.items():
        subcarpeta = nombre_carpeta_lista(cod, etiq)
        dir_destino = os.path.join(carpeta_base, subcarpeta)
        os.makedirs(dir_destino, exist_ok=True)
        nombre_fichero = f"{timestamp_str}.json"
        ruta_fichero = os.path.join(dir_destino, nombre_fichero)
        with open(ruta_fichero, "w", encoding="utf-8") as f:
            json.dump(entries, f, ensure_ascii=False, indent=2)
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

    canales_recolectados: list[dict] = []
    for codigo_lista, etiqueta_lista in LISTAS_FUENTE_2000.items():
        if not os.path.isfile(codigo_lista):
            continue
        with open(codigo_lista, "r", encoding="utf-8-sig") as f:
            txt = f.read()
        for item in parsear_m3u_bruto(txt):
            item["lista_origen"] = etiqueta_lista
            item["codigo_lista"] = codigo_lista
            canales_recolectados.append(item)

    ahora_utc = datetime.datetime.now(datetime.timezone.utc)
    timestamp_archivo = ahora_utc.strftime("%Y-%m-%d_%H-%M-%S")
    fecha_now = ahora_utc.strftime("%Y-%m-%d %H:%M:%S UTC")

    snapshots_creados = guardar_json_original_listas_externas(
        canales_recolectados=canales_recolectados,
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
        f.write(f"- **Carpeta de JSON originales por lista:** `{CARPETA_SNAPSHOTS_2000}/<lista>/{timestamp_archivo}.json`\n")
        f.write(f"- **Snapshots generados en esta ejecución:** {len(snapshots_creados)}\n")
        f.write("- **Regla de publicación:** Excluye desactivados en `logos.json`; mantiene hashes duplicados.\n")
        f.write("- **Formato de nombre:** `<nombre_normalizado> <4_ultimas_cifras_acestream_id>`\n")


if __name__ == "__main__":
    main()
