import argparse
import json
import shutil
from pathlib import Path

import h5py
import numpy as np
import tensorflow as tf


def remove_legacy_keys(value):
    if isinstance(value, dict):
        value.pop("time_major", None)
        for child in value.values():
            remove_legacy_keys(child)
    elif isinstance(value, list):
        for child in value:
            remove_legacy_keys(child)


def patch_legacy_h5(source: Path, target: Path) -> None:
    shutil.copy2(source, target)
    with h5py.File(target, "r+") as h5:
        for attr_name in ("model_config", "training_config"):
            raw = h5.attrs.get(attr_name)
            if raw is None:
                continue
            if isinstance(raw, bytes):
                raw = raw.decode("utf-8")
            config = json.loads(raw)
            remove_legacy_keys(config)
            h5.attrs[attr_name] = json.dumps(config).encode("utf-8")


def convert_model(h5_path: Path, labels_path: Path, out_model: Path, out_labels: Path) -> None:
    temp_h5 = out_model.with_suffix(".patched.h5")
    patch_legacy_h5(h5_path, temp_h5)

    model = tf.keras.models.load_model(temp_h5, compile=False)
    print(f"input_shape={model.input_shape}")
    print(f"output_shape={model.output_shape}")

    converter = tf.lite.TFLiteConverter.from_keras_model(model)
    try:
        tflite = converter.convert()
    except Exception as first_error:
        print(f"builtin_conversion_failed={first_error}")
        converter = tf.lite.TFLiteConverter.from_keras_model(model)
        converter.target_spec.supported_ops = [
            tf.lite.OpsSet.TFLITE_BUILTINS,
            tf.lite.OpsSet.SELECT_TF_OPS,
        ]
        converter._experimental_lower_tensor_list_ops = False
        tflite = converter.convert()

    out_model.write_bytes(tflite)

    labels = np.load(labels_path, allow_pickle=True).tolist()
    out_labels.write_text("\n".join(map(str, labels)) + "\n", encoding="utf-8")

    try:
        interpreter = tf.lite.Interpreter(model_content=tflite)
        interpreter.allocate_tensors()
        print(f"tflite_input={interpreter.get_input_details()}")
        print(f"tflite_output={interpreter.get_output_details()}")
    except RuntimeError as error:
        print(f"tflite_local_validation_skipped={error}")
        print("android_dependency_required=tensorflow-lite-select-tf-ops")
    print(f"labels={labels}")

    try:
        temp_h5.unlink()
    except OSError:
        pass


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--h5", required=True)
    parser.add_argument("--labels", required=True)
    parser.add_argument("--out-model", required=True)
    parser.add_argument("--out-labels", required=True)
    args = parser.parse_args()

    convert_model(
        Path(args.h5),
        Path(args.labels),
        Path(args.out_model),
        Path(args.out_labels),
    )


if __name__ == "__main__":
    main()
