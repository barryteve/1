import base64
import datetime
import json
import os
import re
import socketserver
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from http.server import SimpleHTTPRequestHandler


ARCHIVO_CONFIG_GITHUB = "github_config.json"


def obtener_carpeta_trabajo() -> str:
    carpeta_script = os.path.dirname(os.path.abspath(__file__))
    if "system32" in carpeta_script.lower():
        return os.path.expanduser("~")
    return carpeta_script


def obtener_ruta_logos_local() -> str:
    carpeta_base = obtener_carpeta_trabajo()
    if os.path.isdir(os.path.join(carpeta_base, "listas")):
        ruta = os.path.join(carpeta_base, "listas", "logos", "logos.json")
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        return ruta
    return os.path.join(carpeta_base, "logos.json")


GRUPOS_PREDEFINIDOS = [
    "SIN ASIGNAR",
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
]


def svg_img(texto: str, fondo: str, color: str = "#ffffff", subtexto: str = "") -> str:
    if subtexto:
        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="240" height="96">'
            f'<rect width="240" height="96" rx="12" fill="{fondo}"/>'
            f'<text x="120" y="45" font-family="Arial,sans-serif" font-size="18" '
            f'font-weight="bold" fill="{color}" text-anchor="middle">{texto}</text>'
            f'<text x="120" y="70" font-family="Arial,sans-serif" font-size="12" '
            f'fill="{color}" opacity="0.88" text-anchor="middle">{subtexto}</text>'
            f"</svg>"
        )
    else:
        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="240" height="96">'
            f'<rect width="240" height="96" rx="12" fill="{fondo}"/>'
            f'<text x="120" y="54" font-family="Arial,sans-serif" font-size="19" '
            f'font-weight="bold" fill="{color}" text-anchor="middle">{texto}</text>'
            f"</svg>"
        )
    return "data:image/svg+xml;charset=utf-8," + urllib.parse.quote(svg)


CATALOGO_LOGOS = {
    "24h": [
        ("RTVE 24h (TV-Logos)", "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/spain/24h-es.png"),
        ("RTVE 24h (Wikimedia)", "https://upload.wikimedia.org/wikipedia/commons/thumb/3/36/24h_tve_logo_2008.svg/512px-24h_tve_logo_2008.svg.png"),
        ("Distintivo 24h", svg_img("24 HORAS", "#b91c1c", "#ffffff")),
    ],
    "apunt": [
        ("À Punt (Distintivo)", svg_img("À PUNT", "#111827", "#ffffff")),
        ("À Punt (TV-Logos)", "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/spain/a-punt-es.png"),
        ("À Punt (Wikimedia)", "https://upload.wikimedia.org/wikipedia/commons/thumb/4/45/%C3%80_Punt_logo.svg/512px-%C3%80_Punt_logo.svg.png"),
    ],
    "antena3": [
        ("Antena 3 (TV-Logos)", "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/spain/antena-3-es.png"),
        ("Antena 3 (Wikimedia)", "https://upload.wikimedia.org/wikipedia/commons/thumb/d/d2/Antena_3_logo_%282017%29.svg/512px-Antena_3_logo_%282017%29.svg.png"),
    ],
    "axn": [
        ("AXN (TV-Logos)", "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/spain/axn-es.png"),
        ("AXN (Wikimedia)", "https://upload.wikimedia.org/wikipedia/commons/thumb/1/1e/AXN_logo_%282015%29.svg/512px-AXN_logo_%282015%29.svg.png"),
    ],
    "axn_movies": [
        ("AXN Movies (TV-Logos)", "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/spain/axn-movies-es.png"),
        ("AXN Movies (Wikimedia)", "https://upload.wikimedia.org/wikipedia/commons/thumb/9/90/AXN_Movies_logo.svg/512px-AXN_Movies_logo.svg.png"),
    ],
    "calle13": [
        ("Calle 13 (TV-Logos)", "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/spain/calle-13-es.png"),
        ("Calle 13 (Wikimedia)", "https://upload.wikimedia.org/wikipedia/commons/thumb/6/64/Calle_13_logo_2017.svg/512px-Calle_13_logo_2017.svg.png"),
    ],
    "caza_pesca": [
        ("Caza y Pesca (TV-Logos)", "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/spain/caza-y-pesca-es.png"),
        ("Caza y Pesca (Distintivo)", svg_img("CAZA Y PESCA", "#166534", "#ffffff")),
    ],
    "cuatro": [
        ("Cuatro (TV-Logos)", "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/spain/cuatro-es.png"),
        ("Cuatro (Wikimedia)", "https://upload.wikimedia.org/wikipedia/commons/thumb/9/9f/Cuatro_logo_2010.svg/512px-Cuatro_logo_2010.svg.png"),
    ],
    "telecinco": [
        ("Telecinco (TV-Logos)", "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/spain/telecinco-es.png"),
        ("Telecinco (Wikimedia)", "https://upload.wikimedia.org/wikipedia/commons/thumb/1/1d/Telecinco_2012.svg/512px-Telecinco_2012.svg.png"),
    ],
    "lasexta": [
        ("laSexta (Movistar+)", "https://www.movistarplus.es/recorte/m-DPBLAN/guiamovil/SEXTA.png"),
        ("laSexta (TV-Logos)", "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/spain/la-sexta-es.png"),
    ],
    "la1": [
        ("La 1 (Seeklogo)", "https://external-content.duckduckgo.com/iu/?u=https%3A%2F%2Fimages.seeklogo.com%2Flogo-png%2F14%2F3%2Ftve-la-1-logo-png_seeklogo-143549.png&f=1&nofb=1&ipt=3950fecbfd8502a9ac8ff5471eedf5f851a651c61f6447ea621de9548b32de4c&ipo=images"),
        ("La 1 (TV-Logos)", "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/spain/la-1-es.png"),
    ],
    "la2": [
        ("La 2 (TVDream)", "https://external-content.duckduckgo.com/iu/?u=https%3A%2F%2Fwww.tvdream.net%2Fimg%2Fla2.png&f=1&nofb=1&ipt=876efb0bcbe631262a2969459d7929330132f845ecc955263f530756e4e72ce9&ipo=images"),
        ("La 2 (TV-Logos)", "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/spain/la-2-es.png"),
    ],
    "dazn_f1": [
        ("DAZN F1 (TV-Logos)", "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/spain/dazn-f1-es.png"),
        ("DAZN (Wikimedia)", "https://upload.wikimedia.org/wikipedia/commons/thumb/7/71/DAZN_logo.svg/512px-DAZN_logo.svg.png"),
        ("DAZN F1 (Distintivo)", svg_img("DAZN F1", "#dc2626", "#ffffff")),
    ],
    "dazn": [
        ("DAZN (Wikimedia)", "https://upload.wikimedia.org/wikipedia/commons/thumb/7/71/DAZN_logo.svg/512px-DAZN_logo.svg.png"),
        ("DAZN 1 (TV-Logos)", "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/spain/dazn-1-es.png"),
        ("DAZN (Distintivo)", svg_img("DAZN", "#090d16", "#ffffff")),
    ],
    "movistar_plus": [
        ("Movistar Plus+ (TV-Logos)", "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/spain/movistar-plus-es.png"),
        ("Movistar Plus+ (Wikimedia)", "https://upload.wikimedia.org/wikipedia/commons/thumb/1/12/Movistar_Plus%2B_logo.svg/512px-Movistar_Plus%2B_logo.svg.png"),
    ],
    "movistar_vamos": [
        ("Vamos por M+ (TV-Logos)", "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/spain/vamos-por-movistar-plus-es.png"),
        ("M+ Vamos (Distintivo)", svg_img("M+ VAMOS", "#0284c7", "#ffffff")),
    ],
    "movistar_deportes": [
        ("Deportes por M+ (TV-Logos)", "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/spain/deportes-por-movistar-plus-es.png"),
        ("M+ Deportes (Distintivo)", svg_img("M+ DEPORTES", "#065f46", "#ffffff")),
    ],
    "movistar_laliga": [
        ("LaLiga TV por M+ (TV-Logos)", "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/spain/laliga-tv-por-movistar-plus-es.png"),
        ("M+ LaLiga (Distintivo)", svg_img("M+ LALIGA", "#0b192c", "#38bdf8")),
    ],
    "movistar_champions": [
        ("Liga de Campeones M+ (TV-Logos)", "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/spain/liga-de-campeones-por-movistar-plus-es.png"),
        ("M+ Campeones (Distintivo)", svg_img("M+ CAMPEONES", "#1e1b4b", "#a5b4fc")),
    ],
    "movistar_cine": [
        ("Cine por M+ (TV-Logos)", "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/spain/cine-por-movistar-plus-es.png"),
        ("M+ Cine (Distintivo)", svg_img("M+ CINE", "#4c1d95", "#ffffff")),
    ],
    "movistar_documentales": [
        ("Documentales por M+ (Distintivo)", svg_img("M+ DOCS", "#1f2937", "#93c5fd")),
    ],
}


