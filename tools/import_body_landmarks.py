import argparse
import csv
import os
import time
from datetime import datetime
from pathlib import Path


os.environ.setdefault(
    "MPLCONFIGDIR",
    str(Path(__file__).resolve().parent / "drive_env" / "matplotlib_cache"),
)

VIDEO_EXTS = {".mp4", ".mov", ".avi", ".mkv"}
BODY_FILE = "visuall_libras_body_dataset.csv"
POSE_POINTS = 33
HAND_POINTS = 21
TOTAL_POINTS = POSE_POINTS + HAND_POINTS * 2
FRAME_FEATURES = TOTAL_POINTS * 3
WINDOW = 30
FEATURES = FRAME_FEATURES * WINDOW
HAND_MODEL = Path(__file__).resolve().parents[1] / "app" / "src" / "main" / "assets" / "hand_landmarker.task"
POSE_MODEL = Path(__file__).resolve().parents[1] / "app" / "src" / "main" / "assets" / "pose_landmarker_lite.task"


def require_libs():
    try:
        import cv2
        from mediapipe.tasks.python.core import base_options as base_options_module
        from mediapipe.tasks.python.vision import hand_landmarker, pose_landmarker
        from mediapipe.tasks.python.vision.core import image as image_module
        from mediapipe.tasks.python.vision.core import vision_task_running_mode as running_mode_module
    except Exception as exc:
        raise SystemExit(
            "Dependencias nao encontradas. Use tools/drive_env com opencv-python e mediapipe.\n"
            f"Erro original: {exc}"
        )
    return cv2, {
        "base": base_options_module,
        "hand": hand_landmarker,
        "pose": pose_landmarker,
        "image": image_module,
        "mode": running_mode_module,
    }


class BodyLandmarkers:
    def __init__(self, media):
        if not HAND_MODEL.exists() or not POSE_MODEL.exists():
            raise SystemExit("Modelos MediaPipe de mao/corpo nao encontrados em app/src/main/assets.")
        base = media["base"].BaseOptions
        image_mode = media["mode"].VisionTaskRunningMode.IMAGE
        hand_options = media["hand"].HandLandmarkerOptions(
            base_options=base(model_asset_path=str(HAND_MODEL)),
            running_mode=image_mode,
            num_hands=2,
            min_hand_detection_confidence=0.35,
            min_hand_presence_confidence=0.35,
            min_tracking_confidence=0.35,
        )
        pose_options = media["pose"].PoseLandmarkerOptions(
            base_options=base(model_asset_path=str(POSE_MODEL)),
            running_mode=image_mode,
            num_poses=1,
            min_pose_detection_confidence=0.35,
            min_pose_presence_confidence=0.35,
            min_tracking_confidence=0.35,
        )
        self.image_module = media["image"]
        self.hand = media["hand"].HandLandmarker.create_from_options(hand_options)
        self.pose = media["pose"].PoseLandmarker.create_from_options(pose_options)

    def close(self):
        self.hand.close()
        self.pose.close()

    def detect(self, image_rgb):
        mp_image = self.image_module.Image(
            image_format=self.image_module.ImageFormat.SRGB,
            data=image_rgb.copy(),
        )
        return self.hand.detect(mp_image), self.pose.detect(mp_image)


def write_point(frame, point_index, x, y, z):
    base = point_index * 3
    frame[base] = x
    frame[base + 1] = y
    frame[base + 2] = z


def frame_from_results(hand_result, pose_result):
    frame = [0.0] * FRAME_FEATURES
    has_pose = bool(pose_result.pose_landmarks)
    has_hand = bool(hand_result.hand_landmarks)

    if has_pose:
        for index, lm in enumerate(pose_result.pose_landmarks[0][:POSE_POINTS]):
            write_point(frame, index, float(lm.x), float(lm.y), float(lm.z))

    for hand_index, landmarks in enumerate(hand_result.hand_landmarks):
        handedness = ""
        if hand_index < len(hand_result.handedness) and hand_result.handedness[hand_index]:
            handedness = hand_result.handedness[hand_index][0].category_name or ""
        if handedness.lower() == "left":
            offset = POSE_POINTS
        elif handedness.lower() == "right":
            offset = POSE_POINTS + HAND_POINTS
        else:
            avg_x = sum(float(lm.x) for lm in landmarks) / max(len(landmarks), 1)
            offset = POSE_POINTS if avg_x < 0.5 else POSE_POINTS + HAND_POINTS
        for index, lm in enumerate(landmarks[:HAND_POINTS]):
            write_point(frame, offset + index, float(lm.x), float(lm.y), float(lm.z))

    return normalize_body_frame(frame), has_pose, has_hand


