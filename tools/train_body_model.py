import argparse
import csv
from collections import Counter
from datetime import datetime
from pathlib import Path


BODY_FILE = "visuall_libras_body_dataset.csv"
WINDOW = 30
FRAME_FEATURES = 225
FEATURES = WINDOW * FRAME_FEATURES


def require_training_libs():
    try:
        import numpy as np
        import tensorflow as tf
        from sklearn.model_selection import train_test_split
        from sklearn.preprocessing import LabelEncoder
        from sklearn.metrics import classification_report, confusion_matrix
    except Exception as exc:
        raise SystemExit(
            "Dependencias de treino do corpo nao encontradas.\n"
            "Use um Python com tensorflow, numpy e scikit-learn.\n"
            f"Erro original: {exc}"
        )
    return np, tf, train_test_split, LabelEncoder, classification_report, confusion_matrix


def load_body_csv(path: Path, np):
    rows = []
    labels = []
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            label = (row.get("label") or "").strip().upper()
            values = []
            for index in range(FEATURES):
                raw = row.get(f"f{index}")
                if raw is None:
                    values = []
                    break
                try:
                    values.append(float(raw))
                except ValueError:
                    values = []
                    break
            if label and len(values) == FEATURES:
                labels.append(label)
                rows.append(values)
    if not rows:
        raise SystemExit(f"CSV sem linhas validas: {path}")
    x = np.array(rows, dtype=np.float32).reshape((-1, WINDOW, FRAME_FEATURES))
    y = np.array(labels, dtype=str)
    return x, y


def write_confusion(output_dir: Path, classes, matrix):
    lines = [",".join(["true\\pred"] + [str(label) for label in classes])]
    for label, row in zip(classes, matrix):
        lines.append(",".join([str(label)] + [str(int(v)) for v in row]))
    (output_dir / "body_confusion_matrix.csv").write_text(
        "\n".join(lines) + "\n",
        encoding="utf-8",
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--training-dir", required=True)
    parser.add_argument("--output-dir", default="")
    parser.add_argument("--epochs", type=int, default=80)
    args = parser.parse_args()

    np, tf, train_test_split, LabelEncoder, classification_report, confusion_matrix = require_training_libs()
    training_dir = Path(args.training_dir)
    csv_path = training_dir / BODY_FILE
    if not csv_path.exists():
        raise SystemExit(f"CSV de corpo nao encontrado: {csv_path}")

    x, y = load_body_csv(csv_path, np)
    counts = Counter(y.tolist())
    if len(counts) < 2:
        raise SystemExit("Treino do corpo precisa de pelo menos 2 classes.")

    encoder = LabelEncoder()
    y_enc = encoder.fit_transform(y)
    y_onehot = tf.keras.utils.to_categorical(y_enc, num_classes=len(encoder.classes_))

    can_stratify = min(counts.values()) >= 2
    if can_stratify:
        x_train, x_test, y_train, y_test = train_test_split(
            x, y_onehot, test_size=0.2, random_state=42, stratify=y_enc
        )
    else:
        x_train, x_test, y_train, y_test = x, x, y_onehot, y_onehot

    model = tf.keras.Sequential([
        tf.keras.layers.Input(shape=(WINDOW, FRAME_FEATURES)),
        tf.keras.layers.Masking(mask_value=0.0),
        tf.keras.layers.Bidirectional(tf.keras.layers.LSTM(96, return_sequences=False)),
        tf.keras.layers.Dense(96, activation="relu"),
        tf.keras.layers.Dropout(0.25),
        tf.keras.layers.Dense(len(encoder.classes_), activation="softmax"),
    ])
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=0.001),
        loss="categorical_crossentropy",
        metrics=["accuracy"],
    )
    model.fit(
        x_train,
        y_train,
        validation_data=(x_test, y_test),
        epochs=args.epochs,
        batch_size=8,
        verbose=2,
    )

    probs = model.predict(x_test, verbose=0)
    y_true = np.argmax(y_test, axis=1)
    y_pred = np.argmax(probs, axis=1)
    report = classification_report(
        y_true,
        y_pred,
        labels=list(range(len(encoder.classes_))),
        target_names=encoder.classes_,
        zero_division=0,
    )
    matrix = confusion_matrix(y_true, y_pred, labels=list(range(len(encoder.classes_))))

    output_dir = Path(args.output_dir) if args.output_dir else Path("model_exports") / (
        "body_retrain_" + datetime.now().strftime("%Y%m%d_%H%M%S")
    )
    output_dir.mkdir(parents=True, exist_ok=True)

    model.save(output_dir / "body_model.keras")
    converter = tf.lite.TFLiteConverter.from_keras_model(model)
    converter.target_spec.supported_ops = [
        tf.lite.OpsSet.TFLITE_BUILTINS,
        tf.lite.OpsSet.SELECT_TF_OPS,
    ]
    converter._experimental_lower_tensor_list_ops = False
    (output_dir / "body_model.tflite").write_bytes(converter.convert())
    (output_dir / "body_labels.txt").write_text(
        "\n".join(encoder.classes_) + "\n",
        encoding="utf-8",
    )
    (output_dir / "body_report.txt").write_text(report, encoding="utf-8")
    write_confusion(output_dir, encoder.classes_, matrix)

    lines = [
        "Treino corpo VisuAll",
        f"Entrada: {training_dir}",
        f"Saida: {output_dir}",
        "",
        "Amostras:",
    ]
    lines.extend(f"- {label}: {count}" for label, count in sorted(counts.items()))
    lines.append("")
    lines.append(report)
    (output_dir / "body_training_summary.txt").write_text(
        "\n".join(lines),
        encoding="utf-8",
    )
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
