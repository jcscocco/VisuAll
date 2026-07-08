import argparse
import csv
import json
from pathlib import Path


DEFAULT_MAP = {
    "AJUDAR": ["Ajudar"],
    "COMPUTADOR": ["Computador"],
    "CONVERSAR": ["Comunicar", "Bater papo", "Conversar consigo mesmo"],
    "PESSOA": ["Pessoa"],
    "SURDO": ["Surdo"],
}


def norm(value: str) -> str:
    return " ".join(value.strip().lower().split())


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--index", default="tools/v_librasil_index.json")
    parser.add_argument("--output", default="body_exports/v_librasil_body_manifest.csv")
    args = parser.parse_args()

    index_path = Path(args.index)
    if not index_path.exists():
        raise SystemExit(
            f"Indice nao encontrado: {index_path}\n"
            "Baixe v-librasil.json do repositorio publico ou rode o download do indice primeiro."
        )

    data = json.loads(index_path.read_text(encoding="utf-8"))
    wanted = {
        norm(source): target
        for target, sources in DEFAULT_MAP.items()
        for source in sources
    }

    rows = []
    for item in data:
        sign = str(item.get("sign") or "").strip()
        target = wanted.get(norm(sign))
        video_url = str(item.get("video_url") or "").strip()
        if not target or not video_url:
            continue
        rows.append({
            "label": target,
            "source_sign": sign,
            "interpreter": str(item.get("interpreter") or item.get("signer_id") or ""),
            "page_link": str(item.get("page_link") or ""),
            "video_name": str(item.get("video_name") or Path(video_url).name),
            "video_url": video_url,
        })

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=[
            "label", "source_sign", "interpreter", "page_link", "video_name", "video_url"
        ])
        writer.writeheader()
        writer.writerows(rows)

    print(f"Manifesto salvo em: {output_path}")
    by_label = {}
    for row in rows:
        by_label[row["label"]] = by_label.get(row["label"], 0) + 1
    for label in sorted(by_label):
        print(f"- {label}: {by_label[label]} videos")
    print(f"Total: {len(rows)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
