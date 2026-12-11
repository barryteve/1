from pathlib import Path
from datetime import datetime
import urllib.request
import urllib.parse
import http.cookiejar
import ssl
import json
import re
from html.parser import HTMLParser

ORIGENES = [
    [
        "https://ipfs.bytokyo.dpdns.org/k51qzi5uqu5dh5qej4b9wlcr5i6vhc7rcfkekhrxqek5c9lk6gdaiik820fecs/",
        "https://ipfs.bytokyo.dpdns.org/k51qzi5uqu5dh5qej4b9wlcr5i6vhc7rcfkekhrxqek5c9lk6gdaiik820fecs/hashes.json",
    ],
    [
        "https://ipfs2.bytokyo.dpdns.org/k51qzi5uqu5di462t7j4vu4akwfhvtjhy88qbupktvoacqfqe9uforjvhyi4wr/",
        "https://ipfs2.bytokyo.dpdns.org/k51qzi5uqu5di462t7j4vu4akwfhvtjhy88qbupktvoacqfqe9uforjvhyi4wr/hashes.json",
    ],
    [
        "https://ipfs2.elcano-ipfs.workers.dev/k51qzi5uqu5dh5qej4b9wlcr5i6vhc7rcfkekhrxqek5c9lk6gdaiik820fecs/",
        "https://ipfs2.elcano-ipfs.workers.dev/k51qzi5uqu5dh5qej4b9wlcr5i6vhc7rcfkekhrxqek5c9lk6gdaiik820fecs/hashes.json",
    ],
]

CLAVE_BANNER = "Acepto y entiendo los términos."
BASE_DIR = Path(__file__).resolve().parent
CARPETA_ANTIGUAS = BASE_DIR / "antiguas"
CHANGELOG_FILE = BASE_DIR / "CHANGELOG_113_115.md"
ARCHIVO_000 = BASE_DIR / "000"
INICIO_NUMERO = 113
GRUPO_POR_DEFECTO = "LA_LIGA"

MAPA_ACTIVAS_000 = {
    "AUTOMATICO 01": ("112", "https://raw.githubusercontent.com/barryteve/1/main/112"),
    "AUTOMATICO 02": ("113", "https://raw.githubusercontent.com/barryteve/1/main/113"),
    "AUTOMATICO 03": ("114", "https://raw.githubusercontent.com/barryteve/1/main/114"),
    "AUTOMATICO 04": ("115", "https://raw.githubusercontent.com/barryteve/1/main/115"),
}

MAPA_ANTIGUAS_000 = {
    "Antiguas 01": "112",
    "Antiguas 02": "113",
    "Antiguas 03": "114",
    "Antiguas 04": "115",
}

ETIQUETA_NUMERO_000 = {
    "112": "01",
    "113": "02",
    "114": "03",
    "115": "04",
}

IMAGEN_ANTIGUA = "https://www.softzone.es/app/uploads-softzone.es/2020/07/ace-stream.jpg"
RAW_BASE_ANTIGUAS = "https://raw.githubusercontent.com/barryteve/1/main/antiguas"

