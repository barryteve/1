import re
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class FuenteIPNS:
    clave: str
    ipns_key: str
    ruta_archivo: str
    salida_relativa: str

    @property
    def urls_candidatas(self) -> list[str]:
        return [
            f"https://{self.ipns_key}.ipns.inbrowser.link/{self.ruta_archivo}",
            f"https://ipfs.io/ipns/{self.ipns_key}/{self.ruta_archivo}",
            f"https://dweb.link/ipns/{self.ipns_key}/{self.ruta_archivo}",
            f"https://cloudflare-ipfs.com/ipns/{self.ipns_key}/{self.ruta_archivo}",
        ]


REPO_ROOT = Path(__file__).resolve().parents[2]
RUTA_ARCHIVO = "hashes_acestream.m3u"
SALIDA_2014 = REPO_ROOT / "listas" / "vigentes" / "2014_IPNS_Hashes_ipns_hashes"

FUENTES: tuple[FuenteIPNS, ...] = (
    FuenteIPNS(
        clave="2007",
        ipns_key="k51qzi5uqu5di462t7j4vu4akwfhvtjhy88qbupktvoacqfqe9uforjvhyi4wr",
        ruta_archivo=RUTA_ARCHIVO,
        salida_relativa="listas/vigentes/2007_IPNS_Hashes_ipns_hashes",
    ),
    FuenteIPNS(
        clave="2013",
        ipns_key="k51qzi5uqu5dh5qej4b9wlcr5i6vhc7rcfkekhrxqek5c9lk6gdaiik820fecs",
        ruta_archivo=RUTA_ARCHIVO,
        salida_relativa="listas/vigentes/2013_IPNS_Hashes_ipns_hashes",
    ),
)

HEX_40_RE = re.compile(r"\b[0-9a-fA-F]{40}\b")


def es_m3u_valido(texto: str) -> bool:
    s = texto.lstrip("\ufeff").strip()
    if not s:
        return False
    low = s[:1000].lower()
    if ("<html" in low or "<!doctype html" in low or "just a moment" in low) and "#extm3u" not in low:
        return False
    if "cloudflare" in low and "#extm3u" not in low:
        return False
    return (
        ("#extm3u" in low)
        or ("#extinf" in low)
        or ("acestream://" in low)
        or (len(HEX_40_RE.findall(s)) >= 5)
    )


def descargar_m3u(fuente: FuenteIPNS) -> str | None:
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
        ),
        "Accept": "text/plain,application/octet-stream,*/*;q=0.8",
    }
    for url in fuente.urls_candidatas:
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=35) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
            if es_m3u_valido(raw):
                print(f"[OK] [{fuente.clave}] Descarga válida desde: {url} ({len(raw)} bytes)")
                return raw.replace("\r\n", "\n").strip() + "\n"
            print(f"[AVISO] [{fuente.clave}] Respuesta no válida/bloqueada desde: {url}")
        except urllib.error.HTTPError as e:
            print(f"[AVISO] [{fuente.clave}] HTTP {e.code} en {url}")
        except Exception as e:
            print(f"[AVISO] [{fuente.clave}] Error en {url}: {e}")
    return None


def actualizar_fuente(fuente: FuenteIPNS) -> str | None:
    contenido = descargar_m3u(fuente)
    if not contenido:
        print(
            f"[ERROR] [{fuente.clave}] No se pudo obtener un M3U válido desde los gateways IPNS "
            "(probable bloqueo Cloudflare/TOS)."
        )
        return None

    salida = REPO_ROOT / fuente.salida_relativa
    salida.parent.mkdir(parents=True, exist_ok=True)
    if salida.exists() and salida.read_text(encoding="utf-8", errors="replace") == contenido:
        print(f"[OK] [{fuente.clave}] Sin cambios en {fuente.salida_relativa}.")
        return contenido

    salida.write_text(contenido, encoding="utf-8")
    print(f"[OK] [{fuente.clave}] Actualizado: {salida}")
    return contenido


def construir_unificada_2014(contenidos: list[str]) -> str:
    lineas: list[str] = ["#EXTM3U"]
    for bloque in contenidos:
        for linea in bloque.splitlines():
            limpia = linea.strip()
            if not limpia or limpia.upper() == "#EXTM3U":
                continue
            lineas.append(linea)
    return "\n".join(lineas) + "\n"


def main() -> int:
    contenidos: list[str] = []
    for fuente in FUENTES:
        contenido = actualizar_fuente(fuente)
        if not contenido:
            return 1
        contenidos.append(contenido)

    unificada = construir_unificada_2014(contenidos)
    SALIDA_2014.parent.mkdir(parents=True, exist_ok=True)
    if SALIDA_2014.exists() and SALIDA_2014.read_text(encoding="utf-8", errors="replace") == unificada:
        print("[OK] [2014] Sin cambios en listas/vigentes/2014_IPNS_Hashes_ipns_hashes.")
        return 0

    SALIDA_2014.write_text(unificada, encoding="utf-8")
    print(f"[OK] [2014] Actualizado: {SALIDA_2014}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