def limpiar_texto_canal(texto: str) -> str:
    s = str(texto or "").strip()
    s = re.sub(r"^(?:acestream://|\d+[\s._-]*)", "", s, flags=re.IGNORECASE)
    s = re.sub(r" (?:1080p?|720p?|4k|uhd|fhd|hd|sd|hevc|h264|aac|es|esp|lat) ", "", s, flags=re.IGNORECASE)
    s = re.sub(r"[._-]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def clave_normalizada_match(texto: str) -> str:
    limpio = limpiar_texto_canal(texto)
    nfkd = unicodedata.normalize("NFKD", limpio)
    sin_acentos = "".join(ch for ch in nfkd if not unicodedata.combining(ch))
    return re.sub(r"[^a-z0-9]+", "", sin_acentos.lower())


def sugerir_nombres_estandar(raw: str) -> list[str]:
    limpio = limpiar_texto_canal(raw) or str(raw or "").strip() or "Canal"
    sugerencias = [limpio]
    if limpio.upper() != limpio:
        sugerencias.append(limpio.upper())
    return sugerencias


def sugerir_group_title(raw: str, est: str = "") -> str:
    texto = f"{raw} {est}".lower()
    if any(k in texto for k in ("f1", "formula 1", "motogp", "moto gp", "moto2", "moto3")):
        return "F1 Y MOTO GP"
    if any(k in texto for k in ("hypermotion", "segunda division", "laliga hyPERMOTION".lower())):
        return "Hypermotion"
    if "rfef" in texto or "primera federacion" in texto:
        return "RFEF"
    if any(k in texto for k in ("champions", "liga de campeones", "uefa")):
        return "LA LIGA DE CAMPEONES"
    if "laliga" in texto or "la liga" in texto:
        return "LA LIGA"
    if "dazn" in texto and any(k in texto for k in ("basket", "baloncesto", "acb")):
        return "DAZN BALONCESTO"
    if "dazn" in texto:
        return "DAZN"
    if "nba" in texto:
        return "NBA"
    if any(k in texto for k in ("basket", "baloncesto", "acb")):
        return "MOVISTAR BALONCESTO"
    if any(k in texto for k in ("deportes", "vamos", "golf", "tenis", "tennis")):
        return "MOVISTAR DEPORTES"
    if any(k in texto for k in ("cine", "accion", "comedia", "drama", "estrenos", "series", "axn", "calle 13")):
        return "Cine y Series"
    if any(k in texto for k in ("la 1", "la 2", "antena 3", "cuatro", "telecinco", "lasexta", "24h", "punt", "tdt")):
        return "TDT y generalistas"
    return "SIN ASIGNAR"


def opciones_logo_para_canal(raw: str, logo_actual: str = "") -> list[dict]:
    opciones: list[dict] = []
    if logo_actual and logo_actual.strip():
        opciones.append({"label": "Logo actual", "url": logo_actual.strip()})

    low = f"{raw}".lower()
    clave = None
    if "24h" in low or "24 horas" in low:
        clave = "24h"
    elif "punt" in low:
        clave = "apunt"
    elif "antena 3" in low or "antena3" in low:
        clave = "antena3"
    elif "axn movies" in low:
        clave = "axn_movies"
    elif "axn" in low:
        clave = "axn"
    elif "calle 13" in low or "calle13" in low:
        clave = "calle13"
    elif "caza" in low or "pesca" in low:
        clave = "caza_pesca"
    elif "cuatro" in low:
        clave = "cuatro"
    elif "telecinco" in low:
        clave = "telecinco"
    elif "lasexta" in low or "la sexta" in low:
        clave = "lasexta"
    elif re.search(r" la\s*1 ", low):
        clave = "la1"
    elif re.search(r" la\s*2 ", low):
        clave = "la2"
    elif "dazn" in low and ("f1" in low or "formula" in low):
        clave = "dazn_f1"
    elif "dazn" in low:
        clave = "dazn"
    elif "vamos" in low:
        clave = "movistar_vamos"
    elif "campeones" in low or "champions" in low:
        clave = "movistar_champions"
    elif ("laliga" in low or "la liga" in low) and ("m+" in low or "movistar" in low or "liga" in low):
        clave = "movistar_laliga"
    elif "deportes" in low and ("m+" in low or "movistar" in low or "deportes" in low):
        clave = "movistar_deportes"
    elif "documentales" in low:
        clave = "movistar_documentales"
    elif any(k in low for k in ("accion", "comedia", "drama", "estrenos", "hits", "indie", "thriller", "clasicos", "cine")):
        clave = "movistar_cine"
    elif "movistar" in low or low.startswith("m+"):
        clave = "movistar_plus"

    if clave and clave in CATALOGO_LOGOS:
        for lbl, u in CATALOGO_LOGOS[clave]:
            if not any(o["url"] == u for o in opciones):
                opciones.append({"label": lbl, "url": u})

    etiqueta = limpiar_texto_canal(raw)[:22] or "CANAL"
    badge_url = svg_img(etiqueta.upper(), "#1e293b", "#f8fafc")
    if not any(o["url"] == badge_url for o in opciones):
        opciones.append({"label": f"Distintivo ({etiqueta})", "url": badge_url})

    return opciones


def cargar_config_github() -> dict:
    ruta = os.path.join(obtener_carpeta_trabajo(), ARCHIVO_CONFIG_GITHUB)
    base = {
        "owner": "barryteve",
        "repo": "1",
        "branch": "main",
        "path": "listas/logos/logos.json",
        "lista_unificada_path": "2000_UNIFICADA",
        "workflow_id": "actualizar-2000.yml",
        "changelog_md": "LISTA_UNIFICADA_2000.md",
        "token": os.environ.get("GITHUB_TOKEN", ""),
        "commit_message": "Actualizar logos.json desde Dashboard 2000",
        "telegram_enabled": True,
        "telegram_bot_token": os.environ.get("TELEGRAM_BOT_TOKEN", ""),
        "telegram_chat_id": os.environ.get("TELEGRAM_CHAT_ID", ""),
    }
    if os.path.isfile(ruta):
        try:
            with open(ruta, "r", encoding="utf-8") as f:
                guardado = json.load(f)
            if isinstance(guardado, dict):
                for k, v in guardado.items():
                    if v is not None:
                        base[k] = v
        except Exception as e:
            print(f"[AVISO] No se pudo leer {ruta}: {e}")
    return base


def guardar_config_github(cfg: dict) -> None:
    ruta = os.path.join(obtener_carpeta_trabajo(), ARCHIVO_CONFIG_GITHUB)
    actual = cargar_config_github()
    actual.update({k: v for k, v in cfg.items() if v is not None})
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(actual, f, ensure_ascii=False, indent=2)
        f.write("\n")


def github_request(method: str, url: str, token: str, body_dict: dict | None = None, raw_accept: bool = False) -> tuple[int, dict | bytes]:
    accept_header = "application/vnd.github.raw+json" if raw_accept else "application/vnd.github+json"
    headers = {
        "Accept": accept_header,
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "Dashboard-2000-Python",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"

    data_bytes = None
    if body_dict is not None:
        headers["Content-Type"] = "application/json; charset=utf-8"
        data_bytes = json.dumps(body_dict, ensure_ascii=False).encode("utf-8")

    req = urllib.request.Request(url, data=data_bytes, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            raw_bytes = resp.read()
            if raw_accept:
                return resp.status, raw_bytes
            raw_str = raw_bytes.decode("utf-8", errors="replace")
            return resp.status, (json.loads(raw_str) if raw_str.strip() else {})
    except urllib.error.HTTPError as e:
        raw_bytes = e.read()
        raw_str = raw_bytes.decode("utf-8", errors="replace")
        if raw_accept:
            return e.code, raw_bytes
        try:
            err_json = json.loads(raw_str) if raw_str.strip() else {}
        except Exception:
            err_json = {"message": raw_str}
        return e.code, err_json


def descargar_zip_repositorio(cfg: dict) -> tuple[bool, bytes, str, str]:
    owner = str(cfg.get("owner") or "").strip()
    repo = str(cfg.get("repo") or "").strip()
    branch = str(cfg.get("branch") or "main").strip() or "main"
    token = str(cfg.get("token") or "").strip()

    if not owner or not repo:
        return False, b"", "", "Faltan Owner o Repo en la configuración."

    url = (
        f"https://api.github.com/repos/{urllib.parse.quote(owner)}/{urllib.parse.quote(repo)}"
        f"/zipball/{urllib.parse.quote(branch)}"
    )
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "Dashboard-2000-Python",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(url, headers=headers, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            zip_bytes = resp.read()
        nombre_zip = f"{repo}-{branch}.zip"
        return True, zip_bytes, nombre_zip, f"ZIP descargado ({len(zip_bytes)} bytes) desde {owner}/{repo}:{branch}."
    except urllib.error.HTTPError as e:
        detalle = e.read().decode("utf-8", errors="replace")
        return False, b"", "", f"Error HTTP {e.code} al descargar ZIP de {owner}/{repo}:{branch}: {detalle}"
    except Exception as e:
        return False, b"", "", f"Error de red al descargar ZIP: {e}"


def disparar_workflow_2000(cfg: dict, workflow_override: str | None = None) -> tuple[bool, str]:
    owner = str(cfg.get("owner") or "").strip()
    repo = str(cfg.get("repo") or "").strip()
    branch = str(cfg.get("branch") or "main").strip() or "main"
    token = str(cfg.get("token") or "").strip()
    wf = str(workflow_override or cfg.get("workflow_id") or "actualizar-2000.yml").strip() or "actualizar-2000.yml"

    if not owner or not repo or not token:
        return False, "Faltan Owner, Repo o Token de GitHub."

    url = (
        f"https://api.github.com/repos/{urllib.parse.quote(owner)}/{urllib.parse.quote(repo)}"
        f"/actions/workflows/{urllib.parse.quote(wf)}/dispatches"
    )
    status, payload = github_request("POST", url, token, {"ref": branch})
    if status in (200, 204):
        return True, f"Workflow 2000 ('{wf}') iniciado en '{owner}/{repo}:{branch}'."
    msg = payload.get("message", "") if isinstance(payload, dict) else str(payload)
    return False, f"Error HTTP {status} al lanzar '{wf}': {msg}"


def listar_workflows_repo(cfg: dict) -> tuple[bool, list[dict], str]:
    owner = str(cfg.get("owner") or "").strip()
    repo = str(cfg.get("repo") or "").strip()
    branch = str(cfg.get("branch") or "main").strip() or "main"
    token = str(cfg.get("token") or "").strip()

    if not owner or not repo:
        return False, [], "Faltan Owner o Repo."

    url = (
        f"https://api.github.com/repos/{urllib.parse.quote(owner)}/{urllib.parse.quote(repo)}"
        f"/contents/.github/workflows?ref={urllib.parse.quote(branch)}"
    )
    status, payload = github_request("GET", url, token)
    if status != 200 or not isinstance(payload, list):
        msg = payload.get("message", "") if isinstance(payload, dict) else str(payload)
        return False, [], f"Error HTTP {status} listando workflows: {msg}"

    wfs = []
    for item in payload:
        if isinstance(item, dict) and item.get("type") == "file":
            nombre = str(item.get("name") or "")
            if nombre.endswith((".yml", ".yaml")):
                wfs.append({"name": nombre, "path": item.get("path") or nombre})
    return True, wfs, "OK"


def obtener_runs_github(cfg: dict, per_page: int = 8) -> tuple[bool, list[dict], str]:
    owner = str(cfg.get("owner") or "").strip()
    repo = str(cfg.get("repo") or "").strip()
    token = str(cfg.get("token") or "").strip()

    if not owner or not repo or not token:
        return False, [], "Faltan Owner, Repo o Token para consultar workflows de 2000."

    url = f"https://api.github.com/repos/{urllib.parse.quote(owner)}/{urllib.parse.quote(repo)}/actions/runs?per_page={per_page}"
    status, payload = github_request("GET", url, token)
    if status != 200 or not isinstance(payload, dict):
        msg = payload.get("message", "") if isinstance(payload, dict) else str(payload)
        return False, [], f"Error HTTP {status} consultando runs de 2000: {msg}"

    runs = []
    for r in payload.get("workflow_runs", []):
        runs.append({
            "id": r.get("id"),
            "name": r.get("name") or "Workflow 2000",
            "status": r.get("status") or "",
            "conclusion": r.get("conclusion") or "en curso",
            "branch": r.get("head_branch") or "",
            "created_at": str(r.get("created_at") or "").replace("T", " ").replace("Z", ""),
            "html_url": r.get("html_url") or "",
        })
    return True, runs, "OK"


def descargar_texto_desde_github(ruta_archivo: str, cfg: dict) -> tuple[bool, str, str]:
    owner = str(cfg.get("owner") or "").strip()
    repo = str(cfg.get("repo") or "").strip()
    branch = str(cfg.get("branch") or "main").strip() or "main"
    token = str(cfg.get("token") or "").strip()
    limpio_ruta = str(ruta_archivo or "").strip().lstrip("/")

    if not owner or not repo or not limpio_ruta:
        return False, "", "Faltan Owner, Repo o ruta del archivo."

    encoded_path = "/".join(urllib.parse.quote(seg, safe="") for seg in limpio_ruta.split("/"))
    url = (
        f"https://api.github.com/repos/{urllib.parse.quote(owner)}/{urllib.parse.quote(repo)}"
        f"/contents/{encoded_path}?ref={urllib.parse.quote(branch)}"
    )
    status, payload = github_request("GET", url, token, raw_accept=True)
    if status == 200 and isinstance(payload, bytes):
        return True, payload.decode("utf-8", errors="replace"), limpio_ruta
    if status == 404:
        return False, "", f"El archivo '{limpio_ruta}' no existe en '{owner}/{repo}:{branch}'."
    return False, "", f"Error HTTP {status} al obtener '{limpio_ruta}'."


def extraer_mapa_acestream_desde_texto(contenido: str) -> tuple[dict[str, str], dict[str, str]]:
    exacto: dict[str, str] = {}
    normalizado: dict[str, str] = {}

    def registrar(nombre: str, ace_id: str):
        nombre_s = str(nombre or "").strip()
        ace_s = str(ace_id or "").strip().lower()
        if not nombre_s or not re.fullmatch(r"[0-9a-f]{40}", ace_s):
            return
        k_ex = nombre_s.lower()
        if k_ex not in exacto:
            exacto[k_ex] = ace_s
        k_norm = clave_normalizada_match(nombre_s)
        if k_norm and k_norm not in normalizado:
            normalizado[k_norm] = ace_s

    texto_strip = contenido.strip()
    if texto_strip.startswith("[") or texto_strip.startswith("{"):
        try:
            obj = json.loads(texto_strip)
            if isinstance(obj, list):
                for entry in obj:
                    if isinstance(entry, dict):
                        ace = entry.get("acestream_id") or entry.get("acestream") or entry.get("id") or ""
                        if not ace:
                            u = str(entry.get("url") or "")
                            m = re.search(r"([0-9a-fA-F]{40})", u)
                            ace = m.group(1) if m else ""
                        for campo in ("canal_raw", "canal_estandarizado", "name", "title"):
                            if entry.get(campo):
                                registrar(str(entry[campo]), str(ace))
            elif isinstance(obj, dict):
                for k, v in obj.items():
                    if isinstance(v, str):
                        m = re.search(r"([0-9a-fA-F]{40})", v)
                        if m:
                            registrar(k, m.group(1))
                    elif isinstance(v, dict):
                        ace = v.get("acestream_id") or v.get("acestream") or v.get("id") or ""
                        registrar(k, str(ace))
            if exacto or normalizado:
                return exacto, normalizado
        except Exception:
            pass

    lineas = contenido.splitlines()
    nombre_pendiente = ""
    for linea in lineas:
        l = linea.strip()
        if not l:
            continue
        if l.startswith("#EXTINF"):
            partes = l.split(",", 1)
            nombre_pendiente = partes[1].strip() if len(partes) > 1 else ""
            m_tvg = re.search(r'tvg-name="([^"]+)"', l, flags=re.IGNORECASE)
            if m_tvg and not nombre_pendiente:
                nombre_pendiente = m_tvg.group(1).strip()
            continue

        m_ace = re.search(r"(?:acestream://|[?&]id=)([0-9a-fA-F]{40})", l)
        if not m_ace and re.fullmatch(r"[0-9a-fA-F]{40}", l):
            m_ace = re.match(r"([0-9a-fA-F]{40})", l)

        if m_ace:
            ace_id = m_ace.group(1)
            if nombre_pendiente:
                registrar(nombre_pendiente, ace_id)
                nombre_pendiente = ""
            else:
                antes = l[: m_ace.start()].strip(" :-|\t")
                if antes:
                    registrar(antes, ace_id)

    return exacto, normalizado


LISTAS_ORIGEN_2000 = {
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


def parsear_m3u_detallado(contenido: str) -> list[dict]:
    registros: list[dict] = []
    nombre_pendiente = ""
    grupo_pendiente = ""

    for linea_raw in str(contenido or "").splitlines():
        linea = linea_raw.strip()
        if not linea:
            continue
        if linea.startswith("#EXTINF"):
            m_grp = re.search(r'group-title="([^"]*)"', linea, flags=re.IGNORECASE)
            grupo_pendiente = m_grp.group(1).strip() if m_grp else ""
            partes = linea.split(",", 1)
            nombre_pendiente = partes[1].strip() if len(partes) > 1 else ""
            if not nombre_pendiente:
                m_tvg = re.search(r'tvg-name="([^"]+)"', linea, flags=re.IGNORECASE)
                nombre_pendiente = m_tvg.group(1).strip() if m_tvg else ""
            continue

        m_ace = re.search(r"(?:acestream://|[?&]id=)?([0-9a-fA-F]{40})", linea)
        if m_ace:
            h = m_ace.group(1).lower()
            nom = nombre_pendiente or linea[: m_ace.start()].strip(" :-|\t") or h
            registros.append({"nombre": nom, "hash": h, "grupo": grupo_pendiente})
            nombre_pendiente = ""
            grupo_pendiente = ""

    return registros


def leer_texto_lista_repo_o_local(ruta_rel: str, cfg: dict) -> tuple[str, str]:
    carpeta = obtener_carpeta_trabajo()
    ok, txt, ruta_real = descargar_texto_desde_github(ruta_rel, cfg)
    if ok and txt.strip():
        return txt, f"GitHub:{ruta_real}"
    for cand in (
        os.path.join(carpeta, ruta_rel.replace("/", os.sep)),
        os.path.join(carpeta, "listas", "vigentes", os.path.basename(ruta_rel)),
        os.path.join(carpeta, os.path.basename(ruta_rel)),
    ):
        if os.path.isfile(cand):
            try:
                with open(cand, "r", encoding="utf-8-sig") as f:
                    return f.read(), f"Local:{cand}"
            except Exception:
                pass
    return "", ""


def obtener_mapa_acestream_repo(cfg: dict) -> tuple[dict[str, str], dict[str, str], str]:
    candidatos = []
    ruta_cfg = str(cfg.get("lista_unificada_path") or "").strip()
    if ruta_cfg:
        candidatos.append(ruta_cfg)
    for alt in ("2000_UNIFICADA", "listas/2000_UNIFICADA.m3u", "2000.m3u", "lista.m3u", "playlist.m3u", "canales.m3u"):
        if alt not in candidatos:
            candidatos.append(alt)

    for ruta in candidatos:
        contenido, fuente = leer_texto_lista_repo_o_local(ruta, cfg)
        if contenido:
            ex, norm = extraer_mapa_acestream_desde_texto(contenido)
            if ex or norm:
                return ex, norm, fuente

    return {}, {}, ""


def resolver_acestream_canal(raw: str, est: str, actual: str, ex: dict[str, str], norm: dict[str, str]) -> str:
    for candidato in (raw, est):
        c_low = str(candidato or "").strip().lower()
        if c_low and c_low in ex:
            return ex[c_low]
        c_norm = clave_normalizada_match(candidato)
        if c_norm and c_norm in norm:
            return norm[c_norm]
    if ex or norm:
        return ""
    return str(actual or "").strip()


def obtener_estado_unificada_y_origenes(cfg: dict) -> dict:
    hash_a_listas: dict[str, list[str]] = {}
    nombre_a_listas: dict[str, list[str]] = {}

    for lid, etiqueta in LISTAS_ORIGEN_2000.items():
        txt, _ = leer_texto_lista_repo_o_local(lid, cfg)
        if not txt:
            continue
        for reg in parsear_m3u_detallado(txt):
            h = reg["hash"]
            nom = reg["nombre"]
            hash_a_listas.setdefault(h, [])
            if etiqueta not in hash_a_listas[h]:
                hash_a_listas[h].append(etiqueta)

            for clave in {nom.lower().strip(), clave_normalizada_match(nom)}:
                if clave:
                    nombre_a_listas.setdefault(clave, [])
                    if etiqueta not in nombre_a_listas[clave]:
                        nombre_a_listas[clave].append(etiqueta)

    ruta_unif = str(cfg.get("lista_unificada_path") or "2000_UNIFICADA").strip() or "2000_UNIFICADA"
    txt_unif, fuente_unif = leer_texto_lista_repo_o_local(ruta_unif, cfg)
    regs_unif = parsear_m3u_detallado(txt_unif)

    por_exacto: dict[str, dict] = {}
    por_norm: dict[str, dict] = {}
    hash_en_unificada: dict[str, dict] = {}

    for reg in regs_unif:
        h = reg["hash"]
        nom = reg["nombre"]
        grp = reg.get("grupo") or sugerir_group_title(nom)
        listas_orig = list(hash_a_listas.get(h, []))
        if not listas_orig:
            listas_orig = (
                nombre_a_listas.get(nom.lower().strip())
                or nombre_a_listas.get(clave_normalizada_match(nom))
                or []
            )
        info = {
            "en_unificada": True,
            "nombre": nom,
            "grupo": grp,
            "acestream_id": h,
            "listas_origen": listas_orig,
        }
        hash_en_unificada[h] = info
        k_ex = nom.lower().strip()
        if k_ex and k_ex not in por_exacto:
            por_exacto[k_ex] = info
        k_nm = clave_normalizada_match(nom)
        if k_nm and k_nm not in por_norm:
            por_norm[k_nm] = info

    return {
        "por_exacto": por_exacto,
        "por_norm": por_norm,
        "hash_a_listas": hash_a_listas,
        "hash_en_unificada": hash_en_unificada,
        "registros_unificada": regs_unif,
        "fuente_unificada": fuente_unif or ruta_unif,
    }


def generar_md_lista_unificada(cfg: dict) -> str:
    estado = obtener_estado_unificada_y_origenes(cfg)
    regs = estado.get("registros_unificada", [])
    fuente = estado.get("fuente_unificada") or str(cfg.get("lista_unificada_path") or "2000_UNIFICADA")
    hash_a_listas = estado.get("hash_a_listas", {})
    fecha_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    lineas = [
        "# Lista Unificada 2000 — Resumen Markdown",
        "",
        f"- **Fecha de generación:** {fecha_str}",
        f"- **Fuente de lista unificada:** `{fuente}`",
        f"- **Total de canales en lista unificada 2000:** {len(regs)}",
        "",
    ]

    if not regs:
        lineas.extend([
            "> No se encontraron canales en la lista unificada 2000 configurada.",
            "",
        ])
        return "\n".join(lineas)

    por_grupo: dict[str, list[dict]] = {}
    for r in regs:
        grp = str(r.get("grupo") or sugerir_group_title(r.get("nombre", "")) or "SIN ASIGNAR").strip()
        por_grupo.setdefault(grp, []).append(r)

    lineas.extend([
        "## Resumen por categoría (2000)",
        "",
    ])
    for grp, lista in por_grupo.items():
        lineas.append(f"- **{grp}**: {len(lista)} canales")
    lineas.append("")

    lineas.extend([
        "## Detalle de canales en lista unificada 2000",
        "",
    ])
    for grp, lista in por_grupo.items():
        lineas.append(f"### {grp} ({len(lista)})")
        lineas.append("")
        for r in lista:
            nom = str(r.get("nombre") or "").strip()
            h = str(r.get("hash") or "").strip()
            origs = hash_a_listas.get(h, [])
            orig_txt = ", ".join(origs) if origs else "Origen no detectado"
            lineas.append(f"- **{nom}** — Hash: `{h}` — Origen: {orig_txt}")
        lineas.append("")

    return "\n".join(lineas)


def resolver_info_unificada_canal(raw: str, est: str, actual: str, estado_unif: dict) -> dict:
    por_exacto = estado_unif.get("por_exacto", {})
    por_norm = estado_unif.get("por_norm", {})
    hash_a_listas = estado_unif.get("hash_a_listas", {})
    hash_en_unificada = estado_unif.get("hash_en_unificada", {})

    for cand in (raw, est):
        c_low = str(cand or "").strip().lower()
        if c_low and c_low in por_exacto:
            m = por_exacto[c_low]
            return {
                "en_unificada": True,
                "acestream_id": m["acestream_id"],
                "listas_origen": m["listas_origen"] or hash_a_listas.get(m["acestream_id"], []),
            }
        c_nm = clave_normalizada_match(str(cand or ""))
        if c_nm and c_nm in por_norm:
            m = por_norm[c_nm]
            return {
                "en_unificada": True,
                "acestream_id": m["acestream_id"],
                "listas_origen": m["listas_origen"] or hash_a_listas.get(m["acestream_id"], []),
            }

    ace_limpio = str(actual or "").strip().lower()
    if ace_limpio and ace_limpio in hash_en_unificada:
        return {
            "en_unificada": True,
            "acestream_id": ace_limpio,
            "listas_origen": hash_a_listas.get(ace_limpio, []),
        }

    return {
        "en_unificada": False,
        "acestream_id": str(actual or "").strip(),
        "listas_origen": hash_a_listas.get(ace_limpio, []),
    }


def procesar_estructura_json(
    data,
    ex_ace: dict[str, str] | None = None,
    norm_ace: dict[str, str] | None = None,
    estado_unif: dict | None = None,
) -> tuple[list[dict], list[str]]:
    ex_ace = ex_ace or {}
    norm_ace = norm_ace or {}
    estado_unif = estado_unif or {}
    items = []
    orden_grupos = []
    if isinstance(data, list):
        for idx, entry in enumerate(data):
            if isinstance(entry, dict):
                raw = str(entry.get("canal_raw") or entry.get("raw") or entry.get("name") or f"Canal {idx+1}")
                est = str(entry.get("canal_estandarizado") or entry.get("estandarizado") or sugerir_nombres_estandar(raw)[0])
                logo = str(entry.get("logo") or entry.get("url") or "")
                ace_prev = str(entry.get("acestream_id") or entry.get("acestream") or entry.get("ace_id") or "").strip()
                ace = resolver_acestream_canal(raw, est, ace_prev, ex_ace, norm_ace)
                grp = str(entry.get("group_title") or sugerir_group_title(raw, est)).strip() or "SIN ASIGNAR"
                if grp not in orden_grupos:
                    orden_grupos.append(grp)
                sugs = sugerir_nombres_estandar(raw)
                if est not in sugs:
                    sugs.insert(0, est)
                info_u = resolver_info_unificada_canal(raw, est, ace, estado_unif)
                ace_final = info_u["acestream_id"] if info_u["en_unificada"] else ace
                items.append({
                    "canal_raw": raw,
                    "canal_estandarizado": est,
                    "sugerencias": sugs,
                    "group_title": grp,
                    "logo": logo,
                    "acestream_id": ace_final,
                    "en_unificada": info_u["en_unificada"],
                    "listas_origen": info_u["listas_origen"],
                    "opciones_logo": opciones_logo_para_canal(raw, logo),
                })
        for g in GRUPOS_PREDEFINIDOS:
            if g not in orden_grupos:
                orden_grupos.append(g)
    elif isinstance(data, dict) and data:
        orden_grupos = list(GRUPOS_PREDEFINIDOS)
        for raw, logo in data.items():
            raw_s = str(raw)
            logo_s = str(logo or "")
            sugs = sugerir_nombres_estandar(raw_s)
            est_s = sugs[0]
            ace = resolver_acestream_canal(raw_s, est_s, "", ex_ace, norm_ace)
            grp = sugerir_group_title(raw_s, est_s)
            if grp not in orden_grupos:
                orden_grupos.append(grp)
            items.append({
                "canal_raw": raw_s,
                "canal_estandarizado": est_s,
                "sugerencias": sugs,
                "group_title": grp,
                "logo": logo_s,
                "acestream_id": ace,
                "opciones_logo": opciones_logo_para_canal(raw_s, logo_s),
            })
    return items, orden_grupos


def generar_md_desde_json(datos_json: list | dict, origen: str = "") -> str:
    fecha_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lineas = [
        "# Resumen Markdown de logos.json (2000 — canales activos)",
        "",
        f"- **Fecha de generación:** {fecha_str}",
        f"- **Origen:** {origen or 'logos.json'}",
    ]

    if isinstance(datos_json, list):
        total = len(datos_json)
        sin_asignar = [x for x in datos_json if str(x.get("group_title") or "").strip().upper() == "SIN ASIGNAR"]
        sin_logo = [x for x in datos_json if not str(x.get("logo") or "").strip()]
        sin_ace = [x for x in datos_json if not str(x.get("acestream_id") or "").strip()]
        lineas.extend([
            f"- **Canales activos a publicar (2000):** {total}",
            f"- **SIN ASIGNAR:** {len(sin_asignar)}",
            f"- **Sin logo:** {len(sin_logo)}",
            f"- **Sin AceStream:** {len(sin_ace)}",
            "",
            "## Canales por categoría (2000)",
            "",
        ])

        por_grupo: dict[str, list[dict]] = {}
        for item in datos_json:
            grp = str(item.get("group_title") or "SIN ASIGNAR").strip() or "SIN ASIGNAR"
            por_grupo.setdefault(grp, []).append(item)

        for grp, lista in por_grupo.items():
            lineas.append(f"### {grp} ({len(lista)})")
            lineas.append("")
            for ch in lista:
                raw = str(ch.get("canal_raw") or "")
                est = str(ch.get("canal_estandarizado") or "")
                logo = str(ch.get("logo") or "").strip()
                ace = str(ch.get("acestream_id") or "").strip()
                estado_logo = "✅ Logo" if logo else "⚠️ Sin logo"
                estado_ace = f"`{ace}`" if ace else "_vacío_"
                lineas.append(f"- **{est}** (`{raw}`) — AceStream: {estado_ace} — {estado_logo}")
            lineas.append("")
    elif isinstance(datos_json, dict):
        lineas.extend([
            f"- **Total entradas:** {len(datos_json)}",
            "",
            "## Entradas",
            "",
        ])
        for k, v in datos_json.items():
            lineas.append(f"- **{k}**: `{v}`")
        lineas.append("")

    return "\n".join(lineas)


def cargar_json_desde_github(cfg: dict) -> tuple[list | dict | None, str]:
    owner = str(cfg.get("owner") or "").strip()
    repo = str(cfg.get("repo") or "").strip()
    branch = str(cfg.get("branch") or "main").strip() or "main"
    repo_path = str(cfg.get("path") or "listas/logos/logos.json").strip().lstrip("/")
    token = str(cfg.get("token") or "").strip()

    if not owner or not repo or not repo_path:
        return None, ""

    encoded_path = "/".join(urllib.parse.quote(seg, safe="") for seg in repo_path.split("/"))
    url = (
        f"https://api.github.com/repos/{urllib.parse.quote(owner)}/{urllib.parse.quote(repo)}"
        f"/contents/{encoded_path}?ref={urllib.parse.quote(branch)}"
    )

    status, payload = github_request("GET", url, token)
    if status == 200 and isinstance(payload, dict) and payload.get("content"):
        try:
            texto_json = base64.b64decode(payload["content"]).decode("utf-8-sig")
            return json.loads(texto_json), f"GitHub ({owner}/{repo}:{branch}/{repo_path})"
        except Exception as e:
            print(f"[AVISO] Error decodificando JSON de GitHub: {e}")
    return None, ""


def subir_json_github(contenido_json_str: str, cfg: dict) -> tuple[bool, str]:
    owner = str(cfg.get("owner") or "").strip()
    repo = str(cfg.get("repo") or "").strip()
    branch = str(cfg.get("branch") or "main").strip() or "main"
    repo_path = str(cfg.get("path") or "listas/logos/logos.json").strip().lstrip("/")
    token = str(cfg.get("token") or "").strip()
    commit_msg = str(cfg.get("commit_message") or "Actualizar logos.json desde Dashboard 2000").strip()

    if not owner or not repo or not repo_path or not token:
        return False, "Faltan datos obligatorios de GitHub (Owner, Repo, Ruta o Token)."

    encoded_path = "/".join(urllib.parse.quote(seg, safe="") for seg in repo_path.split("/"))
    api_contents_url = f"https://api.github.com/repos/{urllib.parse.quote(owner)}/{urllib.parse.quote(repo)}/contents/{encoded_path}"

    sha_actual = None
    status_get, data_get = github_request(
        "GET",
        f"{api_contents_url}?ref={urllib.parse.quote(branch)}",
        token,
    )
    if status_get == 200 and isinstance(data_get, dict):
        sha_actual = data_get.get("sha")
    elif status_get not in (200, 404):
        msg = data_get.get("message", "") if isinstance(data_get, dict) else str(data_get)
        return False, f"Error al consultar el archivo en GitHub (HTTP {status_get}): {msg}"

    put_payload = {
        "message": commit_msg,
        "content": base64.b64encode(contenido_json_str.encode("utf-8")).decode("ascii"),
        "branch": branch,
    }
    if sha_actual:
        put_payload["sha"] = sha_actual

    status_put, data_put = github_request("PUT", api_contents_url, token, put_payload)
    if status_put not in (200, 201):
        msg = data_put.get("message", "") if isinstance(data_put, dict) else str(data_put)
        return False, f"Error al subir {repo_path} a GitHub (HTTP {status_put}): {msg}"

    commit_sha = ""
    if isinstance(data_put, dict) and isinstance(data_put.get("commit"), dict):
        commit_sha = str(data_put["commit"].get("sha", ""))[:7]

    return True, f"JSON subido a {owner}/{repo}:{branch}/{repo_path} (commit {commit_sha}) sin ejecutar workflow."


def cargar_items_iniciales() -> tuple[list[dict], list[str], str]:
    cfg_gh = cargar_config_github()
    ex_ace, norm_ace, fuente_ace = obtener_mapa_acestream_repo(cfg_gh)
    estado_unif = obtener_estado_unificada_y_origenes(cfg_gh)
    fuente_unif = estado_unif.get("fuente_unificada") or fuente_ace
    sufijo_ace = f" + Unificada 2000/Orígenes desde {fuente_unif}" if fuente_unif else " (sin lista unificada 2000 detectada)"

    data_gh, origen_gh = cargar_json_desde_github(cfg_gh)
    if data_gh is not None:
        items, orden_grupos = procesar_estructura_json(data_gh, ex_ace, norm_ace, estado_unif)
        if items:
            return items, orden_grupos, origen_gh + sufijo_ace

    carpeta_trabajo = obtener_carpeta_trabajo()
    candidatos = []
    for ruta_posible in (
        obtener_ruta_logos_local(),
        os.path.join(carpeta_trabajo, "logos.json"),
        os.path.join(carpeta_trabajo, "logos (1).json"),
        os.path.join(carpeta_trabajo, "LOGOS.json"),
    ):
        if os.path.isfile(ruta_posible) and ruta_posible not in candidatos:
            candidatos.append(ruta_posible)

    for ruta in candidatos:
        try:
            with open(ruta, "r", encoding="utf-8-sig") as f:
                data = json.load(f)
            items, orden_grupos = procesar_estructura_json(data, ex_ace, norm_ace, estado_unif)
            if items:
                return items, orden_grupos, f"Local ({ruta})" + sufijo_ace
        except Exception as e:
            print(f"[AVISO] No se pudo leer {ruta}: {e}")

    return [], list(GRUPOS_PREDEFINIDOS), "(sin archivo)"


# ==========================================================
# BOT DE TELEGRAM (100% ORIENTADO A 2000)
# ==========================================================
def tg_request(bot_token: str, metodo: str, params: dict | None = None, timeout: int = 35) -> dict:
    url = f"https://api.telegram.org/bot{bot_token}/{metodo}"
    if params:
        data = urllib.parse.urlencode(params).encode("utf-8")
        req = urllib.request.Request(url, data=data)
    else:
        req = urllib.request.Request(url)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def tg_sincronizar_menu_comandos(bot_token: str) -> None:
    try:
        tg_request(bot_token, "deleteMyCommands", timeout=15)
        comandos_actuales = [
            {"command": "start", "description": "Mostrar teclado y opciones de 2000"},
            {"command": "run", "description": "Ejecutar workflow 2000 por defecto o indicar .yml"},
            {"command": "workflows", "description": "Elegir workflow 2000 (.yml) desde botones"},
            {"command": "estado", "description": "Ver estado de los workflows 2000"},
            {"command": "md", "description": "Descargar archivo .md de 2000 del repositorio"},
            {"command": "mdunificada", "description": "Generar y enviar MD de la lista unificada 2000"},
            {"command": "mdjson", "description": "Generar y enviar MD de canales activos 2000"},
        ]
        tg_request(
            bot_token,
            "setMyCommands",
            {"commands": json.dumps(comandos_actuales, ensure_ascii=False)},
            timeout=15,
        )
    except Exception as e:
        print(f"[Telegram] No se pudo actualizar el menú de comandos: {e}")


def tg_teclado_principal() -> dict:
    return {
        "keyboard": [
            [{"text": "▶️ Ejecutar 2000"}, {"text": "🎛️ Elegir workflow 2000"}],
            [{"text": "📊 Estado 2000"}, {"text": "📋 MD Unificada 2000"}],
            [{"text": "📄 Descargar MD 2000"}, {"text": "📝 MD del JSON 2000"}],
        ],
        "resize_keyboard": True,
    }


def tg_enviar_mensaje(bot_token: str, chat_id: int | str, texto: str, reply_markup: dict | None = None) -> None:
    params = {
        "chat_id": chat_id,
        "text": texto,
        "reply_markup": json.dumps(reply_markup or tg_teclado_principal(), ensure_ascii=False),
    }
    tg_request(bot_token, "sendMessage", params)


def tg_responder_callback(bot_token: str, callback_query_id: str, texto: str = "") -> None:
    try:
        tg_request(
            bot_token,
            "answerCallbackQuery",
            {"callback_query_id": callback_query_id, "text": texto[:200]},
            timeout=15,
        )
    except Exception:
        pass


def tg_enviar_documento(bot_token: str, chat_id: int | str, nombre_archivo: str, contenido_bytes: bytes, caption: str = "") -> None:
    boundary = "----BoundaryTelegramBot2000"
    lineas = [
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="chat_id"\r\n\r\n{chat_id}\r\n',
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="caption"\r\n\r\n{caption}\r\n',
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="document"; filename="{nombre_archivo}"\r\n'
        f"Content-Type: text/markdown\r\n\r\n",
    ]
    cuerpo = "".join(lineas).encode("utf-8") + contenido_bytes + f"\r\n--{boundary}--\r\n".encode("utf-8")

    req = urllib.request.Request(
        f"https://api.telegram.org/bot{bot_token}/sendDocument",
        data=cuerpo,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        resp.read()


def tg_enviar_selector_workflows(bot_token: str, chat_id: int | str, cfg: dict) -> None:
    wf_defecto = str(cfg.get("workflow_id") or "").strip()
    ok, wfs, err = listar_workflows_repo(cfg)

    filas_botones = []
    if wf_defecto:
        filas_botones.append([
            {"text": f"⭐ 2000 por defecto: {wf_defecto}", "callback_data": f"run_wf:{wf_defecto}"}
        ])

    if ok and wfs:
        for w in wfs:
            nombre = w["name"]
            if nombre != wf_defecto:
                filas_botones.append([
                    {"text": f"▶️ 2000: {nombre}", "callback_data": f"run_wf:{nombre}"}
                ])

    if not filas_botones:
        msg = f"No se encontraron workflows de 2000 en .github/workflows ({err}). Escribe /run <archivo.yml>."
        tg_enviar_mensaje(bot_token, chat_id, msg)
        return

    inline_kb = {"inline_keyboard": filas_botones}
    tg_enviar_mensaje(
        bot_token,
        chat_id,
        "Selecciona el workflow de 2000 que deseas ejecutar:",
        reply_markup=inline_kb,
    )


def tg_procesar_comando(chat_id: int, texto: str, get_items_fn) -> None:
    cfg = cargar_config_github()
    bot_token = str(cfg.get("telegram_bot_token") or "").strip()
    if not bot_token:
        return

    cmd = texto.strip()
    partes = cmd.split(maxsplit=1)
    comando_base = partes[0].lower()
    argumento = partes[1].strip() if len(partes) > 1 else ""
    md_path = str(cfg.get("changelog_md") or "LISTA_UNIFICADA_2000.md").strip()

    if comando_base in ("/start", "/help", "menu"):
        tg_sincronizar_menu_comandos(bot_token)
        wf_def = str(cfg.get("workflow_id") or "actualizar-2000.yml").strip()
        tg_enviar_mensaje(
            bot_token,
            chat_id,
            f"Panel de control 2000 listo. Workflow por defecto: {wf_def}\n"
            "• Pulsa '▶️ Ejecutar 2000' o /run para lanzar el workflow 2000.\n"
            "• Pulsa '🎛️ Elegir workflow 2000' o /workflows para seleccionar otro .yml.\n"
            "• Pulsa '📋 MD Unificada 2000' o /mdunificada para descargar el MD de la lista unificada 2000.",
        )
    elif cmd in ("▶️ Ejecutar 2000", "▶️ Ejecutar workflow") or comando_base in ("/run", "/run2000"):
        wf_objetivo = argumento if argumento else None
        ok, msg = disparar_workflow_2000(cfg, workflow_override=wf_objetivo)
        tg_enviar_mensaje(bot_token, chat_id, ("✅ " if ok else "❌ ") + msg)
    elif re.fullmatch(r"[A-Za-z0-9._-]+\.ya?ml", cmd):
        ok, msg = disparar_workflow_2000(cfg, workflow_override=cmd)
        tg_enviar_mensaje(bot_token, chat_id, ("✅ " if ok else "❌ ") + msg)
    elif cmd in ("🎛️ Elegir workflow 2000", "🎛️ Elegir workflow") or comando_base in ("/workflows", "/wf"):
        tg_enviar_selector_workflows(bot_token, chat_id, cfg)
    elif cmd in ("📊 Estado 2000", "📊 Estado workflows") or comando_base == "/estado":
        ok, runs, err = obtener_runs_github(cfg, per_page=5)
        if not ok:
            tg_enviar_mensaje(bot_token, chat_id, f"❌ {err}")
        elif not runs:
            tg_enviar_mensaje(bot_token, chat_id, "No hay ejecuciones recientes de 2000.")
        else:
            lineas = ["📊 Últimas 5 ejecuciones (2000) en GitHub Actions:\n"]
            for r in runs:
                lineas.append(f"• {r['name']}: {r['status']} ({r['conclusion']}) — {r['created_at']}")
            tg_enviar_mensaje(bot_token, chat_id, "\n".join(lineas))
    elif cmd in ("📋 MD Unificada 2000", "📋 MD Unificada", "📋 MD unificada") or comando_base in ("/mdunificada", "/md2000"):
        md_unif = generar_md_lista_unificada(cfg)
        tg_enviar_documento(
            bot_token,
            chat_id,
            "LISTA_UNIFICADA_2000.md",
            md_unif.encode("utf-8"),
            caption="Resumen MD de la lista unificada 2000",
        )
    elif cmd in ("📄 Descargar MD 2000", "📄 Descargar MD") or comando_base == "/md":
        ok, contenido, info = descargar_texto_desde_github(md_path, cfg)
        if ok:
            tg_enviar_documento(bot_token, chat_id, os.path.basename(md_path), contenido.encode("utf-8"), caption=f"Archivo 2000: {md_path}")
        else:
            tg_enviar_mensaje(bot_token, chat_id, f"ℹ️ {info}")
    elif cmd in ("📝 MD del JSON 2000", "📝 MD del JSON") or comando_base == "/mdjson":
        actual_items, _, actual_origen = get_items_fn()
        activos = [x for x in actual_items if x.get("activo", True) is not False]
        md_json = generar_md_desde_json(activos, actual_origen)
        tg_enviar_documento(bot_token, chat_id, "RESUMEN_LOGOS_2000.md", md_json.encode("utf-8"), caption="Resumen MD de canales activos 2000")
    else:
        tg_enviar_mensaje(bot_token, chat_id, "Usa /run para ejecutar 2000, /workflows para elegir workflow o /mdunificada para el MD unificado 2000.")


def tg_procesar_callback(chat_id: int, callback_id: str, data: str) -> None:
    cfg = cargar_config_github()
    bot_token = str(cfg.get("telegram_bot_token") or "").strip()
    if not bot_token:
        return

    if data.startswith("run_wf:"):
        wf_nombre = data.split(":", 1)[1].strip()
        ok, msg = disparar_workflow_2000(cfg, workflow_override=wf_nombre)
        tg_responder_callback(bot_token, callback_id, "Lanzado 2000" if ok else "Error")
        tg_enviar_mensaje(bot_token, chat_id, ("✅ " if ok else "❌ ") + msg)


def bucle_telegram(get_items_fn) -> None:
    offset = 0
    ultimo_aviso_sin_config = 0.0
    token_menu_sincronizado = ""
    while True:
        cfg = cargar_config_github()
        enabled = bool(cfg.get("telegram_enabled", True))
        bot_token = str(cfg.get("telegram_bot_token") or "").strip()
        chat_autorizado = str(cfg.get("telegram_chat_id") or "").strip()

        if not enabled:
            time.sleep(5)
            continue

        if not bot_token or not chat_autorizado:
            ahora = time.time()
            if ahora - ultimo_aviso_sin_config > 30:
                print("[Telegram] Falta 'telegram_bot_token' o 'telegram_chat_id' en github_config.json o en el panel.")
                ultimo_aviso_sin_config = ahora
            time.sleep(5)
            continue

        if bot_token != token_menu_sincronizado:
            tg_sincronizar_menu_comandos(bot_token)
            token_menu_sincronizado = bot_token

        try:
            res = tg_request(bot_token, "getUpdates", {"timeout": 25, "offset": offset}, timeout=32)
            if not res.get("ok"):
                print(f"[Telegram] Respuesta no OK de Telegram API: {res}")
                time.sleep(5)
                continue
            for update in res.get("result", []):
                offset = update["update_id"] + 1

                cb = update.get("callback_query")
                if cb:
                    cb_id = cb.get("id")
                    data = str(cb.get("data") or "")
                    msg_cb = cb.get("message") or {}
                    chat_cb = msg_cb.get("chat") or {}
                    chat_id_cb = chat_cb.get("id")
                    if not chat_id_cb or str(chat_id_cb) != chat_autorizado:
                        continue
                    print(f"[Telegram] Callback de {chat_id_cb}: {data}")
                    tg_procesar_callback(chat_id_cb, str(cb_id), data)
                    continue

                mensaje = update.get("message") or {}
                chat = mensaje.get("chat") or {}
                chat_id = chat.get("id")
                texto = mensaje.get("text")
                if not chat_id or not texto:
                    continue
                if str(chat_id) != chat_autorizado:
                    print(f"[Telegram] Mensaje ignorado: chat_id={chat_id} != autorizado={chat_autorizado}")
                    continue
                print(f"[Telegram] Comando de {chat_id}: {texto}")
                tg_procesar_comando(chat_id, texto, get_items_fn)
        except urllib.error.HTTPError as e:
            detalle = e.read().decode("utf-8", errors="replace")
            print(f"[Telegram] Error HTTP {e.code} (revisa el Bot Token): {detalle}")
            time.sleep(8)
        except Exception as e:
            print(f"[Telegram] Error en bucle: {e}")
            time.sleep(5)


def _js_json(obj) -> str:
    return (
        json.dumps(obj, ensure_ascii=False)
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
    )


def generar_html(items: list[dict], orden_grupos: list[str], origen: str, cfg_github: dict) -> str:
    datos_js = _js_json(items)
    orden_grupos_js = _js_json(orden_grupos)
    origen_js = _js_json(origen)
    cfg_gh_js = _js_json(cfg_github)

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<title>Dashboard 2000: Canales + AceStream + MD Unificada + ZIP Repo + Telegram</title>
<style>
  body {{ font-family: Arial, sans-serif; background: #111827; color: #f9fafb; margin: 0; padding: 20px; }}
  .barra {{ display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 14px; align-items: center; }}
  .origen {{ font-size: 13px; color: #93c5fd; background: #1e293b; padding: 8px 12px; border-radius: 6px; margin-bottom: 14px; word-break: break-all; }}
  input, select, button {{ padding: 8px 11px; border-radius: 6px; border: 1px solid #374151; font-size: 13px; }}
  input, select {{ background: #1f2937; color: #fff; }}
  button {{ background: #2563eb; color: #fff; cursor: pointer; font-weight: bold; }}
  button:hover {{ filter: brightness(1.08); }}
  button:disabled {{ opacity: 0.45; cursor: not-allowed; }}
  button.sec {{ background: #374151; }}
  button.ok {{ background: #15803d; }}
  button.gh {{ background: #7c3aed; }}
  button.del {{ background: #991b1b; }}
  button.teal {{ background: #0f766e; }}
  button.amber {{ background: #b45309; }}
  .btn-mini {{ padding: 4px 8px; font-size: 12px; border-radius: 5px; }}

  .panel-gh {{ background: #1e1b4b; border: 1px solid #4c1d95; border-radius: 10px; padding: 12px; margin-bottom: 16px; }}
  .panel-gh h3 {{ margin: 0 0 10px 0; font-size: 14px; color: #ddd6fe; }}
  .grid-gh {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(215px, 1fr)); gap: 8px; }}
  .campo-gh label {{ display: block; font-size: 11px; color: #c4b5fd; margin-bottom: 3px; }}
  .campo-gh input {{ width: 100%; box-sizing: border-box; background: #0f172a; border-color: #4338ca; }}
  .estado-gh {{ margin-top: 10px; font-size: 13px; padding: 8px 10px; border-radius: 6px; display: none; white-space: pre-wrap; }}
  .estado-gh.ok {{ display: block; background: #064e3b; color: #a7f3d0; border: 1px solid #10b981; }}
  .estado-gh.err {{ display: block; background: #7f1d1d; color: #fecaca; border: 1px solid #ef4444; }}
  .estado-gh.info {{ display: block; background: #1e3a8a; color: #bfdbfe; border: 1px solid #3b82f6; }}

  .panel-ops {{ background: #0f172a; border: 1px solid #1e3a8a; border-radius: 10px; padding: 12px; margin-bottom: 16px; }}
  .panel-ops h3 {{ margin: 0 0 10px 0; font-size: 14px; color: #93c5fd; }}
  .runs-box {{ margin-top: 10px; background: #111827; border: 1px solid #263244; border-radius: 8px; padding: 10px; font-size: 12px; }}
  .run-item {{ padding: 5px 0; border-bottom: 1px solid #1f2937; display: flex; flex-wrap: wrap; justify-content: space-between; gap: 6px; }}
  .run-item:last-child {{ border-bottom: none; }}
  .visor-md {{ width: 100%; height: 230px; background: #0b1120; color: #e2e8f0; border: 1px solid #334155; border-radius: 8px; padding: 10px; margin-top: 10px; font-family: monospace; font-size: 12px; box-sizing: border-box; }}

  .panel-categorias {{ background: #1e293b; border: 1px solid #334155; border-radius: 10px; padding: 12px; margin-bottom: 16px; }}
  .panel-categorias h3 {{ margin: 0 0 8px 0; font-size: 14px; color: #93c5fd; }}
  .lista-categorias {{ display: flex; flex-wrap: wrap; gap: 8px; }}
  .chip-cat {{
    background: #0f172a; border: 1px solid #334155; border-radius: 8px; padding: 6px 8px;
    display: flex; align-items: center; gap: 6px; cursor: grab; user-select: none; font-size: 12px;
  }}
  .chip-cat.sin-asignar {{ border-color: #f59e0b; background: #291d0a; }}
  .chip-cat.drag-over {{ border-color: #38bdf8; background: #1e3a8a; }}
  .chip-cat .num {{ color: #93c5fd; font-weight: bold; }}
  .chip-cat .cnt {{ color: #9ca3af; font-size: 11px; }}

  .seccion-grupo {{ background: #161f30; border: 1px solid #2d3a4f; border-radius: 12px; padding: 14px; margin-bottom: 18px; }}
  .seccion-grupo.sin-asignar {{ border-color: #f59e0b; }}
  .cabecera-grupo {{
    display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 8px;
    border-bottom: 1px solid #2d3a4f; padding-bottom: 10px; margin-bottom: 12px;
  }}
  .titulo-grupo {{ font-size: 16px; font-weight: bold; color: #f8fafc; }}
  .badge-grupo {{ background: #2563eb; color: #fff; font-size: 11px; padding: 2px 8px; border-radius: 999px; margin-left: 8px; }}

  .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(320px, 1fr)); gap: 12px; }}
  .tarjeta {{
    background: #1f2937; border: 1px solid #374151; border-radius: 10px; padding: 11px;
    display: flex; flex-direction: column; gap: 7px; cursor: grab;
  }}
  .tarjeta.drag-over {{ border: 2px dashed #38bdf8; background: #1e293b; }}
  .tarjeta.inactivo {{ opacity: 0.48; }}
  .tarjeta.rota {{ border-color: #ef4444; }}
  .raw-box {{ background: #0f172a; border: 1px solid #263244; border-radius: 6px; padding: 6px 8px; font-size: 12px; color: #cbd5e1; word-break: break-word; }}
  .etiqueta-campo {{ font-size: 11px; text-transform: uppercase; letter-spacing: 0.04em; color: #93c5fd; margin-bottom: 2px; display: block; }}
  .img-wrap {{ position: relative; background: #0f172a; border-radius: 6px; height: 84px; display: flex; align-items: center; justify-content: center; overflow: hidden; border: 1px solid #263244; padding: 5px; }}
  .img-wrap img {{ max-width: 100%; max-height: 100%; object-fit: contain; pointer-events: none; }}
  .img-rota-msg {{ display: none; color: #fca5a5; font-size: 12px; text-align: center; padding: 6px; }}
  .img-wrap.rota img {{ display: none; }}
  .img-wrap.rota .img-rota-msg {{ display: block; }}
  .fila {{ display: flex; gap: 6px; align-items: center; }}
  .fila input, .fila select {{ flex: 1; min-width: 0; font-size: 12px; }}
  textarea.json-box {{ width: 100%; height: 240px; background: #0f172a; color: #e5e7eb; border: 1px solid #374151; border-radius: 8px; padding: 10px; margin-top: 14px; font-family: monospace; font-size: 12px; box-sizing: border-box; }}
  .subseccion-card {{ background: #111827; border: 1px solid #2a3649; border-radius: 8px; padding: 8px; margin-top: 4px; display: flex; flex-direction: column; gap: 5px; }}
  .subseccion-titulo {{ font-size: 11px; font-weight: bold; color: #60a5fa; text-transform: uppercase; letter-spacing: 0.04em; border-bottom: 1px solid #1f2937; padding-bottom: 3px; }}
  .panel-ayuda-botones {{ background: #132238; border: 1px solid #2563eb; border-radius: 10px; padding: 12px; margin-bottom: 16px; }}
  .panel-ayuda-botones h3 {{ margin: 0 0 8px 0; font-size: 14px; color: #93c5fd; }}
  .ayuda-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(290px, 1fr)); gap: 8px; font-size: 12px; color: #e2e8f0; }}
  .ayuda-item {{ background: #0f172a; border: 1px solid #1e3a8a; border-radius: 7px; padding: 8px; }}
  .ayuda-item strong {{ color: #60a5fa; display: block; margin-bottom: 3px; }}
  .banner-ayuda-activa {{ background: #172554; border: 1px solid #3b82f6; color: #dbeafe; padding: 9px 12px; border-radius: 8px; margin-bottom: 12px; font-size: 12px; }}
</style>
</head>
<body>
  <h2>Dashboard 2000: Canales + AceStream + MD Unificada + ZIP Repo + Telegram</h2>
  <div id="origenBox" class="origen"></div>

  <div id="bannerAyudaBoton" class="banner-ayuda-activa">
    💡 <b>Modo 2000 activo:</b> Carga un JSON local, súbelo a <code>listas/logos/logos.json</code> <b>sin ejecutar ningún workflow</b>, descarga el <b>ZIP completo del repositorio</b> o gestiona <b>2000</b> desde el panel o Telegram.
  </div>

  <div class="barra">
    <input id="buscar" type="text" placeholder="Buscar por RAW, estandarizado, AceStream, grupo o URL..." style="min-width:250px;">
    <select id="filtroGrupo" onchange="render()">
      <option value="__ALL__">Todas las categorías</option>
    </select>
    <button onclick="setFiltro('todos')">Todos</button>
    <button class="sec" onclick="setFiltro('sin_asignar')">Sin asignar</button>
    <button class="sec" onclick="setFiltro('activos')">Activos</button>
    <button class="sec" onclick="setFiltro('inactivos')">No activos</button>
    <button class="sec" onclick="setFiltro('sin_ace')">Sin AceStream</button>
    <button class="sec" onclick="setFiltro('en_unificada')">En 2000_UNIFICADA</button>
    <button class="sec" onclick="setFiltro('no_unificada')">No en 2000_UNIFICADA</button>
    <button class="del" onclick="setFiltro('rotas')">Logos rotos</button>
    <button class="del" onclick="sacarTodosDePublicar()">🚫 Sacar todos de publicar</button>
    <button class="ok" onclick="activarTodosParaPublicar()">✅ Marcar todos para publicar</button>

    <label class="sec" style="cursor:pointer; display:inline-flex; align-items:center; gap:6px; padding:8px 11px; border-radius:6px; border:1px solid #374151; font-size:13px; font-weight:bold;">
      📂 Cargar JSON local
      <input id="inputJsonLocal" type="file" accept=".json,application/json" style="display:none;" onchange="cargarJsonDesdeArchivoLocal(this)">
    </label>

    <button id="btnRecargar" class="sec" onclick="recargarDatos()">Recargar JSON + IDs</button>
    <button id="btnSyncAce" class="teal" onclick="sincronizarIdsLista()">🔄 Sincronizar IDs 2000</button>
    <button class="sec" onclick="reintentarLogos()">Reintentar logos</button>
    <button class="ok" onclick="guardarEnDisco()">Guardar logos.json (activos)</button>
    <button class="teal" id="btnSubirSinWf" onclick="guardarYSubirSinWorkflow()">⬆️ Subir JSON a GitHub (sin workflow)</button>
    <button class="amber" id="btnZipRepo" onclick="descargarZipRepo()">📦 Descargar ZIP repo</button>
    <button class="gh" id="btnSoloWf" onclick="lanzarWorkflow2000()">▶️ Ejecutar Workflow 2000</button>
    <button class="sec" onclick="descargarJson()">Descargar logos.json</button>
    <button class="sec" onclick="toggleGuiaBotones()">ℹ️ Guía de botones</button>
  </div>

  <div id="panelGuiaBotones" class="panel-ayuda-botones" style="display:none;">
    <h3>📖 Guía de botones (2000)</h3>
    <div class="ayuda-grid">
      <div class="ayuda-item"><strong>📂 Cargar JSON local</strong>Carga un archivo <code>.json</code> desde tu ordenador para editarlo sin disparar workflows.</div>
      <div class="ayuda-item"><strong>⬆️ Subir JSON a GitHub (sin workflow)</strong>Guarda en local y sube el JSON a <code>listas/logos/logos.json</code> <b>sin ejecutar ningún workflow</b>.</div>
      <div class="ayuda-item"><strong>📦 Descargar ZIP repo</strong>Descarga un archivo <code>.zip</code> con todo el repositorio de la rama configurada (por defecto <code>barryteve/1:main</code>).</div>
      <div class="ayuda-item"><strong>▶️ Ejecutar Workflow 2000 / Bot Telegram</strong>Dispara el workflow <b>2000</b> o genera el <b>MD de la lista unificada 2000</b> desde el panel o Telegram.</div>
    </div>
  </div>

  <div class="panel-ops">
    <h3>Workflow 2000, ZIP Repo, Estados, MD Unificada 2000 y MD del Repo</h3>
    <div class="barra" style="margin-bottom:8px;">
      <button class="gh" onclick="lanzarWorkflow2000()">▶️ Ejecutar Workflow 2000</button>
      <button class="amber" onclick="descargarZipRepo()">📦 Descargar ZIP repo</button>
      <button class="sec" onclick="consultarEstadosWorkflow()">📊 Estado workflows 2000</button>
      <button class="teal" onclick="verMdUnificada(false)">📋 Ver MD Unificada 2000</button>
      <button class="teal" onclick="verMdUnificada(true)">⬇️ Descargar MD Unificada 2000</button>
      <button class="sec" onclick="cargarMdRepo('default', false)">📄 Ver MD Repo</button>
      <button class="sec" onclick="cargarMdRepo('default', true)">⬇️ Descargar MD Repo</button>
      <button class="ok" onclick="verMdJson(false)">📝 Ver MD del JSON 2000</button>
      <button class="ok" onclick="verMdJson(true)">⬇️ Descargar MD del JSON 2000</button>
    </div>
    <div class="fila" style="max-width:560px;">
      <input id="rutaMdCustom" type="text" placeholder="Otra ruta .md en repo (ej. README.md o LISTA_UNIFICADA_2000.md)">
      <button class="sec" onclick="cargarMdRepo('custom', false)">Ver MD</button>
      <button class="sec" onclick="cargarMdRepo('custom', true)">Descargar MD</button>
    </div>
    <div id="runsBox" class="runs-box">Pulsa "📊 Estado workflows 2000" para consultar las últimas ejecuciones en GitHub Actions.</div>
    <textarea id="visorMd" class="visor-md" placeholder="Aquí se mostrará el MD de la lista unificada 2000, el .md del repositorio o el MD generado desde logos.json..."></textarea>
  </div>

  <div class="panel-gh">
    <h3>Configuración GitHub, Lista Unificada 2000, Workflow 2000, MD y Telegram (github_config.json)</h3>
    <div class="grid-gh">
      <div class="campo-gh">
        <label>Usuario / Organización (Owner)</label>
        <input id="ghOwner" type="text" placeholder="barryteve">
      </div>
      <div class="campo-gh">
        <label>Repositorio</label>
        <input id="ghRepo" type="text" placeholder="1">
      </div>
      <div class="campo-gh">
        <label>Rama (Branch)</label>
        <input id="ghBranch" type="text" placeholder="main">
      </div>
      <div class="campo-gh">
        <label>Ruta del JSON en el repo</label>
        <input id="ghPath" type="text" placeholder="listas/logos/logos.json">
      </div>
      <div class="campo-gh">
        <label>Lista unificada 2000 (para leer IDs y MD)</label>
        <input id="ghListaPath" type="text" placeholder="2000_UNIFICADA">
      </div>
      <div class="campo-gh">
        <label>Workflow 2000 (.yml)</label>
        <input id="ghWorkflow" type="text" placeholder="actualizar-2000.yml">
      </div>
      <div class="campo-gh">
        <label>Archivo .md en repo</label>
        <input id="ghMdPath" type="text" placeholder="LISTA_UNIFICADA_2000.md">
      </div>
      <div class="campo-gh">
        <label>GitHub Token (Contents + Actions)</label>
        <input id="ghToken" type="password" placeholder="ghp_... / github_pat_...">
      </div>
      <div class="campo-gh">
        <label>Mensaje de commit</label>
        <input id="ghCommitMsg" type="text" placeholder="Actualizar logos.json desde Dashboard 2000">
      </div>
      <div class="campo-gh">
        <label>Telegram Bot Token</label>
        <input id="tgToken" type="password" placeholder="123456:ABC-DEF...">
      </div>
      <div class="campo-gh">
        <label>Telegram Chat ID autorizado</label>
        <input id="tgChatId" type="text" placeholder="123456789">
      </div>
      <div class="campo-gh" style="display:flex; align-items:flex-end; gap:8px;">
        <label style="display:flex; align-items:center; gap:6px; margin:0; font-size:12px; color:#ddd6fe;">
          <input id="tgEnabled" type="checkbox" style="width:auto;"> Bot Telegram 2000 activo
        </label>
        <button class="sec btn-mini" onclick="guardarConfigSolo()">Guardar config</button>
      </div>
    </div>
    <div id="estadoGh" class="estado-gh"></div>
  </div>

  <div class="panel-categorias">
    <div style="display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:8px; margin-bottom:8px;">
      <h3 style="margin:0;">1. Orden de categorías (arrastra las fichas o usa ▲ / ▼)</h3>
      <div class="fila" style="max-width:340px;">
        <input id="nuevaCatInput" type="text" placeholder="Nueva categoría...">
        <button class="sec btn-mini" onclick="agregarCategoria()">+ Añadir</button>
      </div>
    </div>
    <div id="listaCategorias" class="lista-categorias"></div>
  </div>

  <div id="contador" style="margin-bottom:12px; color:#9ca3af;"></div>
  <div id="contenedorGrupos"></div>
  <textarea id="salidaJson" class="json-box" placeholder="JSON final a publicar (solo canales activos 2000, con su código AceStream o vacío)..."></textarea>

<script>
const INICIAL = {datos_js};
let ORIGEN = {origen_js};
const CFG_GH_INICIAL = {cfg_gh_js};

let ordenCategorias = {orden_grupos_js};

function mapearCanales(lista) {{
  return (lista || []).map((item, idx) => ({{
    uid: "ch_" + (idx + 1) + "_" + Math.random().toString(36).slice(2, 7),
    canal_raw: item.canal_raw,
    canal_estandarizado: item.canal_estandarizado,
    sugerencias: item.sugerencias || [item.canal_estandarizado],
    group_title: item.group_title || "SIN ASIGNAR",
    logo: item.logo || "",
    acestream_id: (item.acestream_id || "").trim(),
    en_unificada: Boolean(item.en_unificada),
    listas_origen: Array.isArray(item.listas_origen) ? item.listas_origen : [],
    opciones_logo: item.opciones_logo || [{{ label: "Sin logo", url: item.logo || "" }}],
    activo: item.activo !== undefined ? Boolean(item.activo) : true,
    rota: false,
    reintento: 0
  }}));
}}

let canales = mapearCanales(INICIAL);

function escHtml(v) {{
  return String(v ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}}

let filtro = "todos";
let dragCatIndex = null;
let dragCanalUid = null;

function cargarCamposGithub() {{
  document.getElementById("ghOwner").value = CFG_GH_INICIAL.owner || "";
  document.getElementById("ghRepo").value = CFG_GH_INICIAL.repo || "";
  document.getElementById("ghBranch").value = CFG_GH_INICIAL.branch || "main";
  document.getElementById("ghPath").value = CFG_GH_INICIAL.path || "listas/logos/logos.json";
  document.getElementById("ghListaPath").value = CFG_GH_INICIAL.lista_unificada_path || "2000_UNIFICADA";
  document.getElementById("ghWorkflow").value = CFG_GH_INICIAL.workflow_id || "actualizar-2000.yml";
  document.getElementById("ghMdPath").value = CFG_GH_INICIAL.changelog_md || "LISTA_UNIFICADA_2000.md";
  document.getElementById("ghToken").value = CFG_GH_INICIAL.token || "";
  document.getElementById("ghCommitMsg").value = CFG_GH_INICIAL.commit_message || "Actualizar logos.json desde Dashboard 2000";
  document.getElementById("tgToken").value = CFG_GH_INICIAL.telegram_bot_token || "";
  document.getElementById("tgChatId").value = CFG_GH_INICIAL.telegram_chat_id || "";
  document.getElementById("tgEnabled").checked = Boolean(CFG_GH_INICIAL.telegram_enabled);
}}

function leerCamposGithub() {{
  return {{
    owner: document.getElementById("ghOwner").value.trim(),
    repo: document.getElementById("ghRepo").value.trim(),
    branch: document.getElementById("ghBranch").value.trim() || "main",
    path: document.getElementById("ghPath").value.trim() || "listas/logos/logos.json",
    lista_unificada_path: document.getElementById("ghListaPath").value.trim() || "2000_UNIFICADA",
    workflow_id: document.getElementById("ghWorkflow").value.trim() || "actualizar-2000.yml",
    changelog_md: document.getElementById("ghMdPath").value.trim() || "LISTA_UNIFICADA_2000.md",
    token: document.getElementById("ghToken").value.trim(),
    commit_message: document.getElementById("ghCommitMsg").value.trim() || "Actualizar logos.json desde Dashboard 2000",
    telegram_bot_token: document.getElementById("tgToken").value.trim(),
    telegram_chat_id: document.getElementById("tgChatId").value.trim(),
    telegram_enabled: document.getElementById("tgEnabled").checked
  }};
}}

function mostrarEstadoGh(tipo, texto) {{
  const box = document.getElementById("estadoGh");
  box.className = "estado-gh " + tipo;
  box.textContent = texto;
}}

function cargarJsonDesdeArchivoLocal(inputEl) {{
  const archivo = inputEl.files && inputEl.files[0];
  if (!archivo) return;
  const lector = new FileReader();
  lector.onload = async (ev) => {{
    try {{
      const parsed = JSON.parse(String(ev.target.result || ""));
      const res = await fetch("/cargar_json_estructura", {{
        method: "POST",
        headers: {{ "Content-Type": "application/json" }},
        body: JSON.stringify({{ datos: parsed, nombre_archivo: archivo.name }})
      }});
      const data = await res.json();
      if (!res.ok || !data.ok) {{
        mostrarEstadoGh("err", data.error || "No se pudo procesar el JSON seleccionado.");
        return;
      }}
      ORIGEN = "Archivo local (" + archivo.name + ")";
      ordenCategorias = data.orden_grupos || ordenCategorias;
      canales = mapearCanales(data.items || []);
      render();
      mostrarEstadoGh("ok", `Cargado '${{archivo.name}}' (${{canales.length}} canales) listo para editar y subir sin ejecutar workflow.`);
    }} catch (e) {{
      mostrarEstadoGh("err", "JSON inválido en el archivo seleccionado: " + e.message);
    }} finally {{
      inputEl.value = "";
    }}
  }};
  lector.readAsText(archivo, "utf-8");
}}

async function guardarConfigSolo() {{
  const cfg = leerCamposGithub();
  try {{
    const res = await fetch("/guardar_config", {{
      method: "POST",
      headers: {{ "Content-Type": "application/json" }},
      body: JSON.stringify(cfg)
    }});
    const data = await res.json();
    if (res.ok && data.ok) {{
      mostrarEstadoGh("ok", "Configuración 2000 guardada en github_config.json.");
    }} else {{
      mostrarEstadoGh("err", data.error || "No se pudo guardar la configuración.");
    }}
  }} catch (e) {{
    mostrarEstadoGh("err", "Error de red: " + e.message);
  }}
}}

async function descargarZipRepo() {{
  const btn = document.getElementById("btnZipRepo");
  const cfg = leerCamposGithub();
  if (btn) btn.disabled = true;
  mostrarEstadoGh("info", `Descargando ZIP de '${{cfg.owner}}/${{cfg.repo}}' (rama '${{cfg.branch}}')...`);
  try {{
    const res = await fetch("/descargar_zip_repo", {{
      method: "POST",
      headers: {{ "Content-Type": "application/json" }},
      body: JSON.stringify({{ github: cfg }})
    }});
    if (!res.ok) {{
      let errMsg = "No se pudo descargar el ZIP del repositorio.";
      try {{
        const errJson = await res.json();
        errMsg = errJson.mensaje || errJson.error || errMsg;
      }} catch (_) {{}}
      mostrarEstadoGh("err", errMsg);
      return;
    }}
    const blob = await res.blob();
    const headerDisp = res.headers.get("Content-Disposition") || "";
    const matchName = headerDisp.match(/filename="?([^";]+)"?/i);
    const nombreZip = (matchName && matchName[1]) ? matchName[1] : `${{cfg.repo || "repo"}}-${{cfg.branch || "main"}}.zip`;
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = nombreZip;
    a.click();
    URL.revokeObjectURL(a.href);
    mostrarEstadoGh("ok", `ZIP descargado correctamente: ${{nombreZip}}`);
  }} catch (e) {{
    mostrarEstadoGh("err", "Error de red al descargar ZIP: " + e.message);
  }} finally {{
    if (btn) btn.disabled = false;
  }}
}}

async function recargarDatos() {{
  const btn = document.getElementById("btnRecargar");
  btn.disabled = true;
  mostrarEstadoGh("info", "Recargando logos.json e IDs de AceStream desde la lista 2000...");
  try {{
    const res = await fetch("/recargar");
    const data = await res.json();
    if (!res.ok || !data.ok) {{
      mostrarEstadoGh("err", data.error || "No se pudo recargar el JSON.");
      return;
    }}
    ORIGEN = data.origen || ORIGEN;
    ordenCategorias = data.orden_grupos || ordenCategorias;
    canales = mapearCanales(data.items || []);
    render();
    mostrarEstadoGh("ok", `Recargado correctamente (${{canales.length}} canales desde ${{ORIGEN}}).`);
  }} catch (e) {{
    mostrarEstadoGh("err", "Error de red al recargar: " + e.message);
  }} finally {{
    btn.disabled = false;
  }}
}}

async function sincronizarIdsLista() {{
  const btn = document.getElementById("btnSyncAce");
  const cfg = leerCamposGithub();
  btn.disabled = true;
  mostrarEstadoGh("info", `Leyendo IDs de AceStream desde '${{cfg.lista_unificada_path}}'...`);
  try {{
    const res = await fetch("/sincronizar_ids", {{
      method: "POST",
      headers: {{ "Content-Type": "application/json" }},
      body: JSON.stringify({{
        github: cfg,
        canales: canales.map(c => ({{ uid: c.uid, canal_raw: c.canal_raw, canal_estandarizado: c.canal_estandarizado }}))
      }})
    }});
    const data = await res.json();
    if (!res.ok || !data.ok) {{
      mostrarEstadoGh("err", data.mensaje || data.error || "No se pudieron leer los IDs.");
      return;
    }}
    const mapa = data.ids || {{}};
    const detalles = data.detalles || {{}};
    let encontrados = 0;
    canales.forEach(c => {{
      const det = detalles[c.uid];
      const nuevoId = ((det && det.acestream_id) || mapa[c.uid] || "").trim();
      c.acestream_id = nuevoId;
      if (det) {{
        c.en_unificada = Boolean(det.en_unificada);
        c.listas_origen = Array.isArray(det.listas_origen) ? det.listas_origen : [];
      }} else {{
        c.en_unificada = Boolean(nuevoId);
      }}
      if (nuevoId) encontrados++;
    }});
    render();
    mostrarEstadoGh("ok", `IDs 2000 sincronizados desde ${{data.fuente}}: ${{encontrados}} con canal activo y ${{canales.length - encontrados}} vacíos.`);
  }} catch (e) {{
    mostrarEstadoGh("err", "Error de red: " + e.message);
  }} finally {{
    btn.disabled = false;
  }}
}}

async function lanzarWorkflow2000() {{
  const cfg = leerCamposGithub();
  mostrarEstadoGh("info", `Lanzando workflow 2000 '${{cfg.workflow_id}}'...`);
  try {{
    const res = await fetch("/disparar_workflow", {{
      method: "POST",
      headers: {{ "Content-Type": "application/json" }},
      body: JSON.stringify({{ workflow: cfg.workflow_id, github: cfg }})
    }});
    const data = await res.json();
    mostrarEstadoGh(data.ok ? "ok" : "err", data.mensaje || data.error || "");
  }} catch (e) {{
    mostrarEstadoGh("err", "Error de red: " + e.message);
  }}
}}

async function consultarEstadosWorkflow() {{
  const cfg = leerCamposGithub();
  const box = document.getElementById("runsBox");
  box.textContent = "Consultando ejecuciones de 2000 en GitHub Actions...";
  try {{
    const res = await fetch("/estado_workflows", {{
      method: "POST",
      headers: {{ "Content-Type": "application/json" }},
      body: JSON.stringify({{ github: cfg }})
    }});
    const data = await res.json();
    if (!res.ok || !data.ok) {{
      box.textContent = data.mensaje || data.error || "Error consultando workflows de 2000.";
      return;
    }}
    const runs = data.runs || [];
    if (!runs.length) {{
      box.textContent = "No hay ejecuciones recientes de 2000.";
      return;
    }}
    box.innerHTML = runs.map(r => {{
      const linkHtml = r.html_url ? `<a href="${{r.html_url}}" target="_blank" style="color:#93c5fd;">Ver run</a>` : "";
      return `<div class="run-item"><div><strong>${{r.name}}</strong> — ${{r.status}} (<em>${{r.conclusion}}</em>) · ${{r.created_at}}</div><div>${{linkHtml}}</div></div>`;
    }}).join("");
  }} catch (e) {{
    box.textContent = "Error de red: " + e.message;
  }}
}}

function dispararDescargaTexto(nombreArchivo, contenidoTexto) {{
  const blob = new Blob([contenidoTexto], {{ type: "text/markdown;charset=utf-8" }});
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = nombreArchivo;
  a.click();
  URL.revokeObjectURL(a.href);
}}

async function verMdUnificada(descargar) {{
  const cfg = leerCamposGithub();
  mostrarEstadoGh("info", `Generando MD de la lista unificada 2000 '${{cfg.lista_unificada_path}}'...`);
  try {{
    const res = await fetch("/md_unificada", {{
      method: "POST",
      headers: {{ "Content-Type": "application/json" }},
      body: JSON.stringify({{ github: cfg }})
    }});
    const data = await res.json();
    if (!res.ok || !data.ok) {{
      mostrarEstadoGh("err", data.mensaje || data.error || "No se pudo generar el MD de la lista unificada 2000.");
      return;
    }}
    document.getElementById("visorMd").value = data.markdown || "";
    mostrarEstadoGh("ok", "MD de la lista unificada 2000 generado.");
    if (descargar) {{
      dispararDescargaTexto("LISTA_UNIFICADA_2000.md", data.markdown || "");
    }}
  }} catch (e) {{
    mostrarEstadoGh("err", "Error de red: " + e.message);
  }}
}}

async function cargarMdRepo(tipo, descargar) {{
  const cfg = leerCamposGithub();
  const ruta = tipo === "custom" ? document.getElementById("rutaMdCustom").value.trim() : cfg.changelog_md;
  if (!ruta) {{
    mostrarEstadoGh("err", "Indica una ruta de archivo .md.");
    return;
  }}
  mostrarEstadoGh("info", `Obteniendo '${{ruta}}' desde GitHub...`);
  try {{
    const res = await fetch("/obtener_md", {{
      method: "POST",
      headers: {{ "Content-Type": "application/json" }},
      body: JSON.stringify({{ ruta: ruta, github: cfg }})
    }});
    const data = await res.json();
    if (!res.ok || !data.ok) {{
      mostrarEstadoGh("err", data.mensaje || "No se pudo obtener el MD.");
      return;
    }}
    document.getElementById("visorMd").value = data.contenido || "";
    mostrarEstadoGh("ok", `MD cargado: ${{data.ruta}}`);
    if (descargar) {{
      const baseName = data.ruta.split("/").pop() || "documento.md";
      dispararDescargaTexto(baseName, data.contenido || "");
    }}
  }} catch (e) {{
    mostrarEstadoGh("err", "Error de red: " + e.message);
  }}
}}

async function verMdJson(descargar) {{
  const payload = construirJsonFinal();
  try {{
    const res = await fetch("/md_json", {{
      method: "POST",
      headers: {{ "Content-Type": "application/json" }},
      body: JSON.stringify({{ datos: payload, origen: ORIGEN }})
    }});
    const data = await res.json();
    if (!res.ok || !data.ok) {{
      mostrarEstadoGh("err", data.error || "No se pudo generar el MD del JSON.");
      return;
    }}
    document.getElementById("visorMd").value = data.markdown || "";
    mostrarEstadoGh("ok", "MD 2000 generado a partir de los canales activos a publicar.");
    if (descargar) {{
      dispararDescargaTexto("RESUMEN_LOGOS_2000.md", data.markdown || "");
    }}
  }} catch (e) {{
    mostrarEstadoGh("err", "Error de red: " + e.message);
  }}
}}

function sincronizarCategorias() {{
  canales.forEach(c => {{
    const g = (c.group_title || "SIN ASIGNAR").trim() || "SIN ASIGNAR";
    c.group_title = g;
    if (!ordenCategorias.includes(g)) {{
      ordenCategorias.push(g);
    }}
  }});
}}

function agregarCategoria() {{
  const inp = document.getElementById("nuevaCatInput");
  const val = inp.value.trim();
  if (!val) return;
  if (!ordenCategorias.includes(val)) {{
    ordenCategorias.push(val);
  }}
  inp.value = "";
  render();
}}

function moverCategoria(idx, delta) {{
  const nuevoIdx = idx + delta;
  if (nuevoIdx < 0 || nuevoIdx >= ordenCategorias.length) return;
  const [movida] = ordenCategorias.splice(idx, 1);
  ordenCategorias.splice(nuevoIdx, 0, movida);
  render();
}}

function moverCanalEnGrupo(uid, delta) {{
  const idxActual = canales.findIndex(c => c.uid === uid);
  if (idxActual === -1) return;
  const grupo = canales[idxActual].group_title;
  const indicesGrupo = [];
  canales.forEach((c, i) => {{
    if (c.group_title === grupo) indicesGrupo.push(i);
  }});
  const posEnGrupo = indicesGrupo.indexOf(idxActual);
  const nuevaPosEnGrupo = posEnGrupo + delta;
  if (nuevaPosEnGrupo < 0 || nuevaPosEnGrupo >= indicesGrupo.length) return;

  const idxDestino = indicesGrupo[nuevaPosEnGrupo];
  const temp = canales[idxActual];
  canales[idxActual] = canales[idxDestino];
  canales[idxDestino] = temp;
  render();
}}

function reordenarCanalPorDrop(uidOrigen, uidDestino) {{
  if (!uidOrigen || !uidDestino || uidOrigen === uidDestino) return;
  const idxOrigen = canales.findIndex(c => c.uid === uidOrigen);
  const idxDestino = canales.findIndex(c => c.uid === uidDestino);
  if (idxOrigen === -1 || idxDestino === -1) return;

  const [canalMovido] = canales.splice(idxOrigen, 1);
  canalMovido.group_title = canales[idxDestino > idxOrigen ? idxDestino - 1 : idxDestino].group_title;
  const nuevoIdxDestino = canales.findIndex(c => c.uid === uidDestino);
  canales.splice(nuevoIdxDestino, 0, canalMovido);
  render();
}}

function ordenarAlfabeticamenteGrupo(grupo) {{
  const indices = [];
  const delGrupo = [];
  canales.forEach((c, i) => {{
    if (c.group_title === grupo) {{
      indices.push(i);
      delGrupo.push(c);
    }}
  }});
  delGrupo.sort((a, b) => a.canal_estandarizado.localeCompare(b.canal_estandarizado, "es", {{ numeric: true }}));
  indices.forEach((idxGlobal, pos) => {{
    canales[idxGlobal] = delGrupo[pos];
  }});
  render();
}}

function obtenerCanalesOrdenadosPorCategoria() {{
  sincronizarCategorias();
  const resultado = [];
  ordenCategorias.forEach(cat => {{
    canales.forEach(c => {{
      if (c.group_title === cat) resultado.push(c);
    }});
  }});
  return resultado;
}}

function construirJsonFinal() {{
  return obtenerCanalesOrdenadosPorCategoria()
    .filter(c => Boolean(c.activo))
    .map(c => ({{
      canal_raw: c.canal_raw,
      canal_estandarizado: c.canal_estandarizado,
      group_title: c.group_title,
      logo: c.logo,
      acestream_id: (c.acestream_id || "").trim()
    }}));
}}

function actualizarSalidaJson() {{
  document.getElementById("salidaJson").value = JSON.stringify(construirJsonFinal(), null, 2);
}}

function descargarJson() {{
  const texto = JSON.stringify(construirJsonFinal(), null, 2);
  document.getElementById("salidaJson").value = texto;
  const blob = new Blob([texto], {{ type: "application/json;charset=utf-8" }});
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "logos.json";
  a.click();
  URL.revokeObjectURL(a.href);
}}

async function guardarEnDisco() {{
  const payload = construirJsonFinal();
  actualizarSalidaJson();
  try {{
    const res = await fetch("/guardar", {{
      method: "POST",
      headers: {{ "Content-Type": "application/json" }},
      body: JSON.stringify(payload, null, 2)
    }});
    const data = await res.json();
    if (res.ok && data.ok) {{
      alert(`Guardados ${{payload.length}} canales activos en: ${{data.ruta}}`);
    }} else {{
      alert("Error al guardar: " + (data.error || ""));
    }}
  }} catch (e) {{
    alert("Error de red: " + e.message);
  }}
}}

async function guardarYSubirSinWorkflow() {{
  const btn = document.getElementById("btnSubirSinWf");
  const payload = construirJsonFinal();
  const github = leerCamposGithub();
  actualizarSalidaJson();

  btn.disabled = true;
  mostrarEstadoGh("info", `Subiendo ${{payload.length}} canales activos a '${{github.path}}' sin ejecutar workflow...`);

  try {{
    const res = await fetch("/subir_json_sin_workflow", {{
      method: "POST",
      headers: {{ "Content-Type": "application/json" }},
      body: JSON.stringify({{ datos: payload, github: github }})
    }});
    const data = await res.json();
    if (res.ok && data.ok) {{
      mostrarEstadoGh("ok", data.mensaje);
    }} else {{
      mostrarEstadoGh("err", data.mensaje || data.error || "Error desconocido");
    }}
  }} catch (e) {{
    mostrarEstadoGh("err", "Error de red: " + e.message);
  }} finally {{
    btn.disabled = false;
  }}
}}

function reintentarLogos() {{
  canales.forEach(c => {{ c.rota = false; c.reintento++; }});
  render();
}}

function toggleGuiaBotones() {{
  const p = document.getElementById("panelGuiaBotones");
  if (!p) return;
  p.style.display = (p.style.display === "none" || !p.style.display) ? "block" : "none";
}}

function sacarTodosDePublicar() {{
  const soloVisibles = confirm(
    "¿Quieres sacar de publicar SOLO los canales visibles con el filtro actual?\n\n• Aceptar = Sacar solo los visibles actualmente\n• Cancelar = Sacar TODOS los canales del dashboard"
  );
  canales.forEach(c => {{
    const elVisible = document.querySelector(`[data-uid="${{c.uid}}"]`) !== null;
    if (!soloVisibles || elVisible) {{
      c.activo = false;
    }}
  }});
  render();
}}

function activarTodosParaPublicar() {{
  canales.forEach(c => {{ c.activo = true; }});
  render();
}}

function borrarHashCanal(uid) {{
  const c = canales.find(x => x.uid === uid);
  if (!c) return;
  c.acestream_id = "";
  c.en_unificada = false;
  render();
}}

function setFiltro(f) {{
  filtro = f;
  render();
}}

function construirSrc(url, reintento) {{
  if (!url || !reintento || url.startsWith("data:")) return url;
  return url + (url.includes("?") ? "&" : "?") + "_retry=" + reintento;
}}

function poblarFiltroGrupos() {{
  const sel = document.getElementById("filtroGrupo");
  const valorActual = sel.value || "__ALL__";
  sel.innerHTML = `<option value="__ALL__">Todas las categorías</option>` +
    ordenCategorias.map((g, i) => `<option value="${{g.replace(/"/g, '&quot;')}}">${{i + 1}}. ${{g}}</option>`).join("");
  if ([...sel.options].some(o => o.value === valorActual)) {{
    sel.value = valorActual;
  }}
}}

function renderPanelCategorias() {{
  const cont = document.getElementById("listaCategorias");
  cont.innerHTML = "";
  ordenCategorias.forEach((cat, idx) => {{
    const totalCat = canales.filter(c => c.group_title === cat).length;
    const chip = document.createElement("div");
    chip.className = "chip-cat" + (cat === "SIN ASIGNAR" ? " sin-asignar" : "");
    chip.draggable = true;

    chip.ondragstart = () => {{ dragCatIndex = idx; }};
    chip.ondragover = (e) => {{ e.preventDefault(); chip.classList.add("drag-over"); }};
    chip.ondragleave = () => {{ chip.classList.remove("drag-over"); }};
    chip.ondrop = (e) => {{
      e.preventDefault();
      chip.classList.remove("drag-over");
      if (dragCatIndex !== null && dragCatIndex !== idx) {{
        const [movida] = ordenCategorias.splice(dragCatIndex, 1);
        ordenCategorias.splice(idx, 0, movida);
        dragCatIndex = null;
        render();
      }}
    }};

    const spanNum = document.createElement("span");
    spanNum.className = "num";
    spanNum.textContent = (idx + 1) + ".";

    const spanNom = document.createElement("span");
    spanNom.textContent = cat;

    const spanCnt = document.createElement("span");
    spanCnt.className = "cnt";
    spanCnt.textContent = `(${{totalCat}})`;

    const btnUp = document.createElement("button");
    btnUp.className = "sec btn-mini";
    btnUp.textContent = "▲";
    btnUp.disabled = idx === 0;
    btnUp.onclick = () => moverCategoria(idx, -1);

    const btnDown = document.createElement("button");
    btnDown.className = "sec btn-mini";
    btnDown.textContent = "▼";
    btnDown.disabled = idx === ordenCategorias.length - 1;
    btnDown.onclick = () => moverCategoria(idx, 1);

    chip.append(spanNum, spanNom, spanCnt, btnUp, btnDown);
    cont.appendChild(chip);
  }});
}}

function crearTarjetaCanal(c, posEnGrupo, totalEnGrupo) {{
  const div = document.createElement("div");
  div.className = "tarjeta " + (c.activo ? "" : "inactivo ") + (c.rota ? "rota" : "");
  div.dataset.uid = c.uid;
  div.draggable = true;

  div.ondragstart = (e) => {{
    if (["INPUT", "SELECT", "BUTTON"].includes(e.target.tagName)) {{
      e.preventDefault();
      return;
    }}
    dragCanalUid = c.uid;
  }};
  div.ondragover = (e) => {{ e.preventDefault(); div.classList.add("drag-over"); }};
  div.ondragleave = () => {{ div.classList.remove("drag-over"); }};
  div.ondrop = (e) => {{
    e.preventDefault();
    div.classList.remove("drag-over");
    if (dragCanalUid && dragCanalUid !== c.uid) {{
      reordenarCanalPorDrop(dragCanalUid, c.uid);
      dragCanalUid = null;
    }}
  }};

  const secPub = document.createElement("div");
  secPub.className = "subseccion-card";
  secPub.innerHTML = `<div class="subseccion-titulo">1. Publicación y orden</div>`;

  const filaSup = document.createElement("div");
  filaSup.className = "fila";
  filaSup.style.justifyContent = "space-between";

  const lbl = document.createElement("label");
  const chk = document.createElement("input");
  chk.type = "checkbox";
  chk.checked = c.activo;
  chk.onchange = () => {{ c.activo = chk.checked; render(); }};
  lbl.append(chk, document.createTextNode(c.activo ? " Activo (se publica)" : " No activo (excluido)"));

  const controlesOrden = document.createElement("div");
  controlesOrden.style.display = "flex";
  controlesOrden.style.alignItems = "center";
  controlesOrden.style.gap = "4px";

  const spanPos = document.createElement("span");
  spanPos.style.fontSize = "12px";
  spanPos.style.color = "#93c5fd";
  spanPos.style.fontWeight = "bold";
  spanPos.textContent = `#${{posEnGrupo + 1}}/${{totalEnGrupo}}`;

  const btnIzq = document.createElement("button");
  btnIzq.className = "sec btn-mini";
  btnIzq.textContent = "◄";
  btnIzq.disabled = posEnGrupo === 0;
  btnIzq.onclick = () => moverCanalEnGrupo(c.uid, -1);

  const btnDer = document.createElement("button");
  btnDer.className = "sec btn-mini";
  btnDer.textContent = "►";
  btnDer.disabled = posEnGrupo === totalEnGrupo - 1;
  btnDer.onclick = () => moverCanalEnGrupo(c.uid, 1);

  controlesOrden.append(spanPos, btnIzq, btnDer);
  filaSup.append(lbl, controlesOrden);
  secPub.append(filaSup);

  const secCanal = document.createElement("div");
  secCanal.className = "subseccion-card";
  secCanal.innerHTML = `<div class="subseccion-titulo">2. Nombre y categoría</div>`;

  const rawWrap = document.createElement("div");
  rawWrap.innerHTML = `<span class="etiqueta-campo">Canal RAW (original)</span><div class="raw-box">${{c.canal_raw}}</div>`;

  const estWrap = document.createElement("div");
  estWrap.innerHTML = `<span class="etiqueta-campo">Canal Estandarizado / Sugerido</span>`;
  const filaSug = document.createElement("div");
  filaSug.className = "fila";
  filaSug.style.marginBottom = "5px";
  const selSug = document.createElement("select");
  c.sugerencias.forEach((s, iS) => {{
    const opt = document.createElement("option");
    opt.value = s;
    opt.textContent = iS === 0 ? `Sugerido: ${{s}}` : `Alternativa: ${{s}}`;
    if (s === c.canal_estandarizado) opt.selected = true;
    selSug.appendChild(opt);
  }});
  if (!c.sugerencias.includes(c.canal_estandarizado)) {{
    const optCustom = document.createElement("option");
    optCustom.value = c.canal_estandarizado;
    optCustom.textContent = `Personalizado: ${{c.canal_estandarizado}}`;
    optCustom.selected = true;
    selSug.prepend(optCustom);
  }}
  selSug.onchange = () => {{ c.canal_estandarizado = selSug.value; render(); }};
  filaSug.appendChild(selSug);

  const estInp = document.createElement("input");
  estInp.type = "text";
  estInp.value = c.canal_estandarizado;
  estInp.onchange = () => {{ c.canal_estandarizado = estInp.value.trim(); render(); }};
  estWrap.append(filaSug, estInp);

  const grpWrap = document.createElement("div");
  grpWrap.innerHTML = `<span class="etiqueta-campo">Categoría (group_title)</span>`;
  const selGrp = document.createElement("select");
  ordenCategorias.forEach(g => {{
    const opt = document.createElement("option");
    opt.value = g;
    opt.textContent = g;
    if (g === c.group_title) opt.selected = true;
    selGrp.appendChild(opt);
  }});
  selGrp.onchange = () => {{ c.group_title = selGrp.value; render(); }};
  grpWrap.appendChild(selGrp);
  secCanal.append(rawWrap, estWrap, grpWrap);

  const aceWrap = document.createElement("div");
  aceWrap.className = "subseccion-card";
  const estadoUnifTexto = c.en_unificada ? "✅ En 2000_UNIFICADA" : "❌ No está en 2000_UNIFICADA";
  const estadoUnifColor = c.en_unificada ? "#4ade80" : "#f87171";
  const origenTexto = (c.listas_origen && c.listas_origen.length) ? c.listas_origen.join(", ") : "Origen no detectado";
  const acePublicadoTexto = (c.acestream_id || "").trim() || "Sin código publicado";
  aceWrap.innerHTML = `
    <div class="subseccion-titulo">3. Estado en 2000_UNIFICADA y Hash AceStream</div>
    <div style="font-size:12px; color:${{estadoUnifColor}}; font-weight:bold;">${{estadoUnifTexto}}</div>
    <div style="font-size:11px; color:#cbd5e1; word-break:break-all;">Código AceStream publicado: <code>${{acePublicadoTexto}}</code></div>
    <div style="font-size:11px; color:#93c5fd;">Lista de origen 2000 (2001–2012): <b>${{origenTexto}}</b></div>
  `;
  const filaAce = document.createElement("div");
  filaAce.className = "fila";
  const aceInp = document.createElement("input");
  aceInp.type = "text";
  aceInp.value = c.acestream_id || "";
  aceInp.placeholder = "Código AceStream publicado...";
  aceInp.onchange = () => {{
    c.acestream_id = aceInp.value.trim();
    c.en_unificada = Boolean(c.acestream_id);
    actualizarSalidaJson();
  }};
  const btnBorrarHash = document.createElement("button");
  btnBorrarHash.className = "del btn-mini";
  btnBorrarHash.textContent = "🗑️ Borrar hash";
  btnBorrarHash.onclick = () => borrarHashCanal(c.uid);
  filaAce.append(aceInp, btnBorrarHash);
  aceWrap.append(filaAce);

  const secLogo = document.createElement("div");
  secLogo.className = "subseccion-card";
  secLogo.innerHTML = `<div class="subseccion-titulo">4. Logo del canal</div>`;

  const imgWrap = document.createElement("div");
  const sinLogo = !c.logo || !c.logo.trim();
  imgWrap.className = "img-wrap " + ((c.rota || sinLogo) ? "rota" : "");
  const img = document.createElement("img");
  if (!sinLogo) {{
    img.src = construirSrc(c.logo, c.reintento);
    img.onload = () => {{ if (c.rota) {{ c.rota = false; render(); }} }};
    img.onerror = () => {{ if (!c.rota) {{ c.rota = true; render(); }} }};
  }}
  const msgRota = document.createElement("div");
  msgRota.className = "img-rota-msg";
  msgRota.textContent = sinLogo ? "Sin imagen asignada" : "Logo no disponible — selecciona otra opción";
  imgWrap.append(img, msgRota);

  const filaOpcLogo = document.createElement("div");
  filaOpcLogo.className = "fila";
  const selLogo = document.createElement("select");
  c.opciones_logo.forEach((op, iL) => {{
    const opt = document.createElement("option");
    opt.value = op.url;
    opt.textContent = `Logo ${{iL + 1}}: ${{op.label}}`;
    if (op.url === c.logo) opt.selected = true;
    selLogo.appendChild(opt);
  }});
  if (!c.opciones_logo.some(o => o.url === c.logo)) {{
    const optUrl = document.createElement("option");
    optUrl.value = c.logo;
    optUrl.textContent = "Logo personalizado";
    optUrl.selected = true;
    selLogo.prepend(optUrl);
  }}
  selLogo.onchange = () => {{
    c.logo = selLogo.value;
    c.rota = false;
    c.reintento++;
    render();
  }};
  filaOpcLogo.appendChild(selLogo);

  const filaUrl = document.createElement("div");
  filaUrl.className = "fila";
  const urlInp = document.createElement("input");
  urlInp.type = "text";
  urlInp.value = c.logo;
  urlInp.placeholder = "Pega aquí la URL del logo...";
  const btnOk = document.createElement("button");
  btnOk.textContent = "OK";
  btnOk.onclick = () => {{
    c.logo = urlInp.value.trim();
    c.rota = false;
    c.reintento++;
    render();
  }};
  filaUrl.append(urlInp, btnOk);
  secLogo.append(imgWrap, filaOpcLogo, filaUrl);

  div.append(secPub, secCanal, aceWrap, secLogo);
  return div;
}}

function render() {{
  sincronizarCategorias();
  poblarFiltroGrupos();
  renderPanelCategorias();
  actualizarSalidaJson();

  const rotas = canales.filter(c => c.rota).length;
  const sinAsignar = canales.filter(c => c.group_title === "SIN ASIGNAR").length;
  const activos = canales.filter(c => c.activo).length;
  const inactivos = canales.filter(c => !c.activo).length;
  const sinAce = canales.filter(c => !(c.acestream_id || "").trim()).length;
  document.getElementById("origenBox").textContent =
    "Origen 2000: " + ORIGEN + " | Categorías: " + ordenCategorias.length + " | Canales: " + canales.length +
    " (Activos a publicar: " + activos + " | No activos excluidos: " + inactivos +
    " | Sin AceStream: " + sinAce + " | Sin asignar: " + sinAsignar + " | Logos rotos: " + rotas + ")";

  const q = document.getElementById("buscar").value.toLowerCase().trim();
  const grupoSel = document.getElementById("filtroGrupo").value;

  const cumpleFiltro = (c) => {{
    if (filtro === "activos" && !c.activo) return false;
    if (filtro === "inactivos" && c.activo) return false;
    if (filtro === "sin_ace" && (c.acestream_id || "").trim()) return false;
    if (filtro === "en_unificada" && !c.en_unificada) return false;
    if (filtro === "no_unificada" && c.en_unificada) return false;
    if (filtro === "rotas" && !c.rota) return false;
    if (filtro === "sin_asignar" && c.group_title !== "SIN ASIGNAR") return false;
    if (grupoSel !== "__ALL__" && c.group_title !== grupoSel) return false;
    if (!q) return true;
    return (
      c.canal_raw.toLowerCase().includes(q) ||
      c.canal_estandarizado.toLowerCase().includes(q) ||
      (c.acestream_id || "").toLowerCase().includes(q) ||
      c.group_title.toLowerCase().includes(q) ||
      c.logo.toLowerCase().includes(q)
    );
  }};

  const visiblesTotales = canales.filter(cumpleFiltro).length;
  document.getElementById("contador").textContent =
    `Mostrando ${{visiblesTotales}} de ${{canales.length}} canales 2000 (los marcados como "No activo" no se incluyen en el JSON ni se suben a la lista unificada 2000)`;

  const contenedor = document.getElementById("contenedorGrupos");
  contenedor.innerHTML = "";

  ordenCategorias.forEach((cat, idxCat) => {{
    if (grupoSel !== "__ALL__" && cat !== grupoSel) return;
    if (filtro === "sin_asignar" && cat !== "SIN ASIGNAR") return;

    const canalesDelGrupo = canales.filter(c => c.group_title === cat);
    const visiblesGrupo = canalesDelGrupo.filter(cumpleFiltro);
    if (visiblesGrupo.length === 0 && (q || filtro !== "todos")) return;

    const sec = document.createElement("div");
    sec.className = "seccion-grupo" + (cat === "SIN ASIGNAR" ? " sin-asignar" : "");

    const cab = document.createElement("div");
    cab.className = "cabecera-grupo";

    const izq = document.createElement("div");
    izq.innerHTML = `<span class="titulo-grupo">${{idxCat + 1}}. ${{cat}}</span><span class="badge-grupo">${{canalesDelGrupo.length}} canales</span>`;

    const der = document.createElement("div");
    der.style.display = "flex";
    der.style.gap = "6px";

    const btnAz = document.createElement("button");
    btnAz.className = "sec btn-mini";
    btnAz.textContent = "Ordenar A→Z";
    btnAz.onclick = () => ordenarAlfabeticamenteGrupo(cat);

    const btnSubir = document.createElement("button");
    btnSubir.className = "sec btn-mini";
    btnSubir.textContent = "▲ Subir grupo";
    btnSubir.disabled = idxCat === 0;
    btnSubir.onclick = () => moverCategoria(idxCat, -1);

    const btnBajar = document.createElement("button");
    btnBajar.className = "sec btn-mini";
    btnBajar.textContent = "▼ Bajar grupo";
    btnBajar.disabled = idxCat === ordenCategorias.length - 1;
    btnBajar.onclick = () => moverCategoria(idxCat, 1);

    der.append(btnAz, btnSubir, btnBajar);
    cab.append(izq, der);
    sec.appendChild(cab);

    const grid = document.createElement("div");
    grid.className = "grid";

    visiblesGrupo.forEach(c => {{
      const posReal = canalesDelGrupo.findIndex(x => x.uid === c.uid);
      grid.appendChild(crearTarjetaCanal(c, posReal, canalesDelGrupo.length));
    }});

    sec.appendChild(grid);
    contenedor.appendChild(sec);
  }});
}}

document.getElementById("buscar").oninput = render;
cargarCamposGithub();
render();
</script>
</body>
</html>"""


def main():
    items, orden_grupos, origen = cargar_items_iniciales()
    ruta_guardar = obtener_ruta_logos_local()

    def obtener_estado_memoria():
        return items, orden_grupos, origen

    hilo_tg = threading.Thread(target=bucle_telegram, args=(obtener_estado_memoria,), daemon=True)
    hilo_tg.start()

    def responder_json(handler: SimpleHTTPRequestHandler, status: int, obj: dict):
        resp = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        handler.send_response(status)
        handler.send_header("Content-Type", "application/json; charset=utf-8")
        handler.send_header("Content-Length", str(len(resp)))
        handler.end_headers()
        handler.wfile.write(resp)

    class Manejador(SimpleHTTPRequestHandler):
        def do_GET(self):
            nonlocal items, orden_grupos, origen
            ruta_limpia = urllib.parse.urlparse(self.path).path

            if ruta_limpia == "/recargar":
                try:
                    items, orden_grupos, origen = cargar_items_iniciales()
                    responder_json(self, 200, {
                        "ok": True,
                        "items": items,
                        "orden_grupos": orden_grupos,
                        "origen": origen,
                    })
                except Exception as e:
                    responder_json(self, 500, {"ok": False, "error": str(e)})
                return

            html_bytes = generar_html(items, orden_grupos, origen, cargar_config_github()).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html_bytes)))
            self.end_headers()
            self.wfile.write(html_bytes)

        def do_POST(self):
            nonlocal items, orden_grupos, origen
            longitud = int(self.headers.get("Content-Length", "0"))
            cuerpo = self.rfile.read(longitud).decode("utf-8")
            ruta_limpia = urllib.parse.urlparse(self.path).path

            if ruta_limpia == "/descargar_zip_repo":
                try:
                    req_obj = json.loads(cuerpo) if cuerpo.strip() else {}
                    gh_cfg = req_obj.get("github", {})
                    if isinstance(gh_cfg, dict) and gh_cfg:
                        guardar_config_github(gh_cfg)
                    ok, zip_bytes, nombre_zip, msg = descargar_zip_repositorio(cargar_config_github())
                    if not ok:
                        responder_json(self, 400, {"ok": False, "mensaje": msg})
                        return
                    self.send_response(200)
                    self.send_header("Content-Type", "application/zip")
                    self.send_header("Content-Disposition", f'attachment; filename="{nombre_zip}"')
                    self.send_header("Content-Length", str(len(zip_bytes)))
                    self.end_headers()
                    self.wfile.write(zip_bytes)
                except Exception as e:
                    responder_json(self, 500, {"ok": False, "mensaje": str(e)})

            elif ruta_limpia == "/cargar_json_estructura":
                try:
                    req_obj = json.loads(cuerpo)
                    datos_json = req_obj.get("datos")
                    nombre_arch = str(req_obj.get("nombre_archivo") or "local.json")
                    cfg_actual = cargar_config_github()
                    ex_ace, norm_ace, _ = obtener_mapa_acestream_repo(cfg_actual)
                    estado_unif = obtener_estado_unificada_y_origenes(cfg_actual)
                    nuevos_items, nuevos_grupos = procesar_estructura_json(datos_json, ex_ace, norm_ace, estado_unif)
                    if not nuevos_items:
                        responder_json(self, 400, {"ok": False, "error": "El JSON no contiene canales válidos."})
                        return
                    items = nuevos_items
                    orden_grupos = nuevos_grupos
                    origen = f"Archivo local ({nombre_arch})"
                    responder_json(self, 200, {
                        "ok": True,
                        "items": items,
                        "orden_grupos": orden_grupos,
                        "origen": origen,
                    })
                except Exception as e:
                    responder_json(self, 500, {"ok": False, "error": str(e)})

            elif ruta_limpia == "/guardar":
                try:
                    datos = json.loads(cuerpo)
                    if isinstance(datos, list):
                        datos = [x for x in datos if x.get("activo", True) is not False]
                    destino = obtener_ruta_logos_local()
                    with open(destino, "w", encoding="utf-8") as f:
                        json.dump(datos, f, ensure_ascii=False, indent=2)
                        f.write("\n")
                    responder_json(self, 200, {"ok": True, "ruta": destino})
                except Exception as e:
                    responder_json(self, 500, {"ok": False, "error": str(e)})

            elif ruta_limpia == "/guardar_config":
                try:
                    cfg_req = json.loads(cuerpo)
                    guardar_config_github(cfg_req)
                    responder_json(self, 200, {"ok": True})
                except Exception as e:
                    responder_json(self, 500, {"ok": False, "error": str(e)})

            elif ruta_limpia == "/sincronizar_ids":
                try:
                    req_obj = json.loads(cuerpo)
                    gh_cfg = req_obj.get("github", {})
                    guardar_config_github(gh_cfg)
                    cfg_actual = cargar_config_github()
                    ex_ace, norm_ace, fuente = obtener_mapa_acestream_repo(cfg_actual)
                    if not fuente:
                        responder_json(self, 404, {"ok": False, "mensaje": "No se encontró archivo de lista unificada 2000 en GitHub ni en local."})
                        return
                    estado_unif = obtener_estado_unificada_y_origenes(cfg_actual)
                    ids_res = {}
                    detalles_res = {}
                    for ch in req_obj.get("canales", []):
                        uid = str(ch.get("uid") or "")
                        raw = str(ch.get("canal_raw") or "")
                        est = str(ch.get("canal_estandarizado") or "")
                        info_u = resolver_info_unificada_canal(raw, est, "", estado_unif)
                        ace_val = info_u["acestream_id"] if info_u["en_unificada"] else resolver_acestream_canal(raw, est, "", ex_ace, norm_ace)
                        ids_res[uid] = ace_val
                        detalles_res[uid] = {
                            "en_unificada": info_u["en_unificada"],
                            "acestream_id": ace_val,
                            "listas_origen": info_u["listas_origen"],
                        }
                    responder_json(self, 200, {
                        "ok": True,
                        "ids": ids_res,
                        "detalles": detalles_res,
                        "fuente": estado_unif.get("fuente_unificada") or fuente,
                    })
                except Exception as e:
                    responder_json(self, 500, {"ok": False, "mensaje": str(e)})

            elif ruta_limpia == "/disparar_workflow":
                try:
                    req_obj = json.loads(cuerpo)
                    gh_cfg = req_obj.get("github", {})
                    wf_req = str(req_obj.get("workflow") or "").strip() or None
                    guardar_config_github(gh_cfg)
                    ok, msg = disparar_workflow_2000(cargar_config_github(), workflow_override=wf_req)
                    responder_json(self, 200 if ok else 400, {"ok": ok, "mensaje": msg})
                except Exception as e:
                    responder_json(self, 500, {"ok": False, "mensaje": str(e)})

            elif ruta_limpia == "/estado_workflows":
                try:
                    req_obj = json.loads(cuerpo)
                    gh_cfg = req_obj.get("github", {})
                    guardar_config_github(gh_cfg)
                    ok, runs, msg = obtener_runs_github(cargar_config_github(), per_page=8)
                    responder_json(self, 200 if ok else 400, {"ok": ok, "runs": runs, "mensaje": msg})
                except Exception as e:
                    responder_json(self, 500, {"ok": False, "mensaje": str(e)})

            elif ruta_limpia == "/md_unificada":
                try:
                    req_obj = json.loads(cuerpo) if cuerpo.strip() else {}
                    gh_cfg = req_obj.get("github", {})
                    if isinstance(gh_cfg, dict) and gh_cfg:
                        guardar_config_github(gh_cfg)
                    md_unif = generar_md_lista_unificada(cargar_config_github())
                    responder_json(self, 200, {"ok": True, "markdown": md_unif})
                except Exception as e:
                    responder_json(self, 500, {"ok": False, "error": str(e)})

            elif ruta_limpia == "/obtener_md":
                try:
                    req_obj = json.loads(cuerpo)
                    ruta_md = req_obj.get("ruta", "")
                    gh_cfg = req_obj.get("github", {})
                    guardar_config_github(gh_cfg)
                    ok, contenido, info = descargar_texto_desde_github(ruta_md, cargar_config_github())
                    responder_json(
                        self,
                        200 if ok else 404,
                        {"ok": ok, "contenido": contenido, "ruta": info, "mensaje": info},
                    )
                except Exception as e:
                    responder_json(self, 500, {"ok": False, "mensaje": str(e)})

            elif ruta_limpia == "/md_json":
                try:
                    req_obj = json.loads(cuerpo)
                    datos = req_obj.get("datos", [])
                    orig = req_obj.get("origen", origen)
                    md_txt = generar_md_desde_json(datos, orig)
                    responder_json(self, 200, {"ok": True, "markdown": md_txt})
                except Exception as e:
                    responder_json(self, 500, {"ok": False, "error": str(e)})

            elif ruta_limpia == "/subir_json_sin_workflow":
                try:
                    req_obj = json.loads(cuerpo)
                    datos = req_obj.get("datos", [])
                    if isinstance(datos, list):
                        datos = [x for x in datos if x.get("activo", True) is not False]
                    gh_cfg = req_obj.get("github", {})

                    contenido_str = json.dumps(datos, ensure_ascii=False, indent=2) + "\n"
                    destino = obtener_ruta_logos_local()
                    with open(destino, "w", encoding="utf-8") as f:
                        f.write(contenido_str)

                    guardar_config_github(gh_cfg)
                    ok, msg = subir_json_github(contenido_str, cargar_config_github())
                    responder_json(self, 200 if ok else 400, {"ok": ok, "mensaje": msg})
                except Exception as e:
                    responder_json(self, 500, {"ok": False, "mensaje": str(e)})

            else:
                self.send_response(404)
                self.end_headers()

        def log_message(self, format, *args):
            pass

    with socketserver.TCPServer(("127.0.0.1", 0), Manejador) as httpd:
        url = f"http://127.0.0.1:{httpd.server_address[1]}"
        print("==========================================")
        print("DASHBOARD 2000 LISTO EN:", url)
        print("Carpeta local:", obtener_carpeta_trabajo())
        print("Ruta local logos.json:", ruta_guardar)
        print("Origen 2000:", origen, "| Canales:", len(items))
        print("==========================================")
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nCerrado.")


if __name__ == "__main__":
    main()
