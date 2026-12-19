import base64
import datetime
import html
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


ARCHIVO_CONFIG_GITHUB = "github_config_3000.json"
BLOQUEO_ESTADO = threading.Lock()


def obtener_carpeta_trabajo() -> str:
    carpeta_script = os.path.dirname(os.path.abspath(__file__))
    if "system32" in carpeta_script.lower():
        carpeta_script = os.path.expanduser("~")

    candidatos = [
        carpeta_script,
        os.path.abspath(os.path.join(carpeta_script, "..")),
        os.path.abspath(os.path.join(carpeta_script, "..", "..")),
    ]
    for cand in candidatos:
        if os.path.isdir(os.path.join(cand, "listas")) or os.path.isdir(os.path.join(cand, ".git")):
            return cand
    return carpeta_script


def asegurar_gitignore(carpeta_base: str) -> None:
    ruta_gi = os.path.join(carpeta_base, ".gitignore")
    entradas_necesarias = [ARCHIVO_CONFIG_GITHUB, "*.pyc", "__pycache__/"]
    existente = ""
    if os.path.isfile(ruta_gi):
        try:
            with open(ruta_gi, "r", encoding="utf-8") as f:
                existente = f.read()
        except Exception:
            return

    lineas_actuales = {ln.strip() for ln in existente.splitlines() if ln.strip()}
    faltan = [e for e in entradas_necesarias if e not in lineas_actuales]
    if not faltan:
        return

    try:
        with open(ruta_gi, "a", encoding="utf-8") as f:
            if existente and not existente.endswith("\n"):
                f.write("\n")
            for item in faltan:
                f.write(f"{item}\n")
    except Exception:
        pass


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
    texto_esc = html.escape(str(texto))
    sub_esc = html.escape(str(subtexto))
    if subtexto:
        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="240" height="96">'
            f'<rect width="240" height="96" rx="12" fill="{fondo}"/>'
            f'<text x="120" y="45" font-family="Arial,sans-serif" font-size="18" '
            f'font-weight="bold" fill="{color}" text-anchor="middle">{texto_esc}</text>'
            f'<text x="120" y="70" font-family="Arial,sans-serif" font-size="12" '
            f'fill="{color}" opacity="0.88" text-anchor="middle">{sub_esc}</text>'
            f"</svg>"
        )
    else:
        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="240" height="96">'
            f'<rect width="240" height="96" rx="12" fill="{fondo}"/>'
            f'<text x="120" y="54" font-family="Arial,sans-serif" font-size="19" '
            f'font-weight="bold" fill="{color}" text-anchor="middle">{texto_esc}</text>'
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
        ("Documentales por M+ (TV-Logos)", "https://raw.githubusercontent.com/tv-logo/tv-logos/main/countries/spain/documentales-por-movistar-plus-es.png"),
        ("M+ Documentales (Distintivo)", svg_img("M+ DOCUMENTALES", "#0f766e", "#ffffff")),
    ],
}


