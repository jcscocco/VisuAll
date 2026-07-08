import argparse
import csv
import os
import time
from datetime import datetime
from pathlib import Path


STATIC_LABELS = list("ABCDEFGILMNOPQRSTUVWY")
DYNAMIC_LABELS = list("HJKXZ")
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
VIDEO_EXTS = {".mp4", ".mov", ".avi", ".mkv"}
STATIC_FILE = "visuall_libras_phone_dataset.csv"
DYNAMIC_FILE = "visuall_libras_dynamic_phone_dataset.csv"
FEATURES_STATIC = 42
WINDOW_DYNAMIC = 10
FEATURES_DYNAMIC = FEATURES_STATIC * WINDOW_DYNAMIC
DYNAMIC_WINDOWS_PER_VIDEO = 2
HAND_MODEL = Path(__file__).resolve().parents[1] / "app" / "src" / "main" / "assets" / "hand_landmarker.task"

os.environ.setdefault(
    "MPLCONFIGDIR",
    str(Path(__file__).resolve().parent / "drive_env" / "matplotlib_cache"),
)


def require_media_libs():
    try:
        import cv2
        from mediapipe.tasks.python.core import base_options as base_options_module
        from mediapipe.tasks.python.vision import hand_landmarker
        from mediapipe.tasks.python.vision.core import image as image_module
        from mediapipe.tasks.python.vision.core import vision_task_running_mode as running_mode_module
    except Exception as exc:
        raise SystemExit(
            "Dependencias de imagem nao encontradas. Use um Python com opencv-python e mediapipe.\n"
            f"Erro original: {exc}"
        )
    return cv2, {
        "base_options": base_options_module,
        "hand_landmarker": hand_landmarker,
        "image": image_module,
        "running_mode": running_mode_module,
    }


class HandDetector:
    def __init__(self, media):
        if not HAND_MODEL.exists():
            raise SystemExit(f"Modelo de mao nao encontrado: {HAND_MODEL}")
        base_options = media["base_options"].BaseOptions(model_asset_path=str(HAND_MODEL))
        options = media["hand_landmarker"].HandLandmarkerOptions(
            base_options=base_options,
            running_mode=media["running_mode"].VisionTaskRunningMode.IMAGE,
            num_hands=1,
            min_hand_detection_confidence=0.5,
            min_hand_presence_confidence=0.5,
            min_tracking_confidence=0.5,
        )
        self._image_module = media["image"]
        self._landmarker = media["hand_landmarker"].HandLandmarker.create_from_options(options)

    def close(self):
        self._landmarker.close()

    def detect_points(self, image_rgb):
        image_rgb = image_rgb.copy()
        mp_image = self._image_module.Image(
            image_format=self._image_module.ImageFormat.SRGB,
            data=image_rgb,
        )
        result = self._landmarker.detect(mp_image)
        if not result.hand_landmarks:
            return None
        return [(lm.x, lm.y) for lm in result.hand_landmarks[0]]


def normalize(points):
    if not points:
        return None
    base_x, base_y = points[0]
    values = []
    for x, y in points:
        values.append(x - base_x)
        values.append(y - base_y)
    max_value = max(abs(value) for value in values) if values else 1.0
    if max_value == 0:
        max_value = 1.0
    return [value / max_value for value in values]


def extract_hand_from_rgb(image_rgb, detector):
    points = detector.detect_points(image_rgb)
    if not points:
        return None
    return normalize(points)


def resolve_photos_root(root: Path) -> Path | None:
    for candidate in [root / "7_fotos", root / "fotos", root]:
        if (candidate / "train").exists() or (candidate / "test").exists():
            return candidate
    return None


def resolve_dynamic_root(root: Path) -> Path | None:
    for candidate in [root / "5_videos_dinamicas", root / "videos_dinamicas", root / "videos_lstm", root]:
        if any((candidate / letter).exists() for letter in DYNAMIC_LABELS):
            return candidate
    return None


