import json
import os
import re
import socketserver
import threading
import unicodedata
import urllib.parse
import webbrowser
from http.server import SimpleHTTPRequestHandler


GRUPOS_PREDEFINIDOS = [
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


def cargar_items_iniciales() -> tuple[list[dict], list[str], str]:
    script_dir = os.path.dirname(os.path.abspath(__file__))
    cwd_dir = os.getcwd()

    candidatos = []
    for base in (cwd_dir, script_dir):
        for nombre_archivo in ("logos.json", "logos (1).json", "LOGOS.json"):
            ruta = os.path.join(base, nombre_archivo)
            if os.path.isfile(ruta) and ruta not in candidatos:
                candidatos.append(ruta)

    for ruta in candidatos:
        try:
            with open(ruta, "r", encoding="utf-8-sig") as f:
                data = json.load(f)
            items = []
            orden_grupos = []
            if isinstance(data, list):
                for idx, entry in enumerate(data):
                    if isinstance(entry, dict):
                        raw = str(entry.get("canal_raw") or entry.get("raw") or entry.get("name") or f"Canal {idx+1}")
                        est = str(entry.get("canal_estandarizado") or entry.get("estandarizado") or sugerir_nombres_estandar(raw)[0])
                        logo = str(entry.get("logo") or entry.get("url") or "")
                        grp = str(entry.get("group_title") or sugerir_group_title(raw, est)).strip() or "OTROS"
                        if grp not in orden_grupos:
                            orden_grupos.append(grp)
                        sugs = sugerir_nombres_estandar(raw)
                        if est not in sugs:
                            sugs.insert(0, est)
                        items.append({
                            "canal_raw": raw,
                            "canal_estandarizado": est,
                            "sugerencias": sugs,
                            "group_title": grp,
                            "logo": logo,
                            "opciones_logo": opciones_logo_para_canal(raw, logo),
                        })
                for g in GRUPOS_PREDEFINIDOS:
                    if g not in orden_grupos:
                        orden_grupos.append(g)
                if items:
                    return items, orden_grupos, ruta
            elif isinstance(data, dict) and data:
                orden_grupos = list(GRUPOS_PREDEFINIDOS)
                for raw, logo in data.items():
                    raw_s = str(raw)
                    logo_s = str(logo or "")
                    sugs = sugerir_nombres_estandar(raw_s)
                    est_s = sugs[0]
                    grp = sugerir_group_title(raw_s, est_s)
                    if grp not in orden_grupos:
                        orden_grupos.append(grp)
                    items.append({
                        "canal_raw": raw_s,
                        "canal_estandarizado": est_s,
                        "sugerencias": sugs,
                        "group_title": grp,
                        "logo": logo_s,
                        "opciones_logo": opciones_logo_para_canal(raw_s, logo_s),
                    })
                return items, orden_grupos, ruta
        except Exception as e:
            print(f"[AVISO] No se pudo leer {ruta}: {e}")

    return [], list(GRUPOS_PREDEFINIDOS), "(sin archivo)"


def generar_html(items: list[dict], orden_grupos: list[str], origen: str) -> str:
    datos_js = json.dumps(items, ensure_ascii=False)
    orden_grupos_js = json.dumps(orden_grupos, ensure_ascii=False)
    origen_js = json.dumps(origen, ensure_ascii=False)

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<title>Dashboard Ordenable: Categorías y Canales</title>
<style>
  body {{ font-family: Arial, sans-serif; background: #111827; color: #f9fafb; margin: 0; padding: 20px; }}
  .barra {{ display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 14px; align-items: center; }}
  .origen {{ font-size: 13px; color: #93c5fd; background: #1e293b; padding: 8px 12px; border-radius: 6px; margin-bottom: 14px; word-break: break-all; }}
  input, select, button {{ padding: 8px 11px; border-radius: 6px; border: 1px solid #374151; font-size: 13px; }}
  input, select {{ background: #1f2937; color: #fff; }}
  button {{ background: #2563eb; color: #fff; cursor: pointer; font-weight: bold; }}
  button:hover {{ filter: brightness(1.08); }}
  button.sec {{ background: #374151; }}
  button.ok {{ background: #15803d; }}
  button.del {{ background: #991b1b; }}
  .btn-mini {{ padding: 4px 8px; font-size: 12px; border-radius: 5px; }}

  /* Panel de orden de categorías */
  .panel-categorias {{ background: #1e293b; border: 1px solid #334155; border-radius: 10px; padding: 12px; margin-bottom: 16px; }}
  .panel-categorias h3 {{ margin: 0 0 8px 0; font-size: 14px; color: #93c5fd; }}
  .lista-categorias {{ display: flex; flex-wrap: wrap; gap: 8px; }}
  .chip-cat {{
    background: #0f172a; border: 1px solid #334155; border-radius: 8px; padding: 6px 8px;
    display: flex; align-items: center; gap: 6px; cursor: grab; user-select: none; font-size: 12px;
  }}
  .chip-cat.drag-over {{ border-color: #38bdf8; background: #1e3a8a; }}
  .chip-cat .num {{ color: #93c5fd; font-weight: bold; }}
  .chip-cat .cnt {{ color: #9ca3af; font-size: 11px; }}

  /* Sección por categoría */
  .seccion-grupo {{ background: #161f30; border: 1px solid #2d3a4f; border-radius: 12px; padding: 14px; margin-bottom: 18px; }}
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
  textarea {{ width: 100%; height: 240px; background: #0f172a; color: #e5e7eb; border: 1px solid #374151; border-radius: 8px; padding: 10px; margin-top: 14px; font-family: monospace; font-size: 12px; }}
</style>
</head>
<body>
  <h2>Dashboard: Ordenar Categorías (group_title) y Canales</h2>
  <div id="origenBox" class="origen"></div>

  <div class="barra">
    <input id="buscar" type="text" placeholder="Buscar por RAW, estandarizado, grupo o URL..." style="min-width:250px;">
    <select id="filtroGrupo" onchange="render()">
      <option value="__ALL__">Todas las categorías</option>
    </select>
    <button onclick="setFiltro('todos')">Todos</button>
    <button class="sec" onclick="setFiltro('activos')">Activos</button>
    <button class="sec" onclick="setFiltro('inactivos')">Inactivos</button>
    <button class="del" onclick="setFiltro('rotas')">Logos rotos</button>
    <button class="sec" onclick="reintentarLogos()">Reintentar logos</button>
    <button class="ok" onclick="guardarEnDisco()">Guardar logos.json</button>
    <button class="ok" onclick="descargarJson()">Descargar logos.json</button>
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
  <textarea id="salidaJson" placeholder="JSON final ordenado por categoría y canal..."></textarea>

<script>
const INICIAL = {datos_js};
const ORIGEN = {origen_js};

let ordenCategorias = {orden_grupos_js};

let canales = INICIAL.map((item, idx) => ({{
  uid: "ch_" + (idx + 1) + "_" + Math.random().toString(36).slice(2, 7),
  canal_raw: item.canal_raw,
  canal_estandarizado: item.canal_estandarizado,
  sugerencias: item.sugerencias || [item.canal_estandarizado],
  group_title: item.group_title || "OTROS",
  logo: item.logo,
  opciones_logo: item.opciones_logo || [{{ label: "Logo actual", url: item.logo }}],
  activo: true,
  rota: false,
  reintento: 0
}}));

let filtro = "todos";
let dragCatIndex = null;
let dragCanalUid = null;

function sincronizarCategorias() {{
  canales.forEach(c => {{
    const g = (c.group_title || "OTROS").trim() || "OTROS";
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
    .filter(c => c.activo)
    .map(c => ({{
      canal_raw: c.canal_raw,
      canal_estandarizado: c.canal_estandarizado,
      group_title: c.group_title,
      logo: c.logo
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
      alert("Guardado en: " + data.ruta);
    }} else {{
      alert("Error al guardar: " + (data.error || ""));
    }}
  }} catch (e) {{
    alert("Error de red: " + e.message);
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
    chip.className = "chip-cat";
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
  lbl.append(chk, document.createTextNode(c.activo ? " Activo" : " Inactivo"));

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

  // 1. Canal RAW
  const rawWrap = document.createElement("div");
  rawWrap.innerHTML = `<span class="etiqueta-campo">Canal RAW</span><div class="raw-box">${{c.canal_raw}}</div>`;

  // 2. Canal Estandarizado / Sugerido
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

  // 3. group_title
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

  // 4. Logo
  const imgWrap = document.createElement("div");
  imgWrap.className = "img-wrap " + (c.rota ? "rota" : "");
  const img = document.createElement("img");
  img.src = construirSrc(c.logo, c.reintento);
  img.onload = () => {{ if (c.rota) {{ c.rota = false; render(); }} }};
  img.onerror = () => {{ if (!c.rota) {{ c.rota = true; render(); }} }};
  const msgRota = document.createElement("div");
  msgRota.className = "img-rota-msg";
  msgRota.textContent = "Logo no disponible — selecciona otra opción";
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
  const btnOk = document.createElement("button");
  btnOk.textContent = "OK";
  btnOk.onclick = () => {{
    c.logo = urlInp.value.trim();
    c.rota = false;
    c.reintento++;
    render();
  }};
  filaUrl.append(urlInp, btnOk);

  div.append(filaSup, rawWrap, estWrap, grpWrap, imgWrap, filaOpcLogo, filaUrl);
  return div;
}}

function render() {{
  sincronizarCategorias();
  poblarFiltroGrupos();
  renderPanelCategorias();
  actualizarSalidaJson();

  const rotas = canales.filter(c => c.rota).length;
  const activos = canales.filter(c => c.activo).length;
  document.getElementById("origenBox").textContent =
    "Origen: " + ORIGEN + " | Categorías: " + ordenCategorias.length + " | Canales: " + canales.length + " (Activos: " + activos + " | Logos rotos: " + rotas + ")";

  const q = document.getElementById("buscar").value.toLowerCase().trim();
  const grupoSel = document.getElementById("filtroGrupo").value;

  const cumpleFiltro = (c) => {{
    if (filtro === "activos" && !c.activo) return false;
    if (filtro === "inactivos" && c.activo) return false;
    if (filtro === "rotas" && !c.rota) return false;
    if (grupoSel !== "__ALL__" && c.group_title !== grupoSel) return false;
    if (!q) return true;
    return (
      c.canal_raw.toLowerCase().includes(q) ||
      c.canal_estandarizado.toLowerCase().includes(q) ||
      c.group_title.toLowerCase().includes(q) ||
      c.logo.toLowerCase().includes(q)
    );
  }};

  const visiblesTotales = canales.filter(cumpleFiltro).length;
  document.getElementById("contador").textContent =
    `Mostrando ${{visiblesTotales}} de ${{canales.length}} canales (arrastra las tarjetas o usa ◄ / ► para ordenar dentro de cada categoría)`;

  const contenedor = document.getElementById("contenedorGrupos");
  contenedor.innerHTML = "";

  ordenCategorias.forEach((cat, idxCat) => {{
    if (grupoSel !== "__ALL__" && cat !== grupoSel) return;

    const canalesDelGrupo = canales.filter(c => c.group_title === cat);
    const visiblesGrupo = canalesDelGrupo.filter(cumpleFiltro);
    if (visiblesGrupo.length === 0 && (q || filtro !== "todos")) return;

    const sec = document.createElement("div");
    sec.className = "seccion-grupo";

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
render();
</script>
</body>
</html>"""


def main():
    items, orden_grupos, origen = cargar_items_iniciales()
    ruta_guardar = os.path.join(os.getcwd(), "logos.json")

    class Manejador(SimpleHTTPRequestHandler):
        def do_GET(self):
            html_bytes = generar_html(items, orden_grupos, origen).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html_bytes)))
            self.end_headers()
            self.wfile.write(html_bytes)

        def do_POST(self):
            if self.path == "/guardar":
                try:
                    longitud = int(self.headers.get("Content-Length", "0"))
                    datos = json.loads(self.rfile.read(longitud).decode("utf-8"))
                    with open(ruta_guardar, "w", encoding="utf-8") as f:
                        json.dump(datos, f, ensure_ascii=False, indent=2)
                        f.write("\n")
                    resp = json.dumps({"ok": True, "ruta": ruta_guardar}, ensure_ascii=False).encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json; charset=utf-8")
                    self.send_header("Content-Length", str(len(resp)))
                    self.end_headers()
                    self.wfile.write(resp)
                except Exception as e:
                    resp = json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False).encode("utf-8")
                    self.send_response(500)
                    self.send_header("Content-Type", "application/json; charset=utf-8")
                    self.send_header("Content-Length", str(len(resp)))
                    self.end_headers()
                    self.wfile.write(resp)
            else:
                self.send_response(404)
                self.end_headers()

        def log_message(self, format, *args):
            pass

    with socketserver.TCPServer(("127.0.0.1", 0), Manejador) as httpd:
        url = f"http://127.0.0.1:{httpd.server_address[1]}"
        print("==========================================")
        print("DASHBOARD LISTO EN:", url)
        print("Origen:", origen, "| Canales:", len(items))
        print("==========================================")
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nCerrado.")


if __name__ == "__main__":
    main()