def limpiar_texto_canal(raw: str) -> str:
    s = unicodedata.normalize("NFKD", str(raw or ""))
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = re.sub(
        r"[\U0001F1E0-\U0001F1FF\U0001F300-\U0001FAFF\u2600-\u27BF🔹▫️💯📍🏀🏁🐸🎱🚴‍♂️♨️🏆🏅⚽🇺🇸📺🥊]",
        " ",
        s,
    )
    s = re.sub(r"\[[^\]]*\]|\([^)]*\)|<[^>]*>", " ", s)
    s = re.sub(
        r"\b(1080p?|720p?|FHDp?|SDp?|FHD|HD|4K|UHD|HDR|TR|Spain|TVE)\b",
        " ",
        s,
        flags=re.IGNORECASE,
    )
    s = re.sub(r"[*]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def construir_nombre_final(canal_norm: str, acestream_id: str) -> str:
    base = re.sub(r"\*+", "", str(canal_norm or "")).strip()
    base = re.sub(r"\b[0-9a-fA-F]{4}\b", "", base)
    base = re.sub(r"\s+", " ", base).strip()

    sufijo = str(acestream_id or "").strip()[-4:].lower()
    if sufijo and not re.search(rf"(?:^|\s){re.escape(sufijo)}$", base, re.IGNORECASE):
        return f"{base} {sufijo}".strip()
    return base


def clave_normalizada_match(texto: str) -> str:
    return limpiar_texto_canal(texto).lower()


def sugerir_group_title(raw: str, estandarizado: str = "") -> str:
    texto = f"{raw} {estandarizado}"
    limpio = limpiar_texto_canal(texto).lower()

    if "nba" in limpio:
        return "NBA"
    if "baloncesto" in limpio or "basket" in limpio:
        if "dazn" in limpio:
            return "DAZN BALONCESTO"
        if "movistar" in limpio or "m+" in limpio or "m." in limpio:
            return "MOVISTAR BALONCESTO"
        return "MAS DEPORTE"
    if "golf" in limpio:
        return "GOLF"
    if "tennis" in limpio:
        return "TENNIS"
    if "f1" in limpio or "formula 1" in limpio or "moto" in limpio:
        return "F1 Y MOTO GP"
    if "hypermotion" in limpio:
        return "Hypermotion"
    if "rfef" in limpio or "federacion" in limpio:
        return "RFEF"
    if "campeones" in limpio:
        return "LA LIGA DE CAMPEONES"
    if "laliga" in limpio or "la liga" in limpio:
        if "dazn" in limpio:
            return "DAZN"
        return "LA LIGA"
    if "dazn" in limpio:
        return "DAZN"
    if any(k in limpio for k in ("movistar deportes", "deportes por movistar", "m+ deportes", "m. deportes", "m deportes", "vamos")):
        return "MOVISTAR DEPORTES"
    if any(k in limpio for k in ("eurosport", "esport", "teledeporte", "tdp", "ufc", "bein", "fox sports", "nbc sports", "sport tv", "gol")):
        return "MAS DEPORTE"
    if any(k in limpio for k in ("axn", "calle 13", "syfy", "hbo max", "skyshowtime", "sky showtime", "accion", "comedia", "drama", "estrenos", "hits", "indie", "thriller", "clasicos", "cine")):
        return "Cine y Series"
    if any(k in limpio for k in ("24 horas", "24h", "a punt", "antena 3", "cuatro", "la 1", "la 2", "la sexta", "lasexta", "telecinco", "rtve", "azteca")):
        return "TDT y generalistas"
    return "OTROS"


def sugerir_nombres_estandar(raw: str) -> list[str]:
    limpio = limpiar_texto_canal(raw)
    low = limpio.lower()
    sugerencias = []

    def add(val: str):
        val = val.strip()
        if val and val not in sugerencias:
            sugerencias.append(val)

    if "24 horas" in low or low == "24h":
        add("24h")
        add("24 Horas")
    elif "a punt" in low:
        add("À Punt")
    elif "antena 3" in low:
        add("Antena 3")
    elif "axn movies" in low:
        add("AXN Movies")
    elif "axn" in low:
        add("AXN")
    elif "azteca deportes" in low:
        add("Azteca Deportes")
    elif "azteca 7" in low:
        add("Azteca 7")
    elif "bein sports 2" in low:
        add("beIN Sports 2")
    elif "bein sports 3" in low:
        add("beIN Sports 3")
    elif "calle 13" in low:
        add("Calle 13")
    elif "caza y pesca" in low:
        add("Caza y Pesca")
    elif "cuatro" in low:
        add("Cuatro")
    elif "telecinco" in low:
        add("Telecinco")
    elif "la sexta" in low or "lasexta" in low:
        add("laSexta")
    elif "la 1" in low:
        add("La 1")
    elif "la 2" in low:
        add("La 2")
    elif "teledeporte" in low or re.search(r"\btdp\b", low):
        add("Teledeporte")
    elif "esport 3" in low or "esport3" in low:
        add("Esport3")
    elif "eurosport 1" in low:
        add("Eurosport 1")
    elif "eurosport 2" in low:
        add("Eurosport 2")
    elif "fox sports 2" in low:
        add("Fox Sports 2")
    elif "gol tv" in low or low == "gol":
        add("GOL PLAY")
        add("GOL TV")
    elif "hbo max" in low:
        add("HBO Max Avances")
        add("Max")
    elif "real madrid tv" in low:
        add("Real Madrid TV")
    elif "dazn" in low:
        m_num = re.search(r"\bdazn\s*([1-4])\b", low)
        if m_num:
            add(f"DAZN {m_num.group(1)}")
        elif "f1" in low or "formula 1" in low:
            add("DAZN F1")
        elif "moto" in low:
            add("DAZN MotoGP")
        elif "baloncesto" in low:
            m_b = re.search(r"baloncesto\s*([23])", low)
            add(f"DAZN Baloncesto {m_b.group(1)}" if m_b else "DAZN Baloncesto")
        elif "liga" in low:
            m_l = re.search(r"li?ga\s*([2-5])", low)
            add(f"DAZN LaLiga {m_l.group(1)}" if m_l else "DAZN LaLiga")
        else:
            add("DAZN")
    elif "hypermotion" in low:
        m_h = re.search(r"hypermotion\s*([1-5])", low)
        add(f"LaLiga Hypermotion {m_h.group(1)}" if m_h else "LaLiga Hypermotion")
    elif "campeones" in low:
        m_c = re.search(r"campeones\s*([1-8])", low)
        add(f"Liga de Campeones {m_c.group(1)} por Movistar+" if m_c else "Liga de Campeones por Movistar+")
    elif "vamos" in low:
        m_v = re.search(r"vamos\s*([23])", low)
        add(f"Vamos {m_v.group(1)} por Movistar+" if m_v else "Vamos por Movistar+")
    elif "baloncesto" in low and ("m+" in low or "movistar" in low):
        m_mb = re.search(r"baloncesto\s*([2-5])", low)
        add(f"Baloncesto {m_mb.group(1)} por Movistar+" if m_mb else "Baloncesto por Movistar+")
    elif "golf" in low and ("m+" in low or "movistar" in low):
        m_mg = re.search(r"golf\s*([2])", low)
        add(f"Golf {m_mg.group(1)} por Movistar+" if m_mg else "Golf por Movistar+")
    elif "deportes" in low and ("m+" in low or "movistar" in low or re.match(r"^m[\s.]+deportes", low)):
        m_md = re.search(r"deportes\s*([2-8])", low)
        add(f"Deportes {m_md.group(1)} por Movistar+" if m_md else "Deportes por Movistar+")
    elif ("laliga" in low or "la liga" in low) and ("m+" in low or "movistar" in low or re.match(r"^m[\s.]+la\s*liga", low)):
        m_ml = re.search(r"li?ga\s*([2-4])", low)
        add(f"LaLiga {m_ml.group(1)} por Movistar+" if m_ml else "LaLiga por Movistar+")
    elif "documentales" in low:
        add("Documentales por Movistar+")
    elif "originales" in low:
        add("Originales por Movistar+")
    elif "accion" in low:
        add("Acción por Movistar+")
    elif "comedia" in low:
        add("Comedia por Movistar+")
    elif "drama" in low:
        add("Drama por Movistar+")
    elif "estrenos" in low:
        add("Estrenos por Movistar+")
    elif "hits" in low:
        add("Hits por Movistar+")
    elif "indie" in low:
        add("Indie por Movistar+")
    elif "thriller" in low:
        add("Suspense por Movistar+")
    elif "clasicos" in low:
        add("Clásicos por Movistar+")
    elif "cine espanol" in low:
        add("Cine Español por Movistar+")
    elif "movistar plus" in low or re.fullmatch(r"m\+?", low):
        add("Movistar Plus+")
    elif "sky showtime" in low or "skyshowtime" in low:
        add("SkyShowtime")
    elif "sky sport f1" in low or "sky sport formula" in low:
        add("Sky Sports F1")
    elif "sky moto" in low or "sky sport motogp" in low:
        add("Sky Sports MotoGP")
    elif "sky sport golf" in low or "sky sports golf" in low:
        add("Sky Sports Golf")
    elif "sky sport tennis" in low:
        add("Sky Sports Tennis")
    elif "syfy" in low:
        add("SYFY")
    elif "tennis channel" in low:
        add("Tennis Channel")
    elif "ufc fight pass" in low:
        add("UFC Fight Pass")
    elif "nba league pass" in low:
        add("NBA League Pass")
    elif "nba espn" in low:
        add("NBA ESPN")
    elif "nbc sports" in low:
        add("NBC Sports")
    elif "sport tv3" in low:
        add("Sport TV3")
    elif "rfef" in low or "federacion" in low:
        add("Primera Federación RFEF")

    if limpio:
        add(limpio)
    add(raw.strip())
    return sugerencias


def opciones_logo_para_canal(raw: str, logo_actual: str) -> list[dict]:
    low = limpiar_texto_canal(raw).lower()
    opciones = []
    if logo_actual:
        opciones.append({"label": "Logo asignado (actual)", "url": logo_actual})
    else:
        opciones.append({"label": "Sin logo", "url": ""})

    clave = None
    if "24 horas" in low or low == "24h":
        clave = "24h"
    elif "a punt" in low:
        clave = "apunt"
    elif "antena 3" in low:
        clave = "antena3"
    elif "axn movies" in low:
        clave = "axn_movies"
    elif "axn" in low:
        clave = "axn"
    elif "calle 13" in low:
        clave = "calle13"
    elif "caza y pesca" in low:
        clave = "caza_pesca"
    elif "cuatro" in low:
        clave = "cuatro"
    elif "telecinco" in low:
        clave = "telecinco"
    elif "la sexta" in low or "lasexta" in low:
        clave = "lasexta"
    elif "la 1" in low:
        clave = "la1"
    elif "la 2" in low:
        clave = "la2"
    elif "dazn" in low and ("f1" in low or "formula" in low):
        clave = "dazn_f1"
    elif "dazn" in low:
        clave = "dazn"
    elif "vamos" in low:
        clave = "movistar_vamos"
    elif "campeones" in low:
        clave = "movistar_champions"
    elif "deportes" in low and ("m+" in low or "movistar" in low or "deportes" in low):
        clave = "movistar_deportes"
    elif ("laliga" in low or "la liga" in low) and ("m+" in low or "movistar" in low or "liga" in low):
        clave = "movistar_laliga"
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
    carpeta = obtener_carpeta_trabajo()
    asegurar_gitignore(carpeta)
    ruta = os.path.join(carpeta, ARCHIVO_CONFIG_GITHUB)
    base = {
        "owner": "barryteve",
        "repo": "1",
        "branch": "main",
        "path": "listas/logos/logos_3000.json",
        "lista_unificada_path": "listas/vigentes/3000_UNIFICADA",
        "workflow_id": "actualizar-3000.yml",
        "changelog_md": "CHANGELOG_3000.md",
        "carpeta_snapshots": "snapshots_3000",
        "token": os.environ.get("GITHUB_TOKEN", ""),
        "commit_message": "Actualizar logos_3000.json desde Dashboard 3000",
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
        except Exception:
            pass
    if os.environ.get("GITHUB_TOKEN"):
        base["token"] = os.environ["GITHUB_TOKEN"]
    if os.environ.get("TELEGRAM_BOT_TOKEN"):
        base["telegram_bot_token"] = os.environ["TELEGRAM_BOT_TOKEN"]
    if os.environ.get("TELEGRAM_CHAT_ID"):
        base["telegram_chat_id"] = os.environ["TELEGRAM_CHAT_ID"]
    return base


def guardar_config_github(cfg: dict) -> None:
    carpeta = obtener_carpeta_trabajo()
    asegurar_gitignore(carpeta)
    ruta = os.path.join(carpeta, ARCHIVO_CONFIG_GITHUB)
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
        "User-Agent": "Dashboard-Logos-Python",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"

    data_bytes = None
    if body_dict is not None:
        headers["Content-Type"] = "application/json; charset=utf-8"
        data_bytes = json.dumps(body_dict, ensure_ascii=False).encode("utf-8")

    req = urllib.request.Request(url, data=data_bytes, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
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


def disparar_workflow_2000(cfg: dict) -> tuple[bool, str]:
    owner = str(cfg.get("owner") or "").strip()
    repo = str(cfg.get("repo") or "").strip()
    branch = str(cfg.get("branch") or "main").strip() or "main"
    token = str(cfg.get("token") or "").strip()
    wf = str(cfg.get("workflow_id") or "actualizar-2000.yml").strip() or "actualizar-2000.yml"

    if not owner or not repo or not token:
        return False, "Faltan Owner, Repo o Token de GitHub."

    url = (
        f"https://api.github.com/repos/{urllib.parse.quote(owner)}/{urllib.parse.quote(repo)}"
        f"/actions/workflows/{urllib.parse.quote(wf)}/dispatches"
    )
    status, payload = github_request("POST", url, token, {"ref": branch})
    if status in (200, 204):
        return True, f"Workflow '{wf}' iniciado en '{owner}/{repo}:{branch}'."
    msg = payload.get("message", "") if isinstance(payload, dict) else str(payload)
    return False, f"Error HTTP {status} al lanzar '{wf}': {msg}"


def obtener_runs_github(cfg: dict, per_page: int = 8) -> tuple[bool, list[dict], str]:
    owner = str(cfg.get("owner") or "").strip()
    repo = str(cfg.get("repo") or "").strip()
    token = str(cfg.get("token") or "").strip()

    if not owner or not repo or not token:
        return False, [], "Faltan Owner, Repo o Token para consultar workflows."

    url = f"https://api.github.com/repos/{urllib.parse.quote(owner)}/{urllib.parse.quote(repo)}/actions/runs?per_page={per_page}"
    status, payload = github_request("GET", url, token)
    if status != 200 or not isinstance(payload, dict):
        msg = payload.get("message", "") if isinstance(payload, dict) else str(payload)
        return False, [], f"Error HTTP {status} consultando runs: {msg}"

    runs = []
    for r in payload.get("workflow_runs", []):
        runs.append({
            "id": r.get("id"),
            "name": r.get("name") or "Workflow",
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


def listar_archivos_directorio_github(carpeta_repo: str, cfg: dict) -> list[str]:
    owner = str(cfg.get("owner") or "").strip()
    repo = str(cfg.get("repo") or "").strip()
    branch = str(cfg.get("branch") or "main").strip() or "main"
    token = str(cfg.get("token") or "").strip()
    limpio = str(carpeta_repo or "").strip().strip("/")
    if not owner or not repo:
        return []
    encoded = "/".join(urllib.parse.quote(seg, safe="") for seg in limpio.split("/")) if limpio else ""
    url = f"https://api.github.com/repos/{urllib.parse.quote(owner)}/{urllib.parse.quote(repo)}/contents/{encoded}?ref={urllib.parse.quote(branch)}"
    status, payload = github_request("GET", url, token)
    if status == 200 and isinstance(payload, list):
        return [str(x.get("path") or "") for x in payload if x.get("type") == "file" and x.get("path")]
    return []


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


def obtener_mapa_acestream_repo(cfg: dict) -> tuple[dict[str, str], dict[str, str], str]:
    candidatos = []
    ruta_cfg = str(cfg.get("lista_unificada_path") or "").strip()
    if ruta_cfg:
        candidatos.append(ruta_cfg)
    for alt in (
        "listas/vigentes/3000_UNIFICADA",
        "3000_UNIFICADA",
        "lista.m3u",
        "2000.m3u",
        "playlist.m3u",
        "canales.m3u",
        "lista_unificada.m3u",
        "lista.json",
        "canales.json",
    ):
        if alt not in candidatos:
            candidatos.append(alt)

    for ruta in candidatos:
        ok, contenido, ruta_real = descargar_texto_desde_github(ruta, cfg)
        if ok and contenido:
            ex, norm = extraer_mapa_acestream_desde_texto(contenido)
            if ex or norm:
                return ex, norm, ruta_real

    carpeta = obtener_carpeta_trabajo()
    for ruta in candidatos:
        locales = [
            os.path.join(carpeta, ruta.replace("/", os.sep)),
            os.path.join(carpeta, "listas", "vigentes", os.path.basename(ruta)),
            os.path.join(carpeta, os.path.basename(ruta)),
        ]
        for local_p in locales:
            if os.path.isfile(local_p):
                try:
                    with open(local_p, "r", encoding="utf-8-sig") as f:
                        ex, norm = extraer_mapa_acestream_desde_texto(f.read())
                    if ex or norm:
                        return ex, norm, f"Local ({local_p})"
                except Exception:
                    pass

    return {}, {}, ""


def resolver_acestream_canal(raw: str, est: str, actual: str, ex: dict[str, str], norm: dict[str, str]) -> str:
    for candidato in (raw, est):
        c_low = str(candidato or "").strip().lower()
        if c_low and c_low in ex:
            return ex[c_low]
        c_norm = clave_normalizada_match(candidato)
        if c_norm and c_norm in norm:
            return norm[c_norm]
    return str(actual or "").strip()


def generar_md_desde_json(datos_json: list | dict, origen: str = "") -> str:
    fecha_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lineas = [
        "# Resumen Markdown de logos_3000.json (canales activos)",
        "",
        f"- **Fecha de generación:** {fecha_str}",
        f"- **Origen:** {origen or 'logos_3000.json'}",
    ]

    if isinstance(datos_json, list):
        activos_lista = [x for x in datos_json if x.get("activo", True) is not False]
        inactivos_lista = [x for x in datos_json if x.get("activo", True) is False]
        total = len(activos_lista)
        sin_asignar = [x for x in activos_lista if str(x.get("group_title") or "").strip().upper() == "SIN ASIGNAR"]
        sin_logo = [x for x in activos_lista if not str(x.get("logo") or "").strip()]
        sin_ace = [x for x in activos_lista if not str(x.get("acestream_id") or "").strip()]
        lineas.extend([
            f"- **Canales activos a publicar:** {total} (inactivos conservados: {len(inactivos_lista)})",
            f"- **SIN ASIGNAR:** {len(sin_asignar)}",
            f"- **Sin logo:** {len(sin_logo)}",
            f"- **Sin AceStream:** {len(sin_ace)}",
            "",
            "## Canales por categoría",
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
    repo_path = str(cfg.get("path") or "listas/logos/logos_3000.json").strip().lstrip("/")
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


def subir_y_ejecutar_workflow_github(contenido_json_str: str, cfg: dict) -> tuple[bool, str]:
    owner = str(cfg.get("owner") or "").strip()
    repo = str(cfg.get("repo") or "").strip()
    branch = str(cfg.get("branch") or "main").strip() or "main"
    repo_path = str(cfg.get("path") or "listas/logos/logos_3000.json").strip().lstrip("/")
    workflow_id = str(cfg.get("workflow_id") or "actualizar-2000.yml").strip()
    token = str(cfg.get("token") or "").strip()
    commit_msg = str(cfg.get("commit_message") or "Actualizar logos_3000.json desde Dashboard").strip()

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

    if not workflow_id:
        return True, f"Subido correctamente a {owner}/{repo}:{branch}/{repo_path} (commit {commit_sha})."

    ok_wf, msg_wf = disparar_workflow_2000(cfg)
    if ok_wf:
        return True, f"Subido a GitHub (commit {commit_sha}) y {msg_wf}"
    return False, f"El archivo se subió (commit {commit_sha}), pero falló al iniciar '{workflow_id}': {msg_wf}"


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


def obtener_estado_unificada_y_origenes(cfg: dict) -> dict:
    carpeta = obtener_carpeta_trabajo()
    archivos_vigentes_gh = listar_archivos_directorio_github("listas/vigentes", cfg)

    def leer_texto_lista(ruta_rel: str) -> str:
        ok, txt, _ = descargar_texto_desde_github(ruta_rel, cfg)
        if ok and txt.strip():
            return txt
        locales = [
            os.path.join(carpeta, ruta_rel.replace("/", os.sep)),
            os.path.join(carpeta, "listas", "vigentes", os.path.basename(ruta_rel)),
            os.path.join(carpeta, os.path.basename(ruta_rel)),
        ]
        for local_p in locales:
            if os.path.isfile(local_p):
                try:
                    with open(local_p, "r", encoding="utf-8-sig") as f:
                        return f.read()
                except Exception:
                    pass
        return ""

    hash_a_listas: dict[str, list[str]] = {}
    nombre_a_listas: dict[str, list[str]] = {}

    for lid, etiqueta in LISTAS_ORIGEN_2000.items():
        candidatos_lid = [f"listas/vigentes/{lid}", lid]
        for ruta_gh in archivos_vigentes_gh:
            nombre_base = os.path.basename(ruta_gh)
            if nombre_base == lid or nombre_base.startswith(f"{lid}_"):
                if ruta_gh not in candidatos_lid:
                    candidatos_lid.insert(0, ruta_gh)

        carpeta_vig = os.path.join(carpeta, "listas", "vigentes")
        if os.path.isdir(carpeta_vig):
            for fname in os.listdir(carpeta_vig):
                if fname == lid or fname.startswith(f"{lid}_"):
                    full_p = os.path.join(carpeta_vig, fname)
                    if os.path.isfile(full_p) and full_p not in candidatos_lid:
                        candidatos_lid.insert(0, full_p)

        txt = ""
        for cand in candidatos_lid:
            if os.path.isabs(cand) and os.path.isfile(cand):
                try:
                    with open(cand, "r", encoding="utf-8-sig") as f:
                        txt = f.read()
                except Exception:
                    txt = ""
            else:
                txt = leer_texto_lista(cand)
            if txt.strip():
                break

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

    ruta_unif = str(cfg.get("lista_unificada_path") or "listas/vigentes/3000_UNIFICADA").strip() or "listas/vigentes/3000_UNIFICADA"
    txt_unif = leer_texto_lista(ruta_unif)
    regs_unif = parsear_m3u_detallado(txt_unif)

    por_exacto: dict[str, dict] = {}
    por_norm: dict[str, dict] = {}
    hash_en_unificada: dict[str, dict] = {}

    for reg in regs_unif:
        h = reg["hash"]
        nom = reg["nombre"]
        listas_orig = list(hash_a_listas.get(h, []))
        if not listas_orig:
            listas_orig = (
                nombre_a_listas.get(nom.lower().strip())
                or nombre_a_listas.get(clave_normalizada_match(nom))
                or []
            )
        info = {
            "en_unificada": True,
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
        "fuente_unificada": ruta_unif if txt_unif else "",
    }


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
        "acestream_id": ace_limpio,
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
                ace_final = info_u["acestream_id"] or ace
                lista_orig = str(entry.get("lista_origen") or "").strip()
                listas_orig = info_u["listas_origen"] or ([lista_orig] if lista_orig else [])
                items.append({
                    "canal_raw": raw,
                    "canal_estandarizado": est,
                    "sugerencias": sugs,
                    "group_title": grp,
                    "logo": logo,
                    "acestream_id": ace_final,
                    "lista_origen": lista_orig or (listas_orig[0] if listas_orig else ""),
                    "en_unificada": info_u["en_unificada"],
                    "listas_origen": listas_orig,
                    "activo": bool(entry.get("activo", True)),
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
            info_u = resolver_info_unificada_canal(raw_s, est_s, ace, estado_unif)
            listas_orig = info_u["listas_origen"]
            items.append({
                "canal_raw": raw_s,
                "canal_estandarizado": est_s,
                "sugerencias": sugs,
                "group_title": grp,
                "logo": logo_s,
                "acestream_id": info_u["acestream_id"] or ace,
                "lista_origen": listas_orig[0] if listas_orig else "",
                "en_unificada": info_u["en_unificada"],
                "listas_origen": listas_orig,
                "opciones_logo": opciones_logo_para_canal(raw_s, logo_s),
            })
    return items, orden_grupos


def cargar_items_iniciales() -> tuple[list[dict], list[str], str]:
    cfg_gh = cargar_config_github()
    ex_ace, norm_ace, fuente_ace = obtener_mapa_acestream_repo(cfg_gh)
    estado_unif = obtener_estado_unificada_y_origenes(cfg_gh)
    fuente_unif = estado_unif.get("fuente_unificada") or fuente_ace
    sufijo_ace = f" + Unificada/Orígenes desde {fuente_unif}" if fuente_unif else " (sin lista unificada detectada)"

    data_gh, origen_gh = cargar_json_desde_github(cfg_gh)
    if data_gh is not None:
        items, orden_grupos = procesar_estructura_json(data_gh, ex_ace, norm_ace, estado_unif)
        if items:
            return items, orden_grupos, origen_gh + sufijo_ace

    carpeta_trabajo = obtener_carpeta_trabajo()
    ruta_cfg = str(cfg_gh.get("path") or "listas/logos/logos_3000.json").strip().lstrip("/")
    candidatos = [
        os.path.join(carpeta_trabajo, ruta_cfg.replace("/", os.sep)),
        os.path.join(carpeta_trabajo, "listas", "logos", "logos_3000.json"),
        os.path.join(carpeta_trabajo, "logos_3000.json"),
        os.path.join(carpeta_trabajo, "logos (1).json"),
        os.path.join(carpeta_trabajo, "LOGOS.json"),
    ]

    for ruta in candidatos:
        if os.path.isfile(ruta):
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
# BOT DE TELEGRAM (SOLO WORKFLOW 2000 + MD + ESTADO)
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
            {"command": "start", "description": "Mostrar teclado de Workflow 3000 y MD"},
            {"command": "run3000", "description": "Ejecutar Workflow 3000 en GitHub"},
            {"command": "estado", "description": "Ver estado de los workflows"},
            {"command": "md", "description": "Descargar archivo .md del repositorio"},
            {"command": "mdjson", "description": "Generar y enviar MD de canales activos"},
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
            [{"text": "▶️ Ejecutar 2000"}, {"text": "📊 Estado workflows"}],
            [{"text": "📄 Descargar MD"}, {"text": "📝 MD del JSON"}],
        ],
        "resize_keyboard": True,
    }


def tg_enviar_mensaje(bot_token: str, chat_id: int | str, texto: str) -> None:
    tg_request(
        bot_token,
        "sendMessage",
        {
            "chat_id": chat_id,
            "text": texto,
            "reply_markup": json.dumps(tg_teclado_principal()),
        },
    )


def tg_enviar_documento(bot_token: str, chat_id: int | str, nombre_archivo: str, contenido_bytes: bytes, caption: str = "") -> None:
    boundary = "----BoundaryTelegramBot123456"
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


def tg_procesar_comando(chat_id: int, texto: str, get_items_fn) -> None:
    cfg = cargar_config_github()
    bot_token = str(cfg.get("telegram_bot_token") or "").strip()
    if not bot_token:
        return

    cmd = texto.strip()
    md_path = str(cfg.get("changelog_md") or "CHANGELOG_3000.md").strip()

    if cmd in ("/start", "/help", "Menu"):
        tg_sincronizar_menu_comandos(bot_token)
        tg_enviar_mensaje(bot_token, chat_id, "Menú actualizado (Workflow 3000, estados y MD). Usa los botones:")
    elif cmd in ("▶️ Ejecutar 3000", "/run3000", "/run"):
        ok, msg = disparar_workflow_2000(cfg)
        tg_enviar_mensaje(bot_token, chat_id, ("✅ " if ok else "❌ ") + msg)
    elif cmd in ("📊 Estado workflows", "/estado"):
        ok, runs, err = obtener_runs_github(cfg, per_page=5)
        if not ok:
            tg_enviar_mensaje(bot_token, chat_id, f"❌ {err}")
        elif not runs:
            tg_enviar_mensaje(bot_token, chat_id, "No hay ejecuciones recientes.")
        else:
            lineas = ["📊 Últimas 5 ejecuciones en GitHub Actions:\n"]
            for r in runs:
                lineas.append(f"• {r['name']}: {r['status']} ({r['conclusion']}) — {r['created_at']}")
            tg_enviar_mensaje(bot_token, chat_id, "\n".join(lineas))
    elif cmd in ("📄 Descargar MD", "/md"):
        ok, contenido, info = descargar_texto_desde_github(md_path, cfg)
        if ok:
            tg_enviar_documento(bot_token, chat_id, os.path.basename(md_path), contenido.encode("utf-8"), caption=f"Archivo {md_path}")
        else:
            tg_enviar_mensaje(bot_token, chat_id, f"ℹ️ {info}")
    elif cmd in ("📝 MD del JSON", "/mdjson"):
        actual_items, _, actual_origen = get_items_fn()
        activos = [x for x in actual_items if x.get("activo", True) is not False]
        md_json = generar_md_desde_json(activos, actual_origen)
        tg_enviar_documento(bot_token, chat_id, "RESUMEN_LOGOS.md", md_json.encode("utf-8"), caption="Resumen MD de canales activos")
    else:
        tg_enviar_mensaje(bot_token, chat_id, "Comando no vigente. Usa /start para ver las opciones activas.")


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


def generar_html(items: list[dict], orden_grupos: list[str], origen: str, cfg_github: dict) -> str:
    datos_js = json.dumps(items, ensure_ascii=False).replace("</", "<\\/")
    orden_grupos_js = json.dumps(orden_grupos, ensure_ascii=False).replace("</", "<\\/")
    origen_js = json.dumps(origen, ensure_ascii=False).replace("</", "<\\/")
    cfg_gh_js = json.dumps(cfg_github, ensure_ascii=False).replace("</", "<\\/")

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<title>Dashboard Workflow 3000 + AceStream + MD + Telegram</title>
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
  .visor-md {{ width: 100%; height: 220px; background: #0b1120; color: #e2e8f0; border: 1px solid #334155; border-radius: 8px; padding: 10px; margin-top: 10px; font-family: monospace; font-size: 12px; box-sizing: border-box; }}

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
</style>
</head>
<body>
  <h2>Dashboard: Canales + AceStream + Workflow 3000 + MD + Telegram</h2>
  <div id="origenBox" class="origen"></div>

  <div class="barra">
    <input id="buscar" type="text" placeholder="Buscar por RAW, estandarizado, AceStream, grupo o URL..." style="min-width:250px;">
    <select id="filtroGrupo" onchange="render()">
      <option value="__ALL__">Todas las categorías</option>
    </select>
    <button onclick="setFiltro('todos')">Todos</button>
    <button class="sec" onclick="setFiltro('sin_asignar')">Sin asignar</button>
    <button class="sec" onclick="setFiltro('activos')">Activos</button>
    <button class="sec" onclick="setFiltro('inactivos')">No activos (no se publican)</button>
    <button class="sec" onclick="setFiltro('sin_ace')">Sin AceStream</button>
    <button class="sec" onclick="setFiltro('en_unificada')">En 3000_UNIFICADA</button>
    <button class="sec" onclick="setFiltro('no_unificada')">No en 3000_UNIFICADA</button>
    <button class="del" onclick="setFiltro('rotas')">Logos rotos</button>
    <button id="btnRecargar" class="sec" onclick="recargarDatos()">Recargar JSON + IDs</button>
    <button id="btnSyncAce" class="teal" onclick="sincronizarIdsLista()">🔄 Sincronizar IDs desde lista</button>
    <button class="sec" onclick="reintentarLogos()">Reintentar logos</button>
    <button class="ok" onclick="guardarEnDisco()">Guardar logos_3000.json (activos)</button>
    <button class="gh" id="btnDeployGh" onclick="guardarSubirYWorkflow()">Guardar + Subir a GitHub + Iniciar Workflow 3000</button>
    <button class="sec" onclick="descargarJson()">Descargar logos_3000.json</button>
  </div>

  <div class="panel-ops">
    <h3>Workflow 3000, Estados, MD del Repo y MD del JSON</h3>
    <div class="barra" style="margin-bottom:8px;">
      <button class="gh" onclick="lanzarWorkflow2000()">▶️ Ejecutar Workflow 3000</button>
      <button class="sec" onclick="consultarEstadosWorkflow()">📊 Estado workflows</button>
      <button class="teal" onclick="cargarMdRepo('default', false)">📄 Ver MD</button>
      <button class="teal" onclick="cargarMdRepo('default', true)">⬇️ Descargar MD</button>
      <button class="ok" onclick="verMdJson(false)">📝 Ver MD del JSON</button>
      <button class="ok" onclick="verMdJson(true)">⬇️ Descargar MD del JSON</button>
    </div>
    <div class="fila" style="max-width:560px;">
      <input id="rutaMdCustom" type="text" placeholder="Otra ruta .md en repo (ej. README.md o CHANGELOG.md)">
      <button class="sec" onclick="cargarMdRepo('custom', false)">Ver MD</button>
      <button class="sec" onclick="cargarMdRepo('custom', true)">Descargar MD</button>
    </div>
    <div id="runsBox" class="runs-box">Pulsa "📊 Estado workflows" para consultar las últimas ejecuciones en GitHub Actions.</div>
    <textarea id="visorMd" class="visor-md" placeholder="Aquí se mostrará el contenido del archivo .md del repositorio o el MD generado desde logos_3000.json..."></textarea>
  </div>

  <div class="panel-gh">
    <h3>Configuración GitHub, Lista Unificada, Workflow 3000, MD y Telegram (github_config.json)</h3>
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
        <input id="ghPath" type="text" placeholder="listas/logos/logos_3000.json">
      </div>
      <div class="campo-gh">
        <label>Lista unificada (para leer IDs AceStream)</label>
        <input id="ghListaPath" type="text" placeholder="listas/vigentes/3000_UNIFICADA">
      </div>
      <div class="campo-gh">
        <label>Workflow 3000 (.yml)</label>
        <input id="ghWorkflow" type="text" placeholder="actualizar-2000.yml">
      </div>
      <div class="campo-gh">
        <label>Archivo .md en repo</label>
        <input id="ghMdPath" type="text" placeholder="CHANGELOG_3000.md">
      </div>
      <div class="campo-gh">
        <label>Carpeta snapshots JSON en repo</label>
        <input id="ghCarpetaSnap" type="text" placeholder="snapshots_3000">
      </div>
      <div class="campo-gh">
        <label>GitHub Token (Contents + Actions)</label>
        <input id="ghToken" type="password" placeholder="ghp_... / github_pat_...">
      </div>
      <div class="campo-gh">
        <label>Mensaje de commit</label>
        <input id="ghCommitMsg" type="text" placeholder="Actualizar logos_3000.json desde Dashboard">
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
          <input id="tgEnabled" type="checkbox" style="width:auto;"> Bot Telegram activo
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
  <textarea id="salidaJson" class="json-box" placeholder="JSON final a publicar (solo canales activos, con su código AceStream o vacío)..."></textarea>

<script>
const INICIAL = {datos_js};
let ORIGEN = {origen_js};
const CFG_GH_INICIAL = {cfg_gh_js};

let ordenCategorias = {orden_grupos_js};

function escaparHtml(str) {{
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}}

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
    lista_origen: item.lista_origen || "",
    opciones_logo: item.opciones_logo || [{{ label: "Sin logo", url: item.logo || "" }}],
    activo: item.activo !== undefined ? Boolean(item.activo) : true,
    rota: false,
    reintento: 0
  }}));
}}

let canales = mapearCanales(INICIAL);

let filtro = "todos";
let dragCatIndex = null;
let dragCanalUid = null;

function cargarCamposGithub() {{
  document.getElementById("ghOwner").value = CFG_GH_INICIAL.owner || "";
  document.getElementById("ghRepo").value = CFG_GH_INICIAL.repo || "";
  document.getElementById("ghBranch").value = CFG_GH_INICIAL.branch || "main";
  document.getElementById("ghPath").value = CFG_GH_INICIAL.path || "listas/logos/logos_3000.json";
  document.getElementById("ghListaPath").value = CFG_GH_INICIAL.lista_unificada_path || "listas/vigentes/3000_UNIFICADA";
  document.getElementById("ghWorkflow").value = CFG_GH_INICIAL.workflow_id || "actualizar-2000.yml";
  document.getElementById("ghMdPath").value = CFG_GH_INICIAL.changelog_md || "CHANGELOG_3000.md";
  document.getElementById("ghCarpetaSnap").value = CFG_GH_INICIAL.carpeta_snapshots || "snapshots_3000";
  document.getElementById("ghToken").value = CFG_GH_INICIAL.token || "";
  document.getElementById("ghCommitMsg").value = CFG_GH_INICIAL.commit_message || "Actualizar logos_3000.json desde Dashboard";
  document.getElementById("tgToken").value = CFG_GH_INICIAL.telegram_bot_token || "";
  document.getElementById("tgChatId").value = CFG_GH_INICIAL.telegram_chat_id || "";
  document.getElementById("tgEnabled").checked = Boolean(CFG_GH_INICIAL.telegram_enabled);
}}

function leerCamposGithub() {{
  return {{
    owner: document.getElementById("ghOwner").value.trim(),
    repo: document.getElementById("ghRepo").value.trim(),
    branch: document.getElementById("ghBranch").value.trim() || "main",
    path: document.getElementById("ghPath").value.trim() || "listas/logos/logos_3000.json",
    lista_unificada_path: document.getElementById("ghListaPath").value.trim() || "listas/vigentes/3000_UNIFICADA",
    workflow_id: document.getElementById("ghWorkflow").value.trim() || "actualizar-2000.yml",
    changelog_md: document.getElementById("ghMdPath").value.trim() || "CHANGELOG_3000.md",
    carpeta_snapshots: document.getElementById("ghCarpetaSnap").value.trim() || "snapshots_3000",
    token: document.getElementById("ghToken").value.trim(),
    commit_message: document.getElementById("ghCommitMsg").value.trim() || "Actualizar logos_3000.json desde Dashboard",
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
      mostrarEstadoGh("ok", "Configuración guardada en github_config.json.");
    }} else {{
      mostrarEstadoGh("err", data.error || "No se pudo guardar la configuración.");
    }}
  }} catch (e) {{
    mostrarEstadoGh("err", "Error de red: " + e.message);
  }}
}}

async function recargarDatos() {{
  const btn = document.getElementById("btnRecargar");
  btn.disabled = true;
  mostrarEstadoGh("info", "Recargando logos_3000.json e IDs de AceStream desde la lista...");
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
        canales: canales.map(c => ({{
          uid: c.uid,
          canal_raw: c.canal_raw,
          canal_estandarizado: c.canal_estandarizado,
          acestream_id: c.acestream_id
        }}))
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
      if (nuevoId) {{
        c.acestream_id = nuevoId;
      }}
      if (det) {{
        c.en_unificada = Boolean(det.en_unificada);
        c.listas_origen = Array.isArray(det.listas_origen) ? det.listas_origen : [];
      }} else {{
        c.en_unificada = Boolean(c.acestream_id);
      }}
      if (c.acestream_id) encontrados++;
    }});
    render();
    mostrarEstadoGh("ok", `IDs sincronizados desde ${{data.fuente}}: ${{encontrados}} con código AceStream.`);
  }} catch (e) {{
    mostrarEstadoGh("err", "Error de red: " + e.message);
  }} finally {{
    btn.disabled = false;
  }}
}}

