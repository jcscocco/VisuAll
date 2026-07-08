import argparse
import csv
import json
import pickle
from collections import Counter
from datetime import datetime
from pathlib import Path


STATIC_CSV = "visuall_libras_phone_dataset.csv"
DYNAMIC_CSV = "visuall_libras_dynamic_phone_dataset.csv"
STATIC_LABELS = list("ABCDEFGILMNOPQRSTUVWY")
DYNAMIC_LABELS = list("HJKXZ")


def require_ml_libs():
    try:
        import numpy as np
        from sklearn.metrics import classification_report, confusion_matrix
        from sklearn.model_selection import train_test_split
        from sklearn.neural_network import MLPClassifier
        from sklearn.preprocessing import LabelEncoder
    except Exception as exc:
        raise SystemExit(
            "Dependencias de treino nao encontradas. Use o venv do prototipo Tudo "
            "ou instale numpy e scikit-learn.\n"
            f"Erro original: {exc}"
        )
    try:
        from skl2onnx import convert_sklearn
        from skl2onnx.common.data_types import FloatTensorType
    except Exception:
        convert_sklearn = None
        FloatTensorType = None
    return {
        "np": np,
        "classification_report": classification_report,
        "confusion_matrix": confusion_matrix,
        "train_test_split": train_test_split,
        "MLPClassifier": MLPClassifier,
        "LabelEncoder": LabelEncoder,
        "convert_sklearn": convert_sklearn,
        "FloatTensorType": FloatTensorType,
    }


def load_phone_csv(csv_path: Path, feature_count: int, libs):
    np = libs["np"]
    if not csv_path.exists() or csv_path.stat().st_size == 0:
        return np.empty((0, feature_count), dtype=np.float32), np.array([], dtype=str)

    rows = []
    labels = []
    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            label = (row.get("label") or "").strip().upper()
            features = []
            for index in range(feature_count):
                value = row.get(f"f{index}")
                if value is None:
                    features = []
                    break
                try:
                    features.append(float(value))
                except ValueError:
                    features = []
                    break
            if label and len(features) == feature_count:
                labels.append(label)
                rows.append(features)

    if not rows:
        return np.empty((0, feature_count), dtype=np.float32), np.array([], dtype=str)
    return np.array(rows, dtype=np.float32), np.array(labels, dtype=str)


def load_base_npz(npz_path: Path | None, feature_count: int, libs):
    np = libs["np"]
    if not npz_path or not npz_path.exists():
        return np.empty((0, feature_count), dtype=np.float32), np.array([], dtype=str)
    data = np.load(npz_path, allow_pickle=True)
    x = data["X"].astype(np.float32)
    y = data["y"].astype(str)
    if x.shape[1] != feature_count:
        raise SystemExit(f"{npz_path} tem {x.shape[1]} features, esperado {feature_count}.")
    return x, y


def repeat_phone_samples(x_phone, y_phone, weight: int, libs):
    np = libs["np"]
    if len(x_phone) == 0 or weight <= 1:
        return x_phone, y_phone
    return np.repeat(x_phone, weight, axis=0), np.repeat(y_phone, weight, axis=0)


def augment_dynamic_samples(x, y, libs):
    np = libs["np"]
    if len(x) == 0 or x.shape[1] != 420:
        return x, y

    rng = np.random.default_rng(123)
    augmented_x = [x]
    augmented_y = [y]
    base_positions = np.arange(10, dtype=np.float32)

    def warp_one(sample, strength: float):
        sequence = sample.reshape(10, 42)
        center = 4.5
        source_positions = np.clip(center + (base_positions - center) * strength, 0, 9)
        warped = np.empty_like(sequence)
        for feature in range(sequence.shape[1]):
            warped[:, feature] = np.interp(source_positions, base_positions, sequence[:, feature])
        return warped.reshape(420)

    for strength in (0.82, 1.18):
        warped = np.array([warp_one(sample, strength) for sample in x], dtype=np.float32)
        augmented_x.append(warped)
        augmented_y.append(y.copy())

    for noise_scale in (0.012, 0.020):
        noise = rng.normal(0.0, noise_scale, size=x.shape).astype(np.float32)
        augmented_x.append((x + noise).astype(np.float32))
        augmented_y.append(y.copy())

    for scale in (0.88, 1.12):
        scaled = (x * np.float32(scale)).astype(np.float32)
        augmented_x.append(scaled)
        augmented_y.append(y.copy())

    return np.concatenate(augmented_x, axis=0), np.concatenate(augmented_y, axis=0)


