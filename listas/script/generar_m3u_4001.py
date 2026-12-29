name: Extraer JSON y generar 4001

on:
  schedule:
    - cron: "0 */6 * * *"
  workflow_dispatch:

permissions:
  contents: write

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout
        uses: actions/checkout@v4

      - name: Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.12"

      - name: Instalar Playwright
        run: |
          python -m pip install --upgrade pip
          pip install playwright
          playwright install --with-deps chromium

      - name: Extraer JSON desde pages.dev
        run: |
          mkdir -p listas/snapshots/json
          python3 listas/script/extraer_json.py \
            --url "https://gabriel-acestream.pages.dev/" \
            --out listas/snapshots/json/acestream_ids.json \
            --debug listas/debug_raw.json

      - name: Generar lista 4001 vigente
        run: |
          mkdir -p listas/vigentes
          python3 listas/script/generar_m3u_4001.py \
            --json-file listas/snapshots/json/acestream_ids.json \
            --out listas/vigentes/4001

      - name: Guardar snapshots si hay cambios
        run: |
          git config user.name "github-actions[bot]"
          git config user.email "41898282+github-actions[bot]@users.noreply.github.com"

          # Formato pedido: YYYYDDMM_HHMM (ej. 20263012_2335)
          STAMP=$(date -u +"%Y%d%m_%H%M")
          mkdir -p listas/snapshots/json listas/snapshots/m3u

          JSON_CHANGED=0
          M3U_CHANGED=0

          if ! git diff --quiet -- listas/snapshots/json/acestream_ids.json || \
             git ls-files --error-unmatch listas/snapshots/json/acestream_ids.json >/dev/null 2>&1; then
            if ! git diff --quiet -- listas/snapshots/json/acestream_ids.json; then
              JSON_CHANGED=1
            fi
          else
            JSON_CHANGED=1
          fi

          if ! git diff --quiet -- listas/vigentes/4001 || \
             ! git ls-files --error-unmatch listas/vigentes/4001 >/dev/null 2>&1; then
            M3U_CHANGED=1
          fi

          if [ "$JSON_CHANGED" -eq 1 ]; then
            cp listas/snapshots/json/acestream_ids.json "listas/snapshots/json/acestream_ids_${STAMP}.json"
          fi

          if [ "$M3U_CHANGED" -eq 1 ]; then
            cp listas/vigentes/4001 "listas/snapshots/m3u/4001_${STAMP}"
          fi

          git add listas/snapshots/json listas/snapshots/m3u listas/vigentes/4001

          if ! git diff --staged --quiet; then
            git commit -m "chore: actualizar json y lista 4001 (${STAMP})"
            git push
          fi

      - name: Subir debug si falla
        if: failure()
        uses: actions/upload-artifact@v4
        with:
          name: debug-extraccion
          path: listas/debug_raw.json
