import datetime
import glob
import hashlib
import json
import os
import re
import shutil
import unicodedata


LISTAS_ORIGEN = {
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

ORDEN_GRUPOS_DEFECTO = [
    "TDT y generalistas",
    "Cine y Series",
    "Hypermotion",
    "RFEF",
    "DAZN",
    "LA LIGA",
    "LA LIGA DE CAMPEONES",
    "MOVISTAR DEPORTES",
    "F1 Y MOTO GP",
    "MAS DEPORTE",
    "GOLF",
    "TENNIS",
    "OTROS",
    "DAZN BALONCESTO",
    "MOVISTAR BALONCESTO",
    "NBA",
    "SIN ASIGNAR",
]


def obtener_raiz_repo() -> str:
    aqui = os.path.dirname(os.path.abspath(__file__))
    candidatos = [
        os.path.abspath(os.path.join(aqui, "..", "..")),
        os.path.abspath(os.path.join(aqui, "..")),
        aqui,
        os.getcwd(),
    ]
    for c in candidatos:
        if os.path.isdir(os.path.join(c, ".git")) or os.path.isdir(os.path.join(c, "listas")):
            return c
    return os.getcwd()


def limpiar_texto_match(texto: str) -> str:
    s = unicodedata.normalize("NFKD", str(texto or ""))
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = re.sub(r"\[[^\]]*\]|\([^)]*\)|<[^>]*>", " ", s)
    s = re.sub(r"\*+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s.lower()


def construir_nombre_final(canal_norm: str, acestream_id: str) -> str:
    base = re.sub(r"\*+", " ", str(canal_norm or "")).strip()
    base = re.sub(r"\b[0-9a-fA-F]{4}\b", " ", base)
    base = re.sub(r"\s+", " ", base).strip()

    sufijo = re.sub(r"[^0-9a-fA-F]", "", str(acestream_id or ""))[-4:].lower()
    if sufijo:
        if not re.search(rf"(?:^|\s){re.escape(sufijo)}$", base, flags=re.IGNORECASE):
            return f"{base} {sufijo}".strip()
    return base


def extraer_atributos_extinf(linea: str) -> dict:
    attrs = {}
    for m in re.finditer(r'([a-zA-Z0-9_-]+)="([^"]*)"', linea):
        attrs[m.group(1).lower()] = m.group(2)
    return attrs


def parsear_lista_m3u(ruta_archivo: str, codigo_lista: str) -> list[dict]:
    etiqueta_lista = LISTAS_ORIGEN.get(codigo_lista, codigo_lista)
    registros = []
    extinf_actual = ""
    nombre_coma = ""

    with open(ruta_archivo, "r", encoding="utf-8-sig", errors="replace") as f:
        for linea_raw in f:
            linea = linea_raw.strip()
            if not linea:
                continue
            if linea.startswith("#EXTINF"):
                extinf_actual = linea
                partes = linea.split(",", 1)
                nombre_coma = partes[1].strip() if len(partes) > 1 else ""
                continue

            m_ace = re.search(r"(?:acestream://|[?&]id=)?([0-9a-fA-F]{40})", linea)
            if m_ace:
                ace_id = m_ace.group(1).lower()
                attrs = extraer_atributos_extinf(extinf_actual)
                canal_raw = (
                    attrs.get("canal-raw")
                    or attrs.get("tvg-name")
                    or nombre_coma
                    or ace_id
                ).strip()
                canal_norm = (
                    attrs.get("canal-norm")
                    or re.sub(r"\b[0-9a-fA-F]{4}\b", " ", re.sub(r"\*+", " ", canal_raw))
                )
                canal_norm = re.sub(r"\s+", " ", canal_norm).strip()
                registros.append({
                    "canal_raw": canal_raw,
                    "canal_norm": canal_norm or canal_raw,
                    "acestream_id": ace_id,
                    "group_origen": attrs.get("group-title", ""),
                    "logo_origen": attrs.get("tvg-logo", ""),
                    "lista_origen": etiqueta_lista,
                    "codigo_lista": codigo_lista,
                })
                extinf_actual = ""
                nombre_coma = ""

    return registros


def localizar_listas_origen(raiz: str) -> dict[str, str]:
    encontradas = {}
    for cod in LISTAS_ORIGEN:
        candidatos = [
            os.path.join(raiz, "listas", "vigentes", cod),
            os.path.join(raiz, "listas", cod),
            os.path.join(raiz, cod),
        ]
        for ruta_vig in sorted(glob.glob(os.path.join(raiz, "listas", "vigentes", f"{cod}_*"))):
            candidatos.insert(0, ruta_vig)
        for ruta_ra in sorted(glob.glob(os.path.join(raiz, f"{cod}_*"))):
            candidatos.insert(0, ruta_ra)

        for cand in candidatos:
            if os.path.isfile(cand):
                encontradas[cod] = cand
                break
    return encontradas


def cargar_logos_json(raiz: str) -> tuple[list[dict], str]:
    candidatos = [
        os.path.join(raiz, "listas", "logos", "logos.json"),
        os.path.join(raiz, "logos.json"),
    ]
    for ruta in candidatos:
        if os.path.isfile(ruta):
            with open(ruta, "r", encoding="utf-8-sig") as f:
                data = json.load(f)
            if isinstance(data, list):
                return data, ruta
    return [], candidatos[0]


def buscar_regla_logo(reg: dict, reglas_logo: list[dict]) -> dict | None:
    raw_l = str(reg.get("canal_raw") or "").strip().lower()
    norm_l = str(reg.get("canal_norm") or "").strip().lower()
    raw_m = limpiar_texto_match(raw_l)
    norm_m = limpiar_texto_match(norm_l)

    for r in reglas_logo:
        r_raw = str(r.get("canal_raw") or "").strip().lower()
        r_est = str(r.get("canal_estandarizado") or "").strip().lower()
        if r_raw and (r_raw == raw_l or r_raw == norm_l):
            return r
        if r_est and r_est == norm_l:
            return r

    for r in reglas_logo:
        r_raw_m = limpiar_texto_match(r.get("canal_raw") or "")
        r_est_m = limpiar_texto_match(r.get("canal_estandarizado") or "")
        if r_raw_m and (r_raw_m == raw_m or r_raw_m == norm_m):
            return r
        if r_est_m and r_est_m == norm_m:
            return r

    return None


def construir_m3u(entradas: list[dict]) -> str:
    lineas = ["#EXTM3U", ""]
    for e in entradas:
        ace = e["acestream_id"]
        nombre_final = e["nombre_final"]
        logo = e["logo"]
        grupo = e["group_title"]
        lista_orig = e["lista_origen"]
        paste_code = e.get("paste_code", "")
        canal_raw = e["canal_raw"]
        canal_norm = e["canal_norm"]

        extinf = (
            f'#EXTINF:-1 tvg-name="{nombre_final}" '
            f'tvg-logo="{logo}" '
            f'group-title="{grupo}" '
            f'acestream-id="{ace}" '
            f'lista-origen="{lista_orig}"'
            + (f' paste-code="{paste_code}"' if paste_code else "")
            + f' canal-raw="{canal_raw}" '
            f'canal-norm="{canal_norm}",{nombre_final}'
        )
        lineas.append(extinf)
        lineas.append(f"acestream://{ace}")
    return "\n".join(lineas) + "\n"


def escribir_si_cambia(ruta: str, contenido: str) -> bool:
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    if os.path.isfile(ruta):
        with open(ruta, "r", encoding="utf-8") as f:
            actual = f.read()
        if actual == contenido:
            return False
    with open(ruta, "w", encoding="utf-8", newline="\n") as f:
        f.write(contenido)
    return True


def subcarpeta_snapshot_lista(cod: str, ruta_vigente: str) -> str:
    """
    Deriva la subcarpeta en listas/snapshots/m3u/<subcarpeta> a partir del
    nombre del archivo vigente (ej. '2001_Elcano_681fc74c...' -> '2001_Elcano').
    """
    base = os.path.basename(ruta_vigente)
    etiqueta = LISTAS_ORIGEN.get(cod, cod).replace(" ", "_")
    if base.startswith(etiqueta):
        return etiqueta
    m = re.match(rf"^({re.escape(cod)}_[A-Za-z0-9ÁÉÍÓÚÜÑáéíóúüñ_-]+?)(?:_[0-9a-fA-F]{{8,}})?$", base)
    if m:
        return m.group(1)
    return etiqueta


def guardar_snapshot_m3u(
    raiz: str,
    subcarpeta: str,
    nombre_base: str,
    stamp: str,
    contenido_m3u: str,
) -> str | None:
    """
    Guarda un snapshot M3U en listas/snapshots/m3u/<subcarpeta>/<stamp>_<nombre_base>
    solo si el contenido difiere del último snapshot guardado en esa subcarpeta.
    """
    carpeta = os.path.join(raiz, "listas", "snapshots", "m3u", subcarpeta)
    os.makedirs(carpeta, exist_ok=True)

    existentes = sorted(
        f for f in os.listdir(carpeta)
        if os.path.isfile(os.path.join(carpeta, f))
    )
    if existentes:
        ultimo_path = os.path.join(carpeta, existentes[-1])
        with open(ultimo_path, "r", encoding="utf-8", errors="replace") as f:
            if f.read() == contenido_m3u:
                return None

    nombre_snap = f"{stamp}_{nombre_base}"
    ruta_snap = os.path.join(carpeta, nombre_snap)
    with open(ruta_snap, "w", encoding="utf-8", newline="\n") as f:
        f.write(contenido_m3u)
    return ruta_snap


def main() -> None:
    raiz = obtener_raiz_repo()
    reglas_logo, _ = cargar_logos_json(raiz)
    listas_encontradas = localizar_listas_origen(raiz)

    orden_grupos = []
    for r in reglas_logo:
        g = str(r.get("group_title") or "").strip()
        if g and g not in orden_grupos:
            orden_grupos.append(g)
    for g in ORDEN_GRUPOS_DEFECTO:
        if g not in orden_grupos:
            orden_grupos.append(g)

    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d_%H%M%S")
    snapshots_creados = []
    todos_registros = []

    # 1. Leer cada lista individual, hacer snapshot M3U si cambia y acumular para unificar
    for cod in LISTAS_ORIGEN:
        ruta_lista = listas_encontradas.get(cod)
        if not ruta_lista:
            continue

        with open(ruta_lista, "r", encoding="utf-8-sig", errors="replace") as f:
            contenido_lista_raw = f.read()

        subcarpeta = subcarpeta_snapshot_lista(cod, ruta_lista)
        nombre_base_lista = os.path.basename(ruta_lista)
        snap_lista = guardar_snapshot_m3u(
            raiz=raiz,
            subcarpeta=subcarpeta,
            nombre_base=nombre_base_lista,
            stamp=stamp,
            contenido_m3u=contenido_lista_raw if contenido_lista_raw.endswith("\n") else contenido_lista_raw + "\n",
        )
        if snap_lista:
            snapshots_creados.append(snap_lista)

        todos_registros.extend(parsear_lista_m3u(ruta_lista, cod))

    # 2. Deduplicar por acestream_id manteniendo la primera aparición según orden de listas
    vistos_ace = set()
    entradas_unificadas = []
    for reg in todos_registros:
        ace = reg["acestream_id"]
        if ace in vistos_ace:
            continue
        vistos_ace.add(ace)

        regla = buscar_regla_logo(reg, reglas_logo)
        canal_norm = (
            str(regla.get("canal_estandarizado")).strip()
            if regla and regla.get("canal_estandarizado")
            else reg["canal_norm"]
        )
        grupo = (
            str(regla.get("group_title")).strip()
            if regla and regla.get("group_title")
            else (reg["group_origen"] or "SIN ASIGNAR")
        )
        logo = (
            str(regla.get("logo")).strip()
            if regla and regla.get("logo") is not None
            else reg["logo_origen"]
        )
        lista_orig = (
            str(regla.get("lista_origen")).strip()
            if regla and regla.get("lista_origen")
            else reg["lista_origen"]
        )

        nombre_final = construir_nombre_final(canal_norm, ace)
        entradas_unificadas.append({
            "canal_raw": reg["canal_raw"],
            "canal_norm": canal_norm,
            "nombre_final": nombre_final,
            "acestream_id": ace,
            "group_title": grupo,
            "logo": logo,
            "lista_origen": lista_orig,
        })

    # 3. Ordenar según orden_grupos
    rango_grupo = {g: idx for idx, g in enumerate(orden_grupos)}
    entradas_unificadas.sort(key=lambda x: rango_grupo.get(x["group_title"], 9999))

    contenido_m3u = construir_m3u(entradas_unificadas)
    ruta_m3u = os.path.join(raiz, "listas", "vigentes", "2000_UNIFICADA")
    m3u_cambiado = escribir_si_cambia(ruta_m3u, contenido_m3u)

    # 4. Snapshot M3U de 2000_UNIFICADA en listas/snapshots/m3u/2000_UNIFICADA/
    snap_unificada = guardar_snapshot_m3u(
        raiz=raiz,
        subcarpeta="2000_UNIFICADA",
        nombre_base="2000_UNIFICADA",
        stamp=stamp,
        contenido_m3u=contenido_m3u,
    )
    if snap_unificada:
        snapshots_creados.append(snap_unificada)

    # 5. Snapshot JSON de respaldo si cambia
    carpeta_snap_json = os.path.join(raiz, "snapshots_2000")
    os.makedirs(carpeta_snap_json, exist_ok=True)
    json_snap_actual = os.path.join(carpeta_snap_json, "2000_UNIFICADA_latest.json")
    json_payload = json.dumps(entradas_unificadas, ensure_ascii=False, indent=2) + "\n"
    snap_json_cambiado = escribir_si_cambia(json_snap_actual, json_payload)
    if snap_json_cambiado or m3u_cambiado:
        shutil.copyfile(json_snap_actual, os.path.join(carpeta_snap_json, f"2000_UNIFICADA_{stamp}.json"))

    # 6. Actualizar CHANGELOG_2000.md
    changelog_path = os.path.join(raiz, "CHANGELOG_2000.md")
    fecha_iso = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    hash_m3u = hashlib.sha256(contenido_m3u.encode("utf-8")).hexdigest()[:12]
    resumen_md = (
        f"# Estado Lista 2000 Unificada\n\n"
        f"- **Última ejecución:** {fecha_iso}\n"
        f"- **Total canales unificados:** {len(entradas_unificadas)}\n"
        f"- **Listas origen detectadas:** {len(listas_encontradas)} / {len(LISTAS_ORIGEN)}\n"
        f"- **Snapshots M3U creados:** {len(snapshots_creados)}\n"
        f"- **SHA-256 (12 chars):** `{hash_m3u}`\n"
        f"- **Archivo M3U actualizado:** `{'Sí' if m3u_cambiado else 'Sin cambios'}`\n"
    )
    escribir_si_cambia(changelog_path, resumen_md)

    print(f"Listas origen leídas: {sorted(listas_encontradas.keys())}")
    print(f"Entradas en 2000_UNIFICADA: {len(entradas_unificadas)}")
    print(f"2000_UNIFICADA modificada: {m3u_cambiado}")
    print(f"Snapshots M3U creados ({len(snapshots_creados)}): {snapshots_creados}")


if __name__ == "__main__":
    main()
