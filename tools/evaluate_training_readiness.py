import argparse
import csv
import json
from collections import Counter
from pathlib import Path


LETTERS = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
CRITICAL_LETTERS = ["E", "I", "U", "J", "X"]
STATIC_FILE = "visuall_libras_phone_dataset.csv"
DYNAMIC_FILE = "visuall_libras_dynamic_phone_dataset.csv"
REQUIRED_MODEL_FILES = [
    "static_model.onnx",
    "static_labels.txt",
    "dynamic_model.onnx",
    "dynamic_labels.txt",
]
TARGET_BASIC = 24
TARGET_STRONG = 96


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


def model_files_ok(model_dir: Path) -> bool:
    return all((model_dir / filename).exists() for filename in REQUIRED_MODEL_FILES)


def load_model_training_counts(model_dir: Path) -> Counter:
    path = model_dir / "training_counts.json"
    if not path.exists():
        return Counter()
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return Counter()
    counts = Counter()
    for label, count in (payload.get("counts_by_letter") or {}).items():
        try:
            counts[str(label).upper()] = int(count)
        except (TypeError, ValueError):
            continue
    return counts


def status_for(count: int) -> str:
    if count >= TARGET_STRONG:
        return "FORTE"
    if count >= TARGET_BASIC:
        return "BASICO"
    if count > 0:
        return "INICIO"
    return "SEM DADOS"


def decide(counts: Counter, model_ok: bool) -> tuple[str, str]:
    strong_letters = [letter for letter in LETTERS if counts[letter] >= TARGET_STRONG]
    basic_letters = [letter for letter in LETTERS if counts[letter] >= TARGET_BASIC]
    critical_strong = [letter for letter in CRITICAL_LETTERS if counts[letter] >= TARGET_STRONG]
    critical_basic = [letter for letter in CRITICAL_LETTERS if counts[letter] >= TARGET_BASIC]

    if not model_ok:
        return "NAO APLICAR", "faltam arquivos obrigatorios do modelo"
    if len(critical_basic) < len(CRITICAL_LETTERS):
        return "NAO APLICAR", "letras criticas ainda nao chegaram ao basico"
    if len(critical_strong) < len(CRITICAL_LETTERS):
        return "TESTE LIMITADO", "letras criticas estao basicas, mas ainda nao fortes"
    if len(strong_letters) < 10:
        return "TESTE LIMITADO", "criticas fortes, mas poucas letras fortes no total"
    if len(basic_letters) < len(LETTERS):
        return "PODE TESTAR", "criticas fortes; ainda falta completar letras secundarias"
    return "PODE TESTAR", "base de treino suficiente para testar no aparelho"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--training-dir", required=True)
    parser.add_argument("--model-dir", required=True)
    args = parser.parse_args()

    training_dir = Path(args.training_dir)
    model_dir = Path(args.model_dir)

    counts = load_model_training_counts(model_dir)
    count_source = "modelo treinado"
    if not counts:
        static_counts = count_labels(training_dir / STATIC_FILE)
        dynamic_counts = count_labels(training_dir / DYNAMIC_FILE)
        counts = Counter()
        counts.update(static_counts)
        counts.update(dynamic_counts)
        count_source = "csv de coleta"

    model_ok = model_files_ok(model_dir)
    decision, reason = decide(counts, model_ok)

    strong_letters = [letter for letter in LETTERS if counts[letter] >= TARGET_STRONG]
    basic_letters = [letter for letter in LETTERS if counts[letter] >= TARGET_BASIC]
    weak_critical = [letter for letter in CRITICAL_LETTERS if counts[letter] < TARGET_STRONG]
    weak_general = [
        letter for letter in LETTERS
        if letter not in weak_critical and counts[letter] < TARGET_STRONG
    ]
    next_letters = weak_critical + weak_general

    lines = []
    lines.append("Diagnostico VisuAll")
    lines.append(f"Treino: {training_dir}")
    lines.append(f"Modelo: {model_dir}")
    lines.append("")
    lines.append(f"Decisao: {decision}")
    lines.append(f"Motivo: {reason}")
    lines.append(f"Fonte das contagens: {count_source}")
    lines.append(f"Modelos obrigatorios: {'OK' if model_ok else 'FALTANDO'}")
    lines.append(f"Basico: {len(basic_letters)}/{len(LETTERS)}")
    lines.append(f"Forte: {len(strong_letters)}/{len(LETTERS)}")
    lines.append("")
    lines.append("Letras criticas")
    for letter in CRITICAL_LETTERS:
        lines.append(f"- {letter}: {counts[letter]}/{TARGET_STRONG} {status_for(counts[letter])}")
    lines.append("")
    lines.append("Proximas coletas")
    lines.append(" ".join(next_letters[:12]) if next_letters else "todas fortes")
    lines.append("")
    lines.append("Tabela completa")
    for letter in LETTERS:
        lines.append(f"{letter}: {counts[letter]} {status_for(counts[letter])}")

    output = "\n".join(lines)
    print(output)
    (model_dir / "training_decision.txt").write_text(output + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
