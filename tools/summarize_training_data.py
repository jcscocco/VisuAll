import csv
import sys
from collections import Counter
from pathlib import Path


TARGET_BASIC_PER_LETTER = 24
TARGET_STRONG_PER_LETTER = 96
LETTERS = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
STATIC_FILE = "visuall_libras_phone_dataset.csv"
DYNAMIC_FILE = "visuall_libras_dynamic_phone_dataset.csv"


def count_labels(path: Path) -> Counter:
    counts = Counter()
    if not path.exists() or path.stat().st_size == 0:
        return counts
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            label = (row.get("label") or "").strip().upper()
            if label:
                counts[label] += 1
    return counts


def main() -> int:
    base = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
    if base.is_file():
        base = base.parent

    static_counts = count_labels(base / STATIC_FILE)
    dynamic_counts = count_labels(base / DYNAMIC_FILE)
    total_counts = Counter()
    total_counts.update(static_counts)
    total_counts.update(dynamic_counts)

    lines = []
    lines.append("Resumo de treino VisuAll")
    lines.append(f"Pasta: {base}")
    lines.append("")
    lines.append("Letra | Amostras | Status")
    lines.append("------|----------|-------")

    basic_ready = 0
    strong_ready = 0
    missing = []
    for letter in LETTERS:
        count = total_counts[letter]
        if count >= TARGET_STRONG_PER_LETTER:
            status = "FORTE"
            basic_ready += 1
            strong_ready += 1
        elif count >= TARGET_BASIC_PER_LETTER:
            status = f"BASICO, ideal +{TARGET_STRONG_PER_LETTER - count}"
            basic_ready += 1
        elif count > 0:
            status = f"faltam {TARGET_BASIC_PER_LETTER - count} p/ basico"
            missing.append(letter)
        else:
            status = "sem dados"
            missing.append(letter)
        lines.append(f"{letter:>5} | {count:>8} | {status}")

    percent = int((basic_ready * 100) / len(LETTERS))
    lines.append("")
    lines.append(f"Basico: {basic_ready}/{len(LETTERS)} ({percent}%)")
    lines.append(f"Forte: {strong_ready}/{len(LETTERS)}")
    lines.append(f"Total de linhas: {sum(total_counts.values())}")
    lines.append("Proximas letras: " + (" ".join(missing[:12]) if missing else "todas prontas"))

    output = "\n".join(lines)
    print(output)
    (base / "training_summary.txt").write_text(output + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