def iter_images(photos_root: Path, letters: set[str]):
    for split in ["train", "test"]:
        split_root = photos_root / split
        if not split_root.exists():
            continue
        for letter in STATIC_LABELS:
            if letters and letter not in letters:
                continue
            letter_root = split_root / letter
            if not letter_root.exists():
                continue
            for path in sorted(letter_root.iterdir()):
                if path.is_file() and path.suffix.lower() in IMAGE_EXTS:
                    yield split, letter, path


def iter_videos(dynamic_root: Path, letters: set[str]):
    for letter in DYNAMIC_LABELS:
        if letters and letter not in letters:
            continue
        letter_root = dynamic_root / letter
        if not letter_root.exists():
            continue
        for path in sorted(letter_root.iterdir()):
            if path.is_file() and path.suffix.lower() in VIDEO_EXTS:
                yield letter, path


def write_header(path: Path, feature_count: int):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["timestamp", "label", "source"] + [f"f{i}" for i in range(feature_count)])


def append_row(path: Path, label: str, source: str, features: list[float], index: int):
    with path.open("a", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow([int(time.time() * 1000) + index, label, source] + features)


def process_static(root: Path, output_dir: Path, letters: set[str], limit_per_letter: int, cv2, media):
    photos_root = resolve_photos_root(root)
    if not photos_root:
        return {"ok": 0, "fail": 0, "message": "pasta de fotos nao encontrada"}

    output_path = output_dir / STATIC_FILE
    write_header(output_path, FEATURES_STATIC)
    counts = {letter: 0 for letter in STATIC_LABELS}
    ok = 0
    fail = 0

    detector = HandDetector(media)
    try:
        for split, letter, image_path in iter_images(photos_root, letters):
            if limit_per_letter and counts[letter] >= limit_per_letter:
                continue
            image = cv2.imread(str(image_path))
            if image is None:
                fail += 1
                continue
            image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            features = extract_hand_from_rgb(image_rgb, detector)
            if features and len(features) == FEATURES_STATIC:
                append_row(output_path, letter, f"drive_{split}", features, ok)
                counts[letter] += 1
                ok += 1
            else:
                fail += 1
    finally:
        detector.close()

    return {"ok": ok, "fail": fail, "counts": counts, "path": str(output_path)}


def _sample_indices(total_frames: int, start_ratio: float, end_ratio: float) -> list[int]:
    start = int(round((total_frames - 1) * start_ratio))
    end = int(round((total_frames - 1) * end_ratio))
    if end <= start:
        end = total_frames - 1
    return [
        int(round(start + i * (end - start) / max(WINDOW_DYNAMIC - 1, 1)))
        for i in range(WINDOW_DYNAMIC)
    ]


def _flatten_dynamic_sequence(sequence: list[list[float]]) -> list[float] | None:
    if len(sequence) != WINDOW_DYNAMIC:
        return None
    if all(all(value == 0.0 for value in frame) for frame in sequence):
        return None
    return [value for frame in sequence for value in frame]


def sample_video_features(video_path: Path, cv2, detector):
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        return []

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if total_frames <= 0:
        cap.release()
        return []

    windows = [
        (0.00, 1.00),
        (0.00, 0.86),
        (0.07, 0.93),
        (0.14, 1.00),
        (0.10, 0.82),
    ][:DYNAMIC_WINDOWS_PER_VIDEO]
    wanted_by_frame: dict[int, list[int]] = {}
    sequences = [[] for _ in windows]
    for window_index, (start_ratio, end_ratio) in enumerate(windows):
        for frame in _sample_indices(total_frames, start_ratio, end_ratio):
            wanted_by_frame.setdefault(frame, []).append(window_index)

    last_valid = None
    for frame_index in sorted(wanted_by_frame):
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_index)
        ok, frame = cap.read()
        if ok:
            image_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            features = extract_hand_from_rgb(image_rgb, detector)
            if features:
                last_valid = features
                sample = features
            elif last_valid:
                sample = last_valid
            else:
                sample = [0.0] * FEATURES_STATIC
        elif last_valid:
            sample = last_valid
        else:
            sample = [0.0] * FEATURES_STATIC

        for window_index in wanted_by_frame[frame_index]:
            sequences[window_index].append(sample)

    cap.release()
    return [
        features
        for sequence in sequences
        if (features := _flatten_dynamic_sequence(sequence)) is not None
    ]


