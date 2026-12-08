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
INICIO_NUMERO = 113
GRUPO_POR_DEFECTO = "LA_LIGA"

CABECERAS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml,application/json,*/*",
    "Accept-Language": "es-ES,es;q=0.9,en;q=0.8",
}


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

    # Intento directo por POST/GET con la clave en campos habituales si no había <form> estándar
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
                texto = resp.read().decode("utf-8", errors="replace")
            canales = extraer_canales(opener, url, texto)
            if canales:
                print(f"OK ({len(canales)} canales) desde: {url}")
                return canales
        except Exception as exc:
            print(f"No disponible en {url}: {exc}")
    return None


def construir_m3u(canales: list[dict]) -> list[str]:
    lineas: list[str] = ["#EXTM3U"]
    for item in canales:
        titulo = str(item.get("title") or item.get("name") or "").strip()
        tvg_id = str(item.get("tvg_id") or "").strip()
        logo = str(item.get("logo") or "").strip()
        grupo = str(
            item.get("group") or item.get("group-title") or item.get("group_title") or ""
        ).strip() or GRUPO_POR_DEFECTO

        raw_hash = str(item.get("hash") or item.get("url") or "").strip()
        hash_limpio = raw_hash.replace("acestream://", "").strip()
        if not hash_limpio:
            continue

        lineas.append(
            f'#EXTINF:-1 tvg-id="{tvg_id}" '
            f'tvg-name="{titulo}" '
            f'tvg-logo="{logo}" '
            f'group-title="{grupo}",{titulo}'
        )
        lineas.append(f"acestream://{hash_limpio}")
    return lineas


def archivar_lista_anterior(archivo_salida: Path, marca_tiempo: str) -> None:
    if not archivo_salida.exists():
        return

    CARPETA_ANTIGUAS.mkdir(parents=True, exist_ok=True)
    nombre_base = archivo_salida.name
    destino_backup = CARPETA_ANTIGUAS / f"{nombre_base}_{marca_tiempo}"

    contador = 1
    while destino_backup.exists():
        destino_backup = CARPETA_ANTIGUAS / f"{nombre_base}_{marca_tiempo}_{contador}"
        contador += 1

    archivo_salida.rename(destino_backup)
    print(f"Lista anterior movida a '{destino_backup.relative_to(BASE_DIR)}'.")


def main() -> None:
    opener = crear_opener()
    numero_actual = INICIO_NUMERO
    archivos_creados = 0
    marca_tiempo = datetime.now().strftime("%Y%m%d_%H%M%S")

    for urls_origen in ORIGENES:
        canales = obtener_canales_de_origen(opener, urls_origen)
        if not canales:
            continue

        lineas = construir_m3u(canales)
        if len(lineas) <= 1:
            continue

        archivo_salida = BASE_DIR / str(numero_actual)
        archivar_lista_anterior(archivo_salida, marca_tiempo)
        archivo_salida.write_text("\n".join(lineas) + "\n", encoding="utf-8")
        print(f"Guardada lista en '{archivo_salida.name}' ({(len(lineas) - 1) // 2} canales).")

        numero_actual += 1
        archivos_creados += 1

    if archivos_creados == 0:
        print("ERROR: Ningún origen devolvió canales válidos.")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
```[cite: 1]


¿Quieres que revisemos algún otro detalle o que añadamos alguna regla extra en el script?
