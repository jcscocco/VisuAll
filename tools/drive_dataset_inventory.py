import argparse
import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path


IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
VIDEO_EXTS = {".mp4", ".mov", ".avi", ".mkv"}
LETTERS = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
CRITICAL = ["E", "I", "U", "J", "X"]
DYNAMIC = ["H", "J", "K", "X", "Z"]


def count_media(folder: Path, exts: set[str]) -> int:
    if not folder.exists():
        return 0
    return sum(1 for path in folder.iterdir() if path.is_file() and path.suffix.lower() in exts)


def resolve_photos_root(root: Path) -> Path | None:
    candidates = [
        root / "7_fotos",
        root / "fotos",
        root,
    ]
    for candidate in candidates:
        if (candidate / "train").exists() or (candidate / "test").exists():
            return candidate
    return None


def resolve_dynamic_root(root: Path) -> Path | None:
    candidates = [
        root / "5_videos_dinamicas",
        root / "videos_dinamicas",
        root / "videos_lstm",
        root,
    ]
    for candidate in candidates:
        if any((candidate / letter).exists() for letter in DYNAMIC):
            return candidate
    return None


def inventory(root: Path) -> dict:
    photos_root = resolve_photos_root(root)
    dynamic_root = resolve_dynamic_root(root)
    result = {
        "root": str(root),
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "photos_root": str(photos_root) if photos_root else None,
        "dynamic_root": str(dynamic_root) if dynamic_root else None,
        "static_images": {},
        "dynamic_videos": {},
        "critical": {},
    }

    static_totals = defaultdict(int)
    for split in ["train", "test"]:
        split_counts = {}
        split_root = photos_root / split if photos_root else None
        for letter in LETTERS:
            count = count_media(split_root / letter, IMAGE_EXTS) if split_root else 0
            split_counts[letter] = count
            static_totals[letter] += count
        result["static_images"][split] = split_counts

    dynamic_counts = {}
    for letter in DYNAMIC:
        count = count_media(dynamic_root / letter, VIDEO_EXTS) if dynamic_root else 0
        dynamic_counts[letter] = count
    result["dynamic_videos"] = dynamic_counts

    for letter in CRITICAL:
        result["critical"][letter] = {
            "static_images": int(static_totals[letter]),
            "dynamic_videos": int(dynamic_counts.get(letter, 0)),
        }
    return result


def render_report(data: dict) -> str:
    lines = []
    lines.append("Inventario do Drive VisuAll")
    lines.append(f"Pasta local: {data['root']}")
    lines.append(f"Fotos: {data['photos_root'] or 'nao encontrada'}")
    lines.append(f"Videos dinamicos: {data['dynamic_root'] or 'nao encontrada'}")
    lines.append("")
    lines.append("Letras criticas")
    for letter in CRITICAL:
        item = data["critical"][letter]
        lines.append(
            f"- {letter}: {item['static_images']} imagens estaticas | "
            f"{item['dynamic_videos']} videos dinamicos"
        )

    lines.append("")
    lines.append("Fotos por letra")
    lines.append("Letra | Train | Test | Total")
    lines.append("------|-------|------|------")
    for letter in LETTERS:
        train = data["static_images"]["train"][letter]
        test = data["static_images"]["test"][letter]
        total = train + test
        lines.append(f"{letter:>5} | {train:>5} | {test:>4} | {total:>5}")

    lines.append("")
    lines.append("Videos dinamicos")
    for letter in DYNAMIC:
        lines.append(f"- {letter}: {data['dynamic_videos'][letter]}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("drive_root", help="Pasta local baixada do Google Drive.")
    parser.add_argument("--output-dir", default="")
    args = parser.parse_args()

    root = Path(args.drive_root)
    if not root.exists():
        raise SystemExit(f"Pasta nao encontrada: {root}")

    output_dir = Path(args.output_dir) if args.output_dir else Path("drive_reports")
    output_dir.mkdir(parents=True, exist_ok=True)

    data = inventory(root)
    report = render_report(data)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    json_path = output_dir / f"drive_inventory_{timestamp}.json"
    report_path = output_dir / f"drive_inventory_{timestamp}.txt"
    latest_path = output_dir / "drive_inventory_latest.txt"

    json_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    report_path.write_text(report + "\n", encoding="utf-8")
    latest_path.write_text(report + "\n", encoding="utf-8")
    print(report)
    print("")
    print(f"Relatorio salvo em: {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