async function lanzarWorkflow2000() {{
  const cfg = leerCamposGithub();
  mostrarEstadoGh("info", `Lanzando workflow '${{cfg.workflow_id}}'...`);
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
  box.textContent = "Consultando ejecuciones en GitHub Actions...";
  try {{
    const res = await fetch("/estado_workflows", {{
      method: "POST",
      headers: {{ "Content-Type": "application/json" }},
      body: JSON.stringify({{ github: cfg }})
    }});
    const data = await res.json();
    if (!res.ok || !data.ok) {{
      box.textContent = data.mensaje || data.error || "Error consultando workflows.";
      return;
    }}
    const runs = data.runs || [];
    if (!runs.length) {{
      box.textContent = "No hay ejecuciones recientes.";
      return;
    }}
    box.innerHTML = runs.map(r => {{
      const urlSegura = /^https?:\/\//i.test(r.html_url || "") ? escaparHtml(r.html_url) : "";
      const linkHtml = urlSegura ? `<a href="${{urlSegura}}" target="_blank" rel="noopener noreferrer" style="color:#93c5fd;">Ver run</a>` : "";
      return `<div class="run-item"><div><strong>${{escaparHtml(r.name)}}</strong> — ${{escaparHtml(r.status)}} (<em>${{escaparHtml(r.conclusion)}}</em>) · ${{escaparHtml(r.created_at)}}</div><div>${{linkHtml}}</div></div>`;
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
    mostrarEstadoGh("ok", "MD generado a partir de los canales activos a publicar.");
    if (descargar) {{
      dispararDescargaTexto("RESUMEN_LOGOS.md", data.markdown || "");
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
    .map(c => ({{
      canal_raw: c.canal_raw,
      canal_estandarizado: c.canal_estandarizado,
      group_title: c.group_title,
      logo: c.logo,
      acestream_id: (c.acestream_id || "").trim(),
      lista_origen: (c.lista_origen || (c.listas_origen && c.listas_origen[0]) || "").trim(),
      activo: Boolean(c.activo)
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
  a.download = "logos_3000.json";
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

async function guardarSubirYWorkflow() {{
  const btn = document.getElementById("btnDeployGh");
  const payload = construirJsonFinal();
  const github = leerCamposGithub();
  actualizarSalidaJson();

  btn.disabled = true;
  mostrarEstadoGh("info", `Publicando ${{payload.length}} canales activos en GitHub e iniciando Workflow 3000...`);

  try {{
    const res = await fetch("/deploy_github", {{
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
    ordenCategorias.map((g, i) => `<option value="${{escaparHtml(g)}}">${{i + 1}}. ${{escaparHtml(g)}}</option>`).join("");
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
    btnUp.title = "Subir categoría";
    btnUp.disabled = idx === 0;
    btnUp.onclick = () => moverCategoria(idx, -1);

    const btnDown = document.createElement("button");
    btnDown.className = "sec btn-mini";
    btnDown.textContent = "▼";
    btnDown.title = "Bajar categoría";
    btnDown.disabled = idx === ordenCategorias.length - 1;
    btnDown.onclick = () => moverCategoria(idx, 1);

    chip.append(spanNum, spanNom, spanCnt, btnUp, btnDown);
    cont.appendChild(chip);
  }});
}}

function crearTarjetaCanal(c, posEnGrupo, totalEnGrupo) {{
  const div = document.createElement("div");
  div.className = "tarjeta " + (c.activo ? "" : "inactivo ") + (c.rota ? "rota" : "");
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
  btnIzq.title = "Mover canal antes";
  btnIzq.disabled = posEnGrupo === 0;
  btnIzq.onclick = () => moverCanalEnGrupo(c.uid, -1);

  const btnDer = document.createElement("button");
  btnDer.className = "sec btn-mini";
  btnDer.textContent = "►";
  btnDer.title = "Mover canal después";
  btnDer.disabled = posEnGrupo === totalEnGrupo - 1;
  btnDer.onclick = () => moverCanalEnGrupo(c.uid, 1);

  controlesOrden.append(spanPos, btnIzq, btnDer);
  filaSup.append(lbl, controlesOrden);

  const rawWrap = document.createElement("div");
  rawWrap.innerHTML = `<span class="etiqueta-campo">Canal RAW</span><div class="raw-box">${{escaparHtml(c.canal_raw)}}</div>`;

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

  const aceWrap = document.createElement("div");
  const estadoUnifTexto = c.en_unificada ? "✅ En 3000_UNIFICADA" : "❌ No está en 3000_UNIFICADA";
  const estadoUnifColor = c.en_unificada ? "#4ade80" : "#f87171";
  const origenTexto = (c.listas_origen && c.listas_origen.length) ? c.listas_origen.join(", ") : "Origen no detectado";
  const acePublicadoTexto = (c.acestream_id || "").trim() || "Sin código publicado";
  aceWrap.innerHTML = `
    <span class="etiqueta-campo">Estado en 3000_UNIFICADA y código publicado</span>
    <div style="font-size:12px; margin-bottom:4px; color:${{estadoUnifColor}}; font-weight:bold;">${{escaparHtml(estadoUnifTexto)}}</div>
    <div style="font-size:11px; margin-bottom:4px; color:#cbd5e1; word-break:break-all;">Código AceStream: <code>${{escaparHtml(acePublicadoTexto)}}</code></div>
    <div style="font-size:11px; margin-bottom:6px; color:#93c5fd;">Lista de origen (2001–2012): <b>${{escaparHtml(origenTexto)}}</b></div>
  `;
  const aceInp = document.createElement("input");
  aceInp.type = "text";
  aceInp.value = c.acestream_id || "";
  aceInp.placeholder = "Código AceStream publicado...";
  aceInp.onchange = () => {{
    c.acestream_id = aceInp.value.trim();
    actualizarSalidaJson();
  }};
  aceWrap.appendChild(aceInp);

  const grpWrap = document.createElement("div");
  grpWrap.innerHTML = `<span class="etiqueta-campo">group_title</span>`;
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

  const imgWrap = document.createElement("div");
  const sinLogo = !c.logo || !c.logo.trim();
  imgWrap.className = "img-wrap " + ((c.rota || sinLogo) ? "rota" : "");
  const img = document.createElement("img");
  if (!sinLogo) {{
    img.src = construirSrc(c.logo, c.reintento);
    img.onload = () => {{
      c.rota = false;
      imgWrap.classList.remove("rota");
      div.classList.remove("rota");
    }};
    img.onerror = () => {{
      c.rota = true;
      imgWrap.classList.add("rota");
      div.classList.add("rota");
    }};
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

  div.append(filaSup, rawWrap, estWrap, aceWrap, grpWrap, imgWrap, filaOpcLogo, filaUrl);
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
    "Origen: " + ORIGEN + " | Categorías: " + ordenCategorias.length + " | Canales: " + canales.length +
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
    `Mostrando ${{visiblesTotales}} de ${{canales.length}} canales (los marcados como "No activo" no se incluyen en el JSON ni se suben a la lista unificada)`;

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
    izq.innerHTML = `<span class="titulo-grupo">${{idxCat + 1}}. ${{escaparHtml(cat)}}</span><span class="badge-grupo">${{canalesDelGrupo.length}} canales</span>`;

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
    carpeta_base = obtener_carpeta_trabajo()
    asegurar_gitignore(carpeta_base)
    cfg_ini = cargar_config_github()
    ruta_cfg_rel = str(cfg_ini.get("path") or "listas/logos/logos_3000.json").strip().lstrip("/")
    ruta_guardar = os.path.join(carpeta_base, ruta_cfg_rel.replace("/", os.sep))

    items, orden_grupos, origen = cargar_items_iniciales()

    def obtener_estado_memoria():
        with BLOQUEO_ESTADO:
            return list(items), list(orden_grupos), origen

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
            nonlocal items, orden_grupos, origen, ruta_guardar
            ruta_limpia = urllib.parse.urlparse(self.path).path

            if ruta_limpia == "/recargar":
                try:
                    nuevos_items, nuevos_grupos, nuevo_origen = cargar_items_iniciales()
                    with BLOQUEO_ESTADO:
                        items = nuevos_items
                        orden_grupos = nuevos_grupos
                        origen = nuevo_origen
                    responder_json(self, 200, {
                        "ok": True,
                        "items": nuevos_items,
                        "orden_grupos": nuevos_grupos,
                        "origen": nuevo_origen,
                    })
                except Exception as e:
                    responder_json(self, 500, {"ok": False, "error": str(e)})
                return

            with BLOQUEO_ESTADO:
                snap_items = list(items)
                snap_grupos = list(orden_grupos)
                snap_origen = origen
            html_bytes = generar_html(snap_items, snap_grupos, snap_origen, cargar_config_github()).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html_bytes)))
            self.end_headers()
            self.wfile.write(html_bytes)

        def do_POST(self):
            nonlocal ruta_guardar
            longitud = int(self.headers.get("Content-Length", "0"))
            cuerpo = self.rfile.read(longitud).decode("utf-8")
            ruta_limpia = urllib.parse.urlparse(self.path).path

            if ruta_limpia == "/guardar":
                try:
                    datos = json.loads(cuerpo)
                    os.makedirs(os.path.dirname(ruta_guardar), exist_ok=True)
                    with open(ruta_guardar, "w", encoding="utf-8") as f:
                        json.dump(datos, f, ensure_ascii=False, indent=2)
                        f.write("\n")
                    responder_json(self, 200, {"ok": True, "ruta": ruta_guardar})
                except Exception as e:
                    responder_json(self, 500, {"ok": False, "error": str(e)})

            elif ruta_limpia == "/guardar_config":
                try:
                    cfg_req = json.loads(cuerpo)
                    guardar_config_github(cfg_req)
                    cfg_act = cargar_config_github()
                    r_rel = str(cfg_act.get("path") or "listas/logos/logos_3000.json").strip().lstrip("/")
                    ruta_guardar = os.path.join(carpeta_base, r_rel.replace("/", os.sep))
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
                        responder_json(self, 404, {"ok": False, "mensaje": "No se encontró archivo de lista unificada en GitHub ni en local."})
                        return
                    estado_unif = obtener_estado_unificada_y_origenes(cfg_actual)
                    ids_res = {}
                    detalles_res = {}
                    for ch in req_obj.get("canales", []):
                        uid = str(ch.get("uid") or "")
                        raw = str(ch.get("canal_raw") or "")
                        est = str(ch.get("canal_estandarizado") or "")
                        actual = str(ch.get("acestream_id") or "")
                        info_u = resolver_info_unificada_canal(raw, est, actual, estado_unif)
                        ace_val = info_u["acestream_id"] or resolver_acestream_canal(raw, est, actual, ex_ace, norm_ace)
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
                    guardar_config_github(gh_cfg)
                    ok, msg = disparar_workflow_2000(cargar_config_github())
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
                    with BLOQUEO_ESTADO:
                        orig_actual = origen
                    orig = req_obj.get("origen", orig_actual)
                    md_txt = generar_md_desde_json(datos, orig)
                    responder_json(self, 200, {"ok": True, "markdown": md_txt})
                except Exception as e:
                    responder_json(self, 500, {"ok": False, "error": str(e)})

            elif ruta_limpia == "/deploy_github":
                try:
                    req_obj = json.loads(cuerpo)
                    datos = req_obj.get("datos", [])
                    gh_cfg = req_obj.get("github", {})

                    contenido_str = json.dumps(datos, ensure_ascii=False, indent=2) + "\n"
                    os.makedirs(os.path.dirname(ruta_guardar), exist_ok=True)
                    with open(ruta_guardar, "w", encoding="utf-8") as f:
                        f.write(contenido_str)

                    guardar_config_github(gh_cfg)
                    cfg_act = cargar_config_github()
                    r_rel = str(cfg_act.get("path") or "listas/logos/logos_3000.json").strip().lstrip("/")
                    ruta_guardar = os.path.join(carpeta_base, r_rel.replace("/", os.sep))
                    ok, msg = subir_y_ejecutar_workflow_github(contenido_str, cfg_act)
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
        print("DASHBOARD WORKFLOW 3000 LISTO EN:", url)
        print("Carpeta local:", carpeta_base)
        print("Origen:", origen, "| Canales:", len(items))
        print("==========================================")
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nCerrado.")


if __name__ == "__main__":
    main()
