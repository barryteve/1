import argparse
import json
import sys
import urllib.request
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    req = urllib.request.Request(
        args.url,
        headers={"User-Agent": "Mozilla/5.0"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        raw = resp.read().decode("utf-8")

    # Valida que sea JSON antes de escribir
    data = json.loads(raw)
    if not isinstance(data, list):
        raise ValueError("El contenido descargado no es una lista JSON")

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Guardado {out_path} ({len(data)} elementos)")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"Error extrayendo JSON: {exc}", file=sys.stderr)
        sys.exit(1)