def normalize_body_frame(frame):
    normalized = frame[:]
    left = 11 * 3
    right = 12 * 3
    cx = (frame[left] + frame[right]) / 2.0
    cy = (frame[left + 1] + frame[right + 1]) / 2.0
    dx = frame[left] - frame[right]
    dy = frame[left + 1] - frame[right + 1]
    scale = (dx * dx + dy * dy) ** 0.5
    if scale < 0.0001:
        scale = 1.0
    for point in range(TOTAL_POINTS):
        base = point * 3
        normalized[base] = (normalized[base] - cx) / scale
        normalized[base + 1] = (normalized[base + 1] - cy) / scale
    return normalized


def sample_indices(total_frames):
    if total_frames <= 0:
        return []
    return [
        int(round(i * (total_frames - 1) / max(WINDOW - 1, 1)))
        for i in range(WINDOW)
    ]


def process_video(path: Path, cv2, detectors: BodyLandmarkers):
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        return None, "video nao abriu"
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    wanted = set(sample_indices(total))
    frames = []
    pose_ok = 0
    hand_ok = 0
    index = 0

    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if index in wanted:
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            hand_result, pose_result = detectors.detect(rgb)
            features, has_pose, has_hand = frame_from_results(hand_result, pose_result)
            frames.append(features)
            pose_ok += 1 if has_pose else 0
            hand_ok += 1 if has_hand else 0
        index += 1

    cap.release()
    if len(frames) != WINDOW:
        return None, f"frames insuficientes: {len(frames)}/{WINDOW}"
    if pose_ok < WINDOW // 2 or hand_ok < WINDOW // 3:
        return None, f"pose/mao insuficiente: pose={pose_ok}, mao={hand_ok}"
    return [value for frame in frames for value in frame], ""


def iter_videos(root: Path):
    for label_dir in sorted(path for path in root.iterdir() if path.is_dir()):
        label = label_dir.name.strip().upper()
        if not label:
            continue
        for path in sorted(label_dir.iterdir()):
            if path.is_file() and path.suffix.lower() in VIDEO_EXTS:
                yield label, path


def write_header(path: Path):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["timestamp", "label", "source"] + [f"f{i}" for i in range(FEATURES)])


def append_row(path: Path, label: str, source: str, features: list[float], index: int):
    with path.open("a", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow([int(time.time() * 1000) + index, label, source] + features)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("video_root", help="Pasta com subpastas por label, ex.: SURDO/*.mp4")
    parser.add_argument("--output-dir", default="")
    args = parser.parse_args()

    root = Path(args.video_root)
    if not root.exists():
        raise SystemExit(f"Pasta nao encontrada: {root}")
    output_dir = Path(args.output_dir) if args.output_dir else Path("training_exports") / (
        "visuall_body_training_" + datetime.now().strftime("%Y%m%d_%H%M%S")
    )
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / BODY_FILE
    write_header(output_path)

    cv2, media = require_libs()
    detectors = BodyLandmarkers(media)
    ok = 0
    fail = 0
    counts = {}
    failures = []
    try:
        for label, path in iter_videos(root):
            features, reason = process_video(path, cv2, detectors)
            if features and len(features) == FEATURES:
                append_row(output_path, label, "video_body", features, ok)
                counts[label] = counts.get(label, 0) + 1
                ok += 1
            else:
                fail += 1
                failures.append(f"- {label}/{path.name}: {reason}")
    finally:
        detectors.close()

    lines = [
        "Importacao corpo VisuAll",
        f"Entrada: {root}",
        f"Saida: {output_dir}",
        f"OK: {ok}",
        f"Falhas: {fail}",
        "",
        "Por label:",
    ]
    lines.extend(f"- {label}: {count}" for label, count in sorted(counts.items()))
    if failures:
        lines.append("")
        lines.append("Falhas:")
        lines.extend(failures[:50])
    report = "\n".join(lines)
    (output_dir / "body_import_report.txt").write_text(report + "\n", encoding="utf-8")
    print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