def balance_dataset(x, y, labels, max_per_class: int, libs):
    np = libs["np"]
    rng = np.random.default_rng(42)
    selected = []
    for label in labels:
        idx = np.where(y == label)[0]
        if len(idx) == 0:
            continue
        if len(idx) > max_per_class:
            idx = rng.choice(idx, max_per_class, replace=False)
        selected.extend(idx.tolist())
    if not selected:
        return x[:0], y[:0]
    selected = np.array(selected)
    return x[selected], y[selected]


def train_one_model(
    name: str,
    x_base,
    y_base,
    x_phone,
    y_phone,
    labels,
    feature_count: int,
    output_dir: Path,
    model_filename: str,
    labels_filename: str,
    phone_weight: int,
    max_per_class: int,
    libs,
):
    np = libs["np"]
    LabelEncoder = libs["LabelEncoder"]
    MLPClassifier = libs["MLPClassifier"]
    train_test_split = libs["train_test_split"]
    classification_report = libs["classification_report"]
    confusion_matrix = libs["confusion_matrix"]
    convert_sklearn = libs["convert_sklearn"]
    FloatTensorType = libs["FloatTensorType"]

    x_phone_rep, y_phone_rep = repeat_phone_samples(x_phone, y_phone, phone_weight, libs)
    if feature_count == 420:
        x_phone_rep, y_phone_rep = augment_dynamic_samples(x_phone_rep, y_phone_rep, libs)
    x = np.concatenate([x_base, x_phone_rep], axis=0)
    y = np.concatenate([y_base, y_phone_rep], axis=0)

    mask = np.isin(y, labels)
    x = x[mask]
    y = y[mask]
    x, y = balance_dataset(x, y, labels, max_per_class, libs)

    counts = {label: int((y == label).sum()) for label in labels}
    present_labels = [label for label in labels if counts[label] > 0]
    if len(present_labels) < 2:
        print(f"\n{name}: dados insuficientes para treinar.")
        return {}

    print(f"\n{name}")
    print(f"Amostras totais: {len(x)} | features: {feature_count}")
    print(f"Distribuicao: {counts}")

    encoder = LabelEncoder()
    y_enc = encoder.fit_transform(y)

    can_stratify = min((y_enc == klass).sum() for klass in set(y_enc)) >= 2
    if can_stratify:
        x_train, x_test, y_train, y_test = train_test_split(
            x, y_enc, test_size=0.2, random_state=42, stratify=y_enc
        )
    else:
        x_train, x_test, y_train, y_test = x, x, y_enc, y_enc

    model = MLPClassifier(
        hidden_layer_sizes=(256, 128),
        activation="relu",
        max_iter=500,
        random_state=42,
        early_stopping=can_stratify,
        validation_fraction=0.1,
        verbose=False,
    )
    model.fit(x_train, y_train)

    y_pred = model.predict(x_test)
    report = classification_report(
        y_test,
        y_pred,
        labels=list(range(len(encoder.classes_))),
        target_names=encoder.classes_,
        zero_division=0,
    )
    print(report)
    matrix = confusion_matrix(
        y_test,
        y_pred,
        labels=list(range(len(encoder.classes_))),
    )

    output_dir.mkdir(parents=True, exist_ok=True)
    pkl_name = model_filename.replace(".onnx", ".pkl")
    with (output_dir / pkl_name).open("wb") as handle:
        pickle.dump({"model": model, "classes": encoder.classes_}, handle)

    if convert_sklearn is not None and FloatTensorType is not None:
        onnx_model = convert_sklearn(
            model,
            initial_types=[("landmarks_input", FloatTensorType([None, feature_count]))],
            options={id(model): {"zipmap": False}},
            target_opset=12,
        )
        (output_dir / model_filename).write_bytes(onnx_model.SerializeToString())
    else:
        print("Aviso: skl2onnx nao instalado. Modelo salvo em .pkl, mas ONNX nao foi gerado.")

    (output_dir / labels_filename).write_text(
        "\n".join(encoder.classes_) + "\n",
        encoding="utf-8",
    )
    (output_dir / f"{name.lower()}_report.txt").write_text(report, encoding="utf-8")
    write_confusion_files(name.lower(), encoder.classes_, matrix, output_dir)
    return counts