def process_dynamic(root: Path, output_dir: Path, letters: set[str], limit_per_letter: int, cv2, media):
    dynamic_root = resolve_dynamic_root(root)
    if not dynamic_root:
        return {"ok": 0, "fail": 0, "message": "pasta de videos dinamicos nao encontrada"}

    output_path = output_dir / DYNAMIC_FILE
    write_header(output_path, FEATURES_DYNAMIC)
    counts = {letter: 0 for letter in DYNAMIC_LABELS}
    ok = 0
    fail = 0

    detector = HandDetector(media)
    try:
        for letter, video_path in iter_videos(dynamic_root, letters):
            if limit_per_letter and counts[letter] >= limit_per_letter:
                continue
            samples = sample_video_features(video_path, cv2, detector)
            if samples:
                if limit_per_letter:
                    remaining = limit_per_letter - counts[letter]
                    samples = samples[:max(remaining, 0)]
                for features in samples:
                    append_row(output_path, letter, "drive_dynamic", features, ok)
                    counts[letter] += 1
                    ok += 1
                if not samples:
                    fail += 1
            else:
                fail += 1
            if limit_per_letter and counts[letter] >= limit_per_letter:
                continue
    finally:
        detector.close()

    return {"ok": ok, "fail": fail, "counts": counts, "path": str(output_path)}


def parse_letters(value: str) -> set[str]:
    if not value:
        return set()
    return {part.strip().upper() for part in value.split(",") if part.strip()}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("drive_root", help="Pasta local baixada do Google Drive.")
    parser.add_argument("--output-dir", default="")
    parser.add_argument("--letters", default="", help="Opcional: E,I,U,J,X")
    parser.add_argument("--limit-per-letter", type=int, default=0)
    parser.add_argument("--static-only", action="store_true")
    parser.add_argument("--dynamic-only", action="store_true")
    args = parser.parse_args()

    root = Path(args.drive_root)
    if not root.exists():
        raise SystemExit(f"Pasta nao encontrada: {root}")

    output_dir = Path(args.output_dir) if args.output_dir else Path("training_exports") / (
        "visuall_training_drive_" + datetime.now().strftime("%Y%m%d_%H%M%S")
    )
    output_dir.mkdir(parents=True, exist_ok=True)
    cv2, media = require_media_libs()
    letters = parse_letters(args.letters)

    lines = ["Importacao Drive VisuAll", f"Entrada: {root}", f"Saida: {output_dir}", ""]
    if not args.dynamic_only:
        static_result = process_static(root, output_dir, letters, args.limit_per_letter, cv2, media)
        lines.append(f"Estatico: {static_result['ok']} ok | {static_result['fail']} falhas")
        if "counts" in static_result:
            lines.append("Estatico por letra: " + " ".join(
                f"{letter}:{count}" for letter, count in static_result["counts"].items() if count
            ))
    if not args.static_only:
        dynamic_result = process_dynamic(root, output_dir, letters, args.limit_per_letter, cv2, media)
        lines.append(f"Dinamico: {dynamic_result['ok']} ok | {dynamic_result['fail']} falhas")
        if "counts" in dynamic_result:
            lines.append("Dinamico por letra: " + " ".join(
                f"{letter}:{count}" for letter, count in dynamic_result["counts"].items() if count
            ))

    report = "\n".join(lines)
    (output_dir / "drive_import_report.txt").write_text(report + "\n", encoding="utf-8")
    print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