CABECERAS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml,application/json,*/*",
    "Accept-Language": "es-ES,es;q=0.9,en;q=0.8",
}

PAISES_EUROPA = {
    "AL", "AD", "AT", "BE", "BA", "BG", "HR", "CY", "CZ", "DK", "EE", "FI",
    "FR", "DE", "GR", "HU", "IS", "IE", "IT", "XK", "LV", "LI", "LT", "LU",
    "MT", "MD", "MC", "ME", "NL", "MK", "NO", "PL", "PT", "RO", "SM", "RS",
    "SK", "SI", "SE", "CH", "UA", "GB", "UK", "VA",
}


def prioridad_canal(item: dict) -> tuple[int, str]:
    titulo = str(item.get("title") or item.get("name") or "").strip()
    grupo = str(item.get("group") or item.get("group-title") or item.get("group_title") or "").strip()
    texto_busqueda = f"{titulo} {grupo}".upper()

    codigos = re.findall(r"\[([A-Z]{2,3})\]", texto_busqueda)
    if "ES" in codigos or "ESP" in codigos or any(
        k in texto_busqueda for k in ("ESPAÑA", "SPAIN", "MOVISTAR", "DAZN LALIGA", "LALIGA TV", "M+ ")
    ):
        return (0, titulo.lower())
    if any(c in PAISES_EUROPA for c in codigos):
        return (1, titulo.lower())
    if "RU" in codigos or "RUS" in codigos or re.search(r"[\u0400-\u04FF]", titulo):
        return (3, titulo.lower())
    return (2, titulo.lower())


class _FormParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.forms: list[dict] = []
        self._actual: dict | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        d = {k.lower(): (v or "") for k, v in attrs}
        if tag.lower() == "form":
            self._actual = {
                "action": d.get("action", ""),
                "method": (d.get("method") or "POST").upper(),
                "inputs": {},
            }
        elif self._actual is not None and tag.lower() in ("input", "textarea", "select"):
            nombre = d.get("name") or d.get("id")
            if nombre:
                self._actual["inputs"][nombre] = d.get("value", "")

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "form" and self._actual is not None:
            self.forms.append(self._actual)
            self._actual = None


def crear_opener() -> urllib.request.OpenerDirector:
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    cj = http.cookiejar.CookieJar()
    return urllib.request.build_opener(
        urllib.request.HTTPSHandler(context=ctx),
        urllib.request.HTTPCookieProcessor(cj),
    )


def extraer_desde_html(html: str) -> list[dict]:
    match = re.search(r"const\s+links\s*=\s*(\[\s*\{.*?\}\s*\])\s*;", html, re.DOTALL)
    if not match:
        return []
    raw_lista = json.loads(match.group(1))
    canales: list[dict] = []
    for item in raw_lista:
        if isinstance(item, dict):
            canales.append({
                "title": item.get("name") or item.get("title") or "",
                "hash": item.get("url") or item.get("hash") or "",
                "group": item.get("group") or "",
                "logo": item.get("logo") or "",
                "tvg_id": item.get("tvg_id") or "",
            })
    return canales


def intentar_saltar_banner(opener: urllib.request.OpenerDirector, url_base: str, html: str) -> str:
    if "const links" in html:
        return html

    parser = _FormParser()
    parser.feed(html)

    for form in parser.forms:
        action = urllib.parse.urljoin(url_base, form["action"] or url_base)
        payload: dict[str, str] = dict(form["inputs"])
        if payload:
            for clave in list(payload.keys()):
                payload[clave] = CLAVE_BANNER
        else:
            payload = {
                "pass": CLAVE_BANNER,
                "password": CLAVE_BANNER,
                "clave": CLAVE_BANNER,
                "codigo": CLAVE_BANNER,
                "answer": CLAVE_BANNER,
                "banner": CLAVE_BANNER,
                "text": CLAVE_BANNER,
                "input": CLAVE_BANNER,
            }

        datos = urllib.parse.urlencode(payload).encode("utf-8")
        headers = dict(CABECERAS, Referer=url_base, Origin=url_base)
        try:
            if form["method"] == "GET":
                sep = "&" if "?" in action else "?"
                req = urllib.request.Request(f"{action}{sep}{urllib.parse.urlencode(payload)}", headers=headers)
            else:
                req = urllib.request.Request(action, data=datos, headers=headers)
            with opener.open(req, timeout=30) as resp:
                respuesta = resp.read().decode("utf-8", errors="replace")
                if "const links" in respuesta:
                    return respuesta
        except Exception:
            continue

    for campo in ("pass", "password", "clave", "codigo", "answer", "text", "frase", "banner"):
        for metodo in ("POST", "GET"):
            try:
                headers = dict(CABECERAS, Referer=url_base)
                if metodo == "GET":
                    sep = "&" if "?" in url_base else "?"
                    q = urllib.parse.urlencode({campo: CLAVE_BANNER})
                    req = urllib.request.Request(f"{url_base}{sep}{q}", headers=headers)
                else:
                    datos = urllib.parse.urlencode({campo: CLAVE_BANNER}).encode("utf-8")
                    req = urllib.request.Request(url_base, data=datos, headers=headers)
                with opener.open(req, timeout=30) as resp:
                    respuesta = resp.read().decode("utf-8", errors="replace")
                    if "const links" in respuesta:
                        return respuesta
            except Exception:
                continue

    return html


def extraer_canales(opener: urllib.request.OpenerDirector, url: str, contenido: str) -> list[dict]:
    if "<html" in contenido.lower() or "const links" in contenido or "vacaciones" in contenido.lower():
        html_final = intentar_saltar_banner(opener, url, contenido)
        canales_html = extraer_desde_html(html_final)
        if canales_html:
            return canales_html

    limpio = contenido.lstrip()
    if limpio.startswith("{") or limpio.startswith("["):
        data = json.loads(limpio)
        if isinstance(data, list):
            return [x for x in data if isinstance(x, dict)]
        if isinstance(data, dict):
            for val in data.values():
                if isinstance(val, list):
                    return [x for x in val if isinstance(x, dict)]
            salida = []
            for k, v in data.items():
                if isinstance(v, dict):
                    v.setdefault("hash", k)
                    salida.append(v)
            if salida:
                return salida

    raise ValueError("No se encontraron canales ni se pudo superar el aviso.")


def obtener_canales_de_origen(opener: urllib.request.OpenerDirector, urls: list[str]) -> list[dict] | None:
    for url in urls:
        try:
            req = urllib.request.Request(url, headers=CABECERAS)
            with opener.open(req, timeout=30) as resp:
                texto = resp.read().decode("utf-8", errors
