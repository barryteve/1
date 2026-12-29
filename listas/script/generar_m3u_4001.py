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
          python3 listas/script/extraer_json.py \
            --url "https://gabriel-acestream.pages.dev/" \
            --out listas/acestream_ids.json \
            --debug listas/debug_raw.json

      - name: Generar lista 4001
        run: |
          python3 listas/script/generar_m3u_4001.py \
            --json-file listas/acestream_ids.json \
            --out listas/vigentes/4001

      - name: Subir debug si falla
        if: failure()
        uses: actions/upload-artifact@v4
        with:
          name: debug-extraccion
          path: listas/debug_raw.json

      - name: Commit si hay cambios
        run: |
          git config user.name "github-actions[bot]"
          git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
          git add listas/acestream_ids.json listas/vigentes/4001
          if ! git diff --staged --quiet; then
            git commit -m "chore: actualizar json y lista 4001"
            git push
          fi
