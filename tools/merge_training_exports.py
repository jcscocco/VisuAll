import argparse
import csv
from collections import Counter
from datetime import datetime
from pathlib import Path


STATIC_FILE = "visuall_libras_phone_dataset.csv"
DYNAMIC_FILE = "visuall_libras_dynamic_phone_dataset.csv"


def latest_named(root: Path, prefix: str) -> Path | None:
    candidates = [
        path for path in root.glob("visuall_training_*")
        if path.is_dir() and path.name.startswith(prefix)
    ]
    return sorted(candidates, key=lambda path: path.stat().st_mtime)[-1] if candidates else None


def default_inputs(root: Path) -> list[Path]:
    inputs = []
    latest_phone = latest_named(root, "visuall_training_202")
    latest_drive = latest_named(root, "visuall_training_drive_")
    if latest_phone:
        inputs.append(latest_phone)
    if latest_drive and latest_drive not in inputs:
        inputs.append(latest_drive)
    return inputs


def merge_file(inputs: list[Path], output_dir: Path, filename: str) -> Counter:
    output_path = output_dir / filename
    header_written = False
    counts = Counter()

    with output_path.open("w", encoding="utf-8", newline="") as out_handle:
        writer = None
        for folder in inputs:
            path = folder / filename
            if not path.exists() or path.stat().st_size == 0:
                continue
            with path.open("r", encoding="utf-8", newline="") as in_handle:
                reader = csv.DictReader(in_handle)
                if not reader.fieldnames:
                    continue
                if not header_written:
                    writer = csv.DictWriter(out_handle, fieldnames=reader.fieldnames)
                    writer.writeheader()
                    header_written = True
                if writer is None:
                    continue
                for row in reader:
                    label = (row.get("label") or "").strip().upper()
                    if not label:
                        continue
                    writer.writerow(row)
                    counts[label] += 1

    if not header_written:
        output_path.unlink(missing_ok=True)
    return counts


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("folders", nargs="*")
    parser.add_argument("--training-root", default="training_exports")
    parser.add_argument("--output-dir", default="")
    args = parser.parse_args()

    training_root = Path(args.training_root)
    inputs = [Path(folder) for folder in args.folders]
    if not inputs:
        inputs = default_inputs(training_root)

    inputs = [path for path in inputs if path.exists() and path.is_dir()]
    if not inputs:
        raise SystemExit("Nenhuma pasta de treino encontrada para juntar.")

    output_dir = Path(args.output_dir) if args.output_dir else training_root / (
        "visuall_training_merged_" + datetime.now().strftime("%Y%m%d_%H%M%S")
    )
    output_dir.mkdir(parents=True, exist_ok=True)

    static_counts = merge_file(inputs, output_dir, STATIC_FILE)
    dynamic_counts = merge_file(inputs, output_dir, DYNAMIC_FILE)
    total = Counter()
    total.update(static_counts)
    total.update(dynamic_counts)

    lines = []
    lines.append("Merge de treino VisuAll")
    lines.append(f"Saida: {output_dir}")
    lines.append("")
    lines.append("Entradas:")
    for folder in inputs:
        lines.append(f"- {folder}")
    lines.append("")
    lines.append("Amostras por letra:")
    for label, count in sorted(total.items()):
        lines.append(f"- {label}: {count}")
    lines.append("")
    lines.append(f"Total: {sum(total.values())}")

    report = "\n".join(lines)
    (output_dir / "merge_report.txt").write_text(report + "\n", encoding="utf-8")
    print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
