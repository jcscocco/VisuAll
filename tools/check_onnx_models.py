import argparse
from pathlib import Path


EXPECTED = {
    "static_model.onnx": 42,
    "dynamic_model.onnx": 420,
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("model_dir")
    args = parser.parse_args()

    try:
        import onnx
    except Exception as exc:
        raise SystemExit(f"onnx nao instalado neste Python: {exc}")

    model_dir = Path(args.model_dir)
    if not model_dir.exists():
        raise SystemExit(f"Pasta nao encontrada: {model_dir}")

    ok = True
    lines = ["Verificacao ONNX VisuAll", f"Pasta: {model_dir}", ""]

    for filename, expected_features in EXPECTED.items():
        path = model_dir / filename
        if not path.exists():
            ok = False
            lines.append(f"{filename}: faltando")
            continue

        model = onnx.load(str(path))
        onnx.checker.check_model(model)

        inputs = [node.name for node in model.graph.input]
        outputs = [node.name for node in model.graph.output]
        input_ok = "landmarks_input" in inputs
        output_ok = "label" in outputs and "probabilities" in outputs

        if not input_ok or not output_ok:
            ok = False

        status = "OK" if input_ok and output_ok else "REVISAR"
        lines.append(
            f"{filename}: {status} | features esperadas: {expected_features} | "
            f"entradas: {', '.join(inputs)} | saidas: {', '.join(outputs)}"
        )

    output = "\n".join(lines)
    print(output)
    (model_dir / "onnx_check.txt").write_text(output + "\n", encoding="utf-8")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
