import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

IPNS_KEY = "k51qzi5uqu5di462t7j4vu4akwfhvtjhy88qbupktvoacqfqe9uforjvhyi4wr"
RUTA_ARCHIVO = "hashes_acestream.m3u"

URLS_CANDIDATAS = [
    f"https://{IPNS_KEY}.ipns.inbrowser.link/{RUTA_ARCHIVO}",
    f"https://ipfs.io/ipns/{IPNS_KEY}/{RUTA_ARCHIVO}",
    f"https://dweb.link/ipns/{IPNS_KEY}/{RUTA_ARCHIVO}",
    f"https://cloudflare-ipfs.com/ipns/{IPNS_KEY}/{RUTA_ARCHIVO}",
]

REPO_ROOT = Path(__file__).resolve().parents[2]
SALIDA_VIGENTE = REPO_ROOT / "listas" / "vigentes" / "2007_IPNS_Hashes_ipns_hashes"

HEX_40_RE = re.compile(r"\b[0-9a-fA-F]{40}\b")


def es_m3u_valido(texto: str) -> bool:
    s = texto.lstrip("\ufeff").strip()
    if not s:
        return False
    low = s[:1000].lower()
    if "<html" in low or "<!doctype html" in low or "just a moment" in low or "cloudflare" in low and "#extm3u" not in low:
        return False
    return ("#extm3u" in low) or ("#extinf" in low) or ("acestream://" in low) or (len(HEX_40_RE.findall(s)) >= 5)


def descargar_m3u() -> str | None:
    headers = {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
        "Accept": "text/plain,application/octet-stream,*/*;q=0.8",
    }
    for url in URLS_CANDIDATAS:
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=35) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
            if es_m3u_valido(raw):
                print(f"[OK] Descarga válida desde: {url} ({len(raw)} bytes)")
                return raw.replace("\r\n", "\n").strip() + "\n"
            print(f"[AVISO] Respuesta no válida/bloqueada desde: {url}")
        except urllib.error.HTTPError as e:
            print(f"[AVISO] HTTP {e.code} en {url}")
        except Exception as e:
            print(f"[AVISO] Error en {url}: {e}")
    return None


def main() -> int:
    contenido = descargar_m3u()
    if not contenido:
        print("[ERROR] No se pudo obtener un M3U válido desde los gateways IPNS (probable bloqueo Cloudflare/TOS).")
        return 1

    SALIDA_VIGENTE.parent.mkdir(parents=True, exist_ok=True)
    if SALIDA_VIGENTE.exists() and SALIDA_VIGENTE.read_text(encoding="utf-8", errors="replace") == contenido:
        print("[OK] Sin cambios en listas/vigentes/2007_IPNS_Hashes_ipns_hashes.")
        return 0

    SALIDA_VIGENTE.write_text(contenido, encoding="utf-8")
    print(f"[OK] Actualizado: {SALIDA_VIGENTE}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