def write_training_counts(output_dir: Path, training_dir: Path, static_counts: dict, dynamic_counts: dict, args):
    total = Counter()
    total.update(static_counts)
    total.update(dynamic_counts)

    payload = {
        "training_dir": str(training_dir),
        "phone_weight": args.phone_weight,
        "max_per_class": args.max_per_class,
        "static_counts": static_counts,
        "dynamic_counts": dynamic_counts,
        "counts_by_letter": {letter: int(total[letter]) for letter in sorted(total)},
    }
    (output_dir / "training_counts.json").write_text(
        json.dumps(payload, ensure_ascii=True, indent=2) + "\n",
        encoding="utf-8",
    )

    lines = [
        "Contagem real usada no treino",
        f"Treino: {training_dir}",
        f"Peso dos dados do celular/Drive: {args.phone_weight}",
        f"Limite por classe: {args.max_per_class}",
        "",
        "Estatico:",
    ]
    lines.extend(f"- {label}: {count}" for label, count in static_counts.items())
    lines.append("")
    lines.append("Dinamico:")
    lines.extend(f"- {label}: {count}" for label, count in dynamic_counts.items())
    lines.append("")
    lines.append("Total por letra:")
    lines.extend(f"- {label}: {int(total[label])}" for label in sorted(total))
    (output_dir / "training_counts.txt").write_text(
        "\n".join(lines) + "\n",
        encoding="utf-8",
    )


def write_confusion_files(name: str, classes, matrix, output_dir: Path):
    csv_lines = []
    csv_lines.append(",".join(["true\\pred"] + [str(label) for label in classes]))
    for label, row in zip(classes, matrix):
        csv_lines.append(",".join([str(label)] + [str(int(value)) for value in row]))
    (output_dir / f"{name}_confusion_matrix.csv").write_text(
        "\n".join(csv_lines) + "\n",
        encoding="utf-8",
    )

    confusions = []
    for i, true_label in enumerate(classes):
        for j, pred_label in enumerate(classes):
            if i == j:
                continue
            amount = int(matrix[i][j])
            if amount > 0:
                confusions.append((amount, str(true_label), str(pred_label)))

    lines = [f"Matriz de confusao {name.upper()}", ""]
    if confusions:
        lines.append("Principais confusoes:")
        for amount, true_label, pred_label in sorted(confusions, reverse=True)[:20]:
            lines.append(f"- {true_label} virou {pred_label}: {amount}")
    else:
        lines.append("Nenhuma confusao no conjunto de teste.")
    (output_dir / f"{name}_confusion_summary.txt").write_text(
        "\n".join(lines) + "\n",
        encoding="utf-8",
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--training-dir", default="training_exports")
    parser.add_argument("--base-static", default="")
    parser.add_argument("--base-dynamic", default="")
    parser.add_argument("--output-dir", default="")
    parser.add_argument("--phone-weight", type=int, default=4)
    parser.add_argument("--max-per-class", type=int, default=700)
    args = parser.parse_args()

    libs = require_ml_libs()
    training_dir = Path(args.training_dir)
    if training_dir.name == "training_exports":
        exports = sorted([p for p in training_dir.glob("visuall_training_*") if p.is_dir()])
        if exports:
            training_dir = exports[-1]

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = Path(args.output_dir) if args.output_dir else Path("model_exports") / f"phone_retrain_{timestamp}"

    static_csv = training_dir / STATIC_CSV
    dynamic_csv = training_dir / DYNAMIC_CSV
    x_phone_static, y_phone_static = load_phone_csv(static_csv, 42, libs)
    x_phone_dynamic, y_phone_dynamic = load_phone_csv(dynamic_csv, 420, libs)
    x_base_static, y_base_static = load_base_npz(Path(args.base_static) if args.base_static else None, 42, libs)
    x_base_dynamic, y_base_dynamic = load_base_npz(Path(args.base_dynamic) if args.base_dynamic else None, 420, libs)

    print(f"Treino usando pasta: {training_dir}")
    print(f"Saida: {output_dir}")
    print(f"Phone estatico: {len(x_phone_static)} amostras")
    print(f"Phone dinamico: {len(x_phone_dynamic)} amostras")

    static_counts = train_one_model(
        "STATIC",
        x_base_static,
        y_base_static,
        x_phone_static,
        y_phone_static,
        STATIC_LABELS,
        42,
        output_dir,
        "static_model.onnx",
        "static_labels.txt",
        args.phone_weight,
        args.max_per_class,
        libs,
    )
    dynamic_counts = train_one_model(
        "DYNAMIC",
        x_base_dynamic,
        y_base_dynamic,
        x_phone_dynamic,
        y_phone_dynamic,
        DYNAMIC_LABELS,
        420,
        output_dir,
        "dynamic_model.onnx",
        "dynamic_labels.txt",
        args.phone_weight,
        args.max_per_class,
        libs,
    )

    if static_counts or dynamic_counts:
        write_training_counts(output_dir, training_dir, static_counts, dynamic_counts, args)
        print("\nArquivos de modelo gerados em:")
        print(output_dir.resolve())
        print("Se houver ONNX/TXT, teste antes de copiar para app/src/main/assets.")
        print("Se houver apenas PKL, instale skl2onnx e rode novamente para gerar ONNX.")
    else:
        print("\nNenhum modelo gerado. Colete mais dados ou informe os datasets base.")


if __name__ == "__main__":
    main()
