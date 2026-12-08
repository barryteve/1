from pathlib import Path
import urllib.request
import urllib.error
import ssl
import json

URLS = [
    "https://ipfs.bytokyo.dpdns.org/k51qzi5uqu5dh5qej4b9wlcr5i6vhc7rcfkekhrxqek5c9lk6gdaiik820fecs/hashes.json",
    "https://dweb.link/ipns/k51qzi5uqu5dh5qej4b9wlcr5i6vhc7rcfkekhrxqek5c9lk6gdaiik820fecs/hashes.json",
    "https://ipfs.io/ipns/k51qzi5uqu5dh5qej4b9wlcr5i6vhc7rcfkekhrxqek5c9lk6gdaiik820fecs/hashes.json",
]
OUTPUT_FILE = Path(__file__).resolve().parent / "lista_laliga.txt"
DEFAULT_GROUP = "LA_LIGA"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json,text/plain,*/*",
    "Accept-Language": "es-ES,es;q=0.9,en;q=0.8",
    "Connection": "keep-alive",
}


def fetch_json(urls: list[str]):
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE

    last_error = None
    for url in urls:
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, context=ctx, timeout=30) as response:
                raw = response.read().decode("utf-8", errors="replace")
                print(f"Descargados {len(raw)} bytes desde {url}")
                return json.loads(raw)
        except Exception as e:
            print(f"Fallo en {url}: {e}")
            last_error = e

    raise RuntimeError(f"No se pudo descargar el JSON en ninguna URL. Último error: {last_error}")


def extract_items(data) -> list[dict]:
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key, value in data.items():
            if isinstance(value, list):
                print(f"Lista encontrada en la clave: '{key}'")
                return value
        items = []
        for k, v in data.items():
            if isinstance(v, dict):
                v.setdefault("hash", k)
                items.append(v)
        if items:
            return items
    raise ValueError(f"Estructura no reconocida: {type(data)}")


def format_group(raw_group: str) -> str:
    cleaned = raw_group.strip()
    if not cleaned:
        return DEFAULT_GROUP
    return cleaned


def build_m3u_lines(items: list[dict]) -> list[str]:
    lines: list[str] = ["#EXTM3U"]
    for item in items:
        if not isinstance(item, dict):
            continue

        title = str(item.get("title") or item.get("name") or "").strip()
        tvg_id = str(item.get("tvg_id") or item.get("id") or "").strip()
        logo = str(item.get("logo") or item.get("tvg_logo") or "").strip()
        raw_group = str(
            item.get("group")
            or item.get("group-title")
            or item.get("group_title")
            or ""
        )
        group_title = format_group(raw_group)

        acestream_hash = str(
            item.get("hash") or item.get("url") or item.get("id") or ""
        ).strip()
        acestream_hash = acestream_hash.replace("acestream://", "")

        if not acestream_hash:
            continue

        extinf = (
            f'#EXTINF:-1 tvg-id="{tvg_id}" '
            f'tvg-name="{title}" '
            f'tvg-logo="{logo}" '
            f'group-title="{group_title}",{title}'
        )
        lines.append(extinf)
        lines.append(f"acestream://{acestream_hash}")
    return lines


def main() -> None:
    try:
        data = fetch_json(URLS)
        items = extract_items(data)
        print(f"Elementos encontrados en el JSON: {len(items)}")

        lines = build_m3u_lines(items)
        if len(lines) <= 1:
            raise RuntimeError("No se generaron canales válidos.")

        OUTPUT_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"Archivo guardado en: {OUTPUT_FILE.resolve()}")
        print(f"Total canales exportados: {(len(lines) - 1) // 2}")
    except Exception as e:
        print(f"ERROR: {e}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
```[cite: 2]

#### 2. `actualizar-lista.yml`

```yaml
name: Actualizar lista Acestream

on:
  schedule:
    - cron: "0 */1 * * *"
  workflow_dispatch:

concurrency:
  group: actualizar-lista-112-${{ github.ref }}
  cancel-in-progress: false

permissions:
  contents: write

jobs:
  update:
    runs-on: ubuntu-latest
    steps:
      - name: Descargar repositorio
        uses: actions/checkout@v4

      - name: Configurar Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.12"

      - name: Generar lista
        run: python generar_lista.py

      - name: Archivar anterior y actualizar 112
        run: |
          if [ -f "112" ] && cmp -s "lista_laliga.txt" "112"; then
            echo "La lista 112 no ha cambiado. No se archiva ni se actualiza."
            rm -f lista_laliga.txt
            exit 0
          fi

          mkdir -p antiguas
          if [ -f "112" ]; then
            marca_tiempo=$(date +"%Y%m%d_%H%M%S")
            mv "112" "antiguas/112_${marca_tiempo}"
            echo "Lista anterior movida a antiguas/112_${marca_tiempo}"
          fi

          mv lista_laliga.txt "112"

      - name: Subir cambios a GitHub
        run: |
          git config user.name "github-actions[bot]"
          git config user.email "41898282+github-actions[bot]@users.noreply.github.com"

          git pull --rebase --autostash origin main || {
            git checkout --theirs -- 112 antiguas 2>/dev/null || true
            git add -f 112 antiguas 2>/dev/null || true
            git rebase --continue
          }

          git add -f 112 antiguas 2>/dev/null || true

          git diff --cached --stat
          if git diff --cached --quiet; then
            echo "Sin cambios que subir."
            exit 0
          fi

          git commit -m "Actualizar lista 112"
          git push
```[cite: 2, 3]

### Cómo probarlo ahora mismo para ver `antiguas/112_...`
1. Guarda ambos archivos en `main` (asegúrate de editar el `.yml` que está dentro de `.github/workflows/`).
2. Para forzar una prueba real aunque el origen aún no haya cambiado los canales, edita una línea cualquiera de `112` en GitHub y lanza **Actions -> Run workflow**.
3. Verás en el log del paso **Archivar anterior y actualizar 112** el mensaje `Lista anterior movida a antiguas/112_AAAAMMDD_HHMMSS` y aparecerá la carpeta `antiguas/` en tu repositorio.
