from __future__ import annotations

import math
import os
import random
import warnings
from pathlib import Path

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")
os.environ.setdefault("GLOG_minloglevel", "2")
warnings.filterwarnings("ignore", message="SymbolDatabase.GetPrototype() is deprecated.*")
warnings.filterwarnings("ignore", category=UserWarning, module="google.protobuf.symbol_database")

import cv2
import mediapipe as mp
import numpy as np


BACKEND_DIR = Path(__file__).resolve().parent
MODELS_DIR = BACKEND_DIR / "models"
DATASET_DIR = BACKEND_DIR / "dataset"
RAW_DATASET_DIR = DATASET_DIR / "raw"
PROCESSED_DATASET_DIR = DATASET_DIR / "processed"
LOCAL_VIDEO_DIR = BACKEND_DIR / "data"

TYPE_MODEL_PATH = MODELS_DIR / "type_model.pkl"
QUALITY_MODEL_PATH = MODELS_DIR / "quality_model.pkl"
MODEL_PATH = TYPE_MODEL_PATH
MODEL_METRICS_PATH = MODELS_DIR / "model_metrics.json"
QUALITY_MODEL_METRICS_PATH = MODELS_DIR / "quality_model_metrics.json"
DATASET_LABEL_CSV = DATASET_DIR / "dataset_label.csv"
DATASET_QUALITY_CSV = DATASET_DIR / "dataset_quality.csv"
TRAIN_FEATURES_CSV = PROCESSED_DATASET_DIR / "train_features.csv"
TEST_FEATURES_CSV = PROCESSED_DATASET_DIR / "test_features.csv"
TRAIN_QUALITY_FEATURES_CSV = PROCESSED_DATASET_DIR / "train_quality_features.csv"
TEST_QUALITY_FEATURES_CSV = PROCESSED_DATASET_DIR / "test_quality_features.csv"
CLASS_DISTRIBUTION_CSV = DATASET_DIR / "class_distribution.csv"
QUALITY_DISTRIBUTION_CSV = DATASET_DIR / "quality_distribution.csv"

TARGET_LABELS = ("pull-up", "push-up", "squat")
QUALITY_LABELS = ("good", "bad")
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
VIDEO_EXTENSIONS = {".mp4", ".avi", ".mov", ".mkv", ".webm"}
POSE = mp.solutions.pose

RAW_DATASET_DIR.mkdir(parents=True, exist_ok=True)
PROCESSED_DATASET_DIR.mkdir(parents=True, exist_ok=True)
MODELS_DIR.mkdir(parents=True, exist_ok=True)
LOCAL_VIDEO_DIR.mkdir(parents=True, exist_ok=True)

ANGLE_FEATURES = [
    "angle_left_elbow",
    "angle_right_elbow",
    "angle_left_knee",
    "angle_right_knee",
    "angle_left_hip",
    "angle_right_hip",
]
QUALITY_FEATURES = [
    "knee_offset",
    "torso_drop",
    "hip_depth",
]
LANDMARK_NAME_CACHE = [item.name for item in POSE.PoseLandmark]
LANDMARK_FEATURE_INDEX = {name: index * 2 for index, name in enumerate(LANDMARK_NAME_CACHE)}


def normalize_label(value: str) -> str | None:
    text = value.lower().replace("_", "-").replace(" ", "-")
    alias_map = {
        "pullup": "pull-up",
        "pull-ups": "pull-up",
        "pull-up": "pull-up",
        "pullups": "pull-up",
        "pushup": "push-up",
        "push-up": "push-up",
        "pushups": "push-up",
        "push-ups": "push-up",
        "squat": "squat",
        "squats": "squat",
    }
    for alias, label in alias_map.items():
        if alias in text:
            return label
    return None


def is_media_file(path: Path) -> bool:
    return path.suffix.lower() in IMAGE_EXTENSIONS | VIDEO_EXTENSIONS


def create_pose_estimator():
    return POSE.Pose(
        static_image_mode=False,
        model_complexity=0,
        enable_segmentation=False,
        min_detection_confidence=0.5,
        min_tracking_confidence=0.5,
    )


def calculate_angle(point_a: np.ndarray, point_b: np.ndarray, point_c: np.ndarray) -> float:
    radians = math.atan2(point_c[1] - point_b[1], point_c[0] - point_b[0]) - math.atan2(
        point_a[1] - point_b[1], point_a[0] - point_b[0]
    )
    angle = abs(radians * 180.0 / math.pi)
    if angle > 180.0:
        angle = 360.0 - angle
    return float(angle)


def _landmark_names() -> list[str]:
    return LANDMARK_NAME_CACHE


def point_from_row(row: dict[str, float], landmark_name: str) -> np.ndarray:
    start_index = LANDMARK_FEATURE_INDEX[landmark_name]
    return np.array([float(row[f"f_{start_index:02d}"]), float(row[f"f_{start_index + 1:02d}"])], dtype=np.float32)


def infer_action_heuristic(row: dict[str, float] | None) -> dict[str, float | str] | None:
    if not row:
        return None

    left_shoulder = point_from_row(row, "LEFT_SHOULDER")
    right_shoulder = point_from_row(row, "RIGHT_SHOULDER")
    left_hip = point_from_row(row, "LEFT_HIP")
    right_hip = point_from_row(row, "RIGHT_HIP")
    left_wrist = point_from_row(row, "LEFT_WRIST")
    right_wrist = point_from_row(row, "RIGHT_WRIST")

    shoulder_center = (left_shoulder + right_shoulder) / 2
    hip_center = (left_hip + right_hip) / 2
    wrist_center = (left_wrist + right_wrist) / 2

    torso_vertical = abs(float(shoulder_center[1] - hip_center[1]))
    torso_horizontal = abs(float(shoulder_center[0] - hip_center[0]))
    torso_tilt_ratio = torso_vertical / max(torso_horizontal, 1e-5)
    hip_depth = float(row.get("hip_depth", 0.0))
    elbow_angle = float((row["angle_left_elbow"] + row["angle_right_elbow"]) / 2)
    knee_angle = float((row["angle_left_knee"] + row["angle_right_knee"]) / 2)
    wrist_above_shoulder = float(wrist_center[1]) < float(shoulder_center[1]) - 0.08

    if torso_tilt_ratio < 1.25 and hip_depth < 0.4:
        return {"label": "push-up", "confidence": 0.93, "reason": "horizontal_body"}

    if wrist_above_shoulder and torso_tilt_ratio > 1.6 and elbow_angle < 135:
        return {"label": "pull-up", "confidence": 0.9, "reason": "hands_above_shoulders"}

    if torso_tilt_ratio > 1.8 and hip_depth > 0.42 and knee_angle < 140:
        return {"label": "squat", "confidence": 0.88, "reason": "vertical_body_knee_bend"}

    return None


def action_feature_columns() -> list[str]:
    base = [f"f_{index:02d}" for index in range(66)]
    return base + ANGLE_FEATURES


def quality_feature_columns() -> list[str]:
    return action_feature_columns() + QUALITY_FEATURES


def feature_columns() -> list[str]:
    return action_feature_columns()


def _base_pose_coordinates() -> dict[str, tuple[float, float]]:
    return {
        "NOSE": (0.0, -1.35),
        "LEFT_EYE_INNER": (-0.06, -1.43),
        "LEFT_EYE": (-0.11, -1.42),
        "LEFT_EYE_OUTER": (-0.16, -1.40),
        "RIGHT_EYE_INNER": (0.06, -1.43),
        "RIGHT_EYE": (0.11, -1.42),
        "RIGHT_EYE_OUTER": (0.16, -1.40),
        "LEFT_EAR": (-0.24, -1.30),
        "RIGHT_EAR": (0.24, -1.30),
        "MOUTH_LEFT": (-0.07, -1.18),
        "MOUTH_RIGHT": (0.07, -1.18),
        "LEFT_SHOULDER": (-0.36, -0.82),
        "RIGHT_SHOULDER": (0.36, -0.82),
        "LEFT_ELBOW": (-0.56, -0.32),
        "RIGHT_ELBOW": (0.56, -0.32),
        "LEFT_WRIST": (-0.60, 0.10),
        "RIGHT_WRIST": (0.60, 0.10),
        "LEFT_PINKY": (-0.65, 0.16),
        "RIGHT_PINKY": (0.65, 0.16),
        "LEFT_INDEX": (-0.62, 0.19),
        "RIGHT_INDEX": (0.62, 0.19),
        "LEFT_THUMB": (-0.56, 0.14),
        "RIGHT_THUMB": (0.56, 0.14),
        "LEFT_HIP": (-0.24, 0.0),
        "RIGHT_HIP": (0.24, 0.0),
        "LEFT_KNEE": (-0.24, 0.82),
        "RIGHT_KNEE": (0.24, 0.82),
        "LEFT_ANKLE": (-0.24, 1.55),
        "RIGHT_ANKLE": (0.24, 1.55),
        "LEFT_HEEL": (-0.28, 1.64),
        "RIGHT_HEEL": (0.28, 1.64),
        "LEFT_FOOT_INDEX": (-0.16, 1.68),
        "RIGHT_FOOT_INDEX": (0.16, 1.68),
    }


def canonical_pose_coordinates(label: str, quality: str = "good") -> dict[str, tuple[float, float]]:
    coords = _base_pose_coordinates()
    if label == "squat":
        coords.update(
            {
                "LEFT_ELBOW": (-0.60, -0.18),
                "RIGHT_ELBOW": (0.60, -0.18),
                "LEFT_WRIST": (-0.50, 0.15),
                "RIGHT_WRIST": (0.50, 0.15),
                "LEFT_HIP": (-0.22, -0.05),
                "RIGHT_HIP": (0.22, -0.05),
                "LEFT_KNEE": (-0.52, 0.55),
                "RIGHT_KNEE": (0.52, 0.55),
                "LEFT_ANKLE": (-0.55, 1.28),
                "RIGHT_ANKLE": (0.55, 1.28),
                "LEFT_HEEL": (-0.62, 1.38),
                "RIGHT_HEEL": (0.62, 1.38),
                "LEFT_FOOT_INDEX": (-0.42, 1.42),
                "RIGHT_FOOT_INDEX": (0.42, 1.42),
            }
        )
        if quality == "bad":
            coords.update(
                {
                    "LEFT_HIP": (-0.14, -0.02),
                    "RIGHT_HIP": (0.14, -0.02),
                    "LEFT_KNEE": (-0.12, 0.48),
                    "RIGHT_KNEE": (0.12, 0.48),
                    "LEFT_ANKLE": (-0.58, 1.30),
                    "RIGHT_ANKLE": (0.58, 1.30),
                    "LEFT_HEEL": (-0.64, 1.40),
                    "RIGHT_HEEL": (0.64, 1.40),
                    "LEFT_FOOT_INDEX": (-0.44, 1.44),
                    "RIGHT_FOOT_INDEX": (0.44, 1.44),
                    "LEFT_SHOULDER": (-0.34, -0.44),
                    "RIGHT_SHOULDER": (0.34, -0.44),
                }
            )
    elif label == "push-up":
        coords.update(
            {
                "NOSE": (0.72, -0.12),
                "LEFT_EYE_INNER": (0.77, -0.16),
                "LEFT_EYE": (0.80, -0.17),
                "LEFT_EYE_OUTER": (0.83, -0.16),
                "RIGHT_EYE_INNER": (0.73, -0.14),
                "RIGHT_EYE": (0.75, -0.15),
                "RIGHT_EYE_OUTER": (0.77, -0.15),
                "LEFT_EAR": (0.62, -0.11),
                "RIGHT_EAR": (0.64, -0.10),
                "LEFT_SHOULDER": (0.38, -0.12),
                "RIGHT_SHOULDER": (0.18, -0.10),
                "LEFT_ELBOW": (0.55, 0.08),
                "RIGHT_ELBOW": (0.30, 0.05),
                "LEFT_WRIST": (0.78, 0.34),
                "RIGHT_WRIST": (0.48, 0.28),
                "LEFT_HIP": (-0.08, 0.0),
                "RIGHT_HIP": (0.12, 0.0),
                "LEFT_KNEE": (-0.72, 0.06),
                "RIGHT_KNEE": (-0.48, 0.05),
                "LEFT_ANKLE": (-1.28, 0.10),
                "RIGHT_ANKLE": (-1.04, 0.08),
                "LEFT_HEEL": (-1.34, 0.14),
                "RIGHT_HEEL": (-1.10, 0.12),
                "LEFT_FOOT_INDEX": (-1.22, 0.18),
                "RIGHT_FOOT_INDEX": (-1.00, 0.16),
            }
        )
        if quality == "bad":
            coords.update(
                {
                    "LEFT_SHOULDER": (0.36, -0.02),
                    "RIGHT_SHOULDER": (0.18, 0.00),
                    "LEFT_HIP": (-0.02, 0.18),
                    "RIGHT_HIP": (0.14, 0.16),
                    "LEFT_KNEE": (-0.64, 0.24),
                    "RIGHT_KNEE": (-0.42, 0.22),
                    "LEFT_ELBOW": (0.48, 0.18),
                    "RIGHT_ELBOW": (0.25, 0.14),
                }
            )
    elif label == "pull-up":
        coords.update(
            {
                "LEFT_SHOULDER": (-0.28, -0.72),
                "RIGHT_SHOULDER": (0.28, -0.72),
                "LEFT_ELBOW": (-0.20, -1.18),
                "RIGHT_ELBOW": (0.20, -1.18),
                "LEFT_WRIST": (-0.12, -1.70),
                "RIGHT_WRIST": (0.12, -1.70),
                "LEFT_PINKY": (-0.16, -1.78),
                "RIGHT_PINKY": (0.16, -1.78),
                "LEFT_INDEX": (-0.10, -1.82),
                "RIGHT_INDEX": (0.10, -1.82),
                "LEFT_THUMB": (-0.06, -1.74),
                "RIGHT_THUMB": (0.06, -1.74),
                "LEFT_HIP": (-0.18, 0.0),
                "RIGHT_HIP": (0.18, 0.0),
                "LEFT_KNEE": (-0.20, 0.70),
                "RIGHT_KNEE": (0.20, 0.70),
                "LEFT_ANKLE": (-0.10, 1.25),
                "RIGHT_ANKLE": (0.10, 1.25),
                "LEFT_HEEL": (-0.15, 1.34),
                "RIGHT_HEEL": (0.15, 1.34),
                "LEFT_FOOT_INDEX": (-0.06, 1.42),
                "RIGHT_FOOT_INDEX": (0.06, 1.42),
            }
        )
        if quality == "bad":
            coords.update(
                {
                    "LEFT_ELBOW": (-0.26, -0.92),
                    "RIGHT_ELBOW": (0.26, -0.92),
                    "LEFT_WRIST": (-0.14, -1.48),
                    "RIGHT_WRIST": (0.14, -1.48),
                    "LEFT_HIP": (-0.28, 0.10),
                    "RIGHT_HIP": (0.28, 0.10),
                    "LEFT_KNEE": (-0.32, 0.88),
                    "RIGHT_KNEE": (0.32, 0.88),
                }
            )
    return coords


def synthetic_pose_feature_row(label: str, seed: int | None = None, quality: str = "good") -> dict[str, float]:
    if seed is not None:
        np.random.seed(seed)
    coords = canonical_pose_coordinates(label, quality=quality)
    features = []
    points = {}
    for name in _landmark_names():
        x, y = coords.get(name, (0.0, 0.0))
        x += np.random.normal(0, 0.035)
        y += np.random.normal(0, 0.035)
        points[name] = np.array([x, y], dtype=np.float32)
        features.extend([x, y])

    row = {column: float(value) for column, value in zip([f"f_{i:02d}" for i in range(66)], features)}
    row.update(
        {
            "angle_left_elbow": calculate_angle(
                points["LEFT_SHOULDER"], points["LEFT_ELBOW"], points["LEFT_WRIST"]
            ),
            "angle_right_elbow": calculate_angle(
                points["RIGHT_SHOULDER"], points["RIGHT_ELBOW"], points["RIGHT_WRIST"]
            ),
            "angle_left_knee": calculate_angle(
                points["LEFT_HIP"], points["LEFT_KNEE"], points["LEFT_ANKLE"]
            ),
            "angle_right_knee": calculate_angle(
                points["RIGHT_HIP"], points["RIGHT_KNEE"], points["RIGHT_ANKLE"]
            ),
            "angle_left_hip": calculate_angle(
                points["LEFT_SHOULDER"], points["LEFT_HIP"], points["LEFT_KNEE"]
            ),
            "angle_right_hip": calculate_angle(
                points["RIGHT_SHOULDER"], points["RIGHT_HIP"], points["RIGHT_KNEE"]
            ),
        }
    )
    row.update(compute_quality_features_from_points(points))
    return row


def render_synthetic_pose_image(label: str, output_path: Path, seed: int, quality: str = "good") -> None:
    rng = random.Random(seed)
    canvas = np.full((720, 720, 3), 255, dtype=np.uint8)
    coords = canonical_pose_coordinates(label, quality=quality)
    points = {}
    for name, (x, y) in coords.items():
        px = int(360 + (x + rng.uniform(-0.04, 0.04)) * 180)
        py = int(160 + (y + rng.uniform(-0.04, 0.04)) * 220)
        points[name] = (px, py)

    connections = [
        ("LEFT_SHOULDER", "RIGHT_SHOULDER"),
        ("LEFT_SHOULDER", "LEFT_ELBOW"),
        ("LEFT_ELBOW", "LEFT_WRIST"),
        ("RIGHT_SHOULDER", "RIGHT_ELBOW"),
        ("RIGHT_ELBOW", "RIGHT_WRIST"),
        ("LEFT_SHOULDER", "LEFT_HIP"),
        ("RIGHT_SHOULDER", "RIGHT_HIP"),
        ("LEFT_HIP", "RIGHT_HIP"),
        ("LEFT_HIP", "LEFT_KNEE"),
        ("LEFT_KNEE", "LEFT_ANKLE"),
        ("RIGHT_HIP", "RIGHT_KNEE"),
        ("RIGHT_KNEE", "RIGHT_ANKLE"),
    ]
    for start, end in connections:
        cv2.line(canvas, points[start], points[end], (40, 60, 60), 14, cv2.LINE_AA)
    for point in points.values():
        cv2.circle(canvas, point, 11, (20, 120, 120), -1, cv2.LINE_AA)
    cv2.putText(
        canvas,
        f"{label.upper()}-{quality.upper()}",
        (28, 60),
        cv2.FONT_HERSHEY_SIMPLEX,
        1.2,
        (10, 80, 80),
        3,
        cv2.LINE_AA,
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(output_path), canvas)


def infer_label_from_path(path: Path) -> str | None:
    for chunk in [path.parent.name, path.stem, str(path.parent.parent)]:
        label = normalize_label(chunk)
        if label:
            return label
    return None


def average_visibility(landmarks) -> float:
    return float(np.mean([landmark.visibility for landmark in landmarks]))


def normalize_landmark_features(landmarks) -> dict[str, float] | None:
    visibility = average_visibility(landmarks)
    if visibility < 0.4:
        return None

    left_hip = landmarks[POSE.PoseLandmark.LEFT_HIP.value]
    right_hip = landmarks[POSE.PoseLandmark.RIGHT_HIP.value]
    left_shoulder = landmarks[POSE.PoseLandmark.LEFT_SHOULDER.value]
    right_shoulder = landmarks[POSE.PoseLandmark.RIGHT_SHOULDER.value]

    hip_center = np.array([(left_hip.x + right_hip.x) / 2, (left_hip.y + right_hip.y) / 2], dtype=np.float32)
    shoulder_center = np.array(
        [(left_shoulder.x + right_shoulder.x) / 2, (left_shoulder.y + right_shoulder.y) / 2],
        dtype=np.float32,
    )
    scale = float(np.linalg.norm(shoulder_center - hip_center))
    if scale < 1e-5:
        return None

    row = {}
    feature_index = 0
    points = {}
    for landmark_name in _landmark_names():
        landmark = landmarks[getattr(POSE.PoseLandmark, landmark_name).value]
        point = np.array([(landmark.x - hip_center[0]) / scale, (landmark.y - hip_center[1]) / scale], dtype=np.float32)
        points[landmark_name] = point
        row[f"f_{feature_index:02d}"] = float(point[0])
        row[f"f_{feature_index + 1:02d}"] = float(point[1])
        feature_index += 2

    row["angle_left_elbow"] = calculate_angle(
        points["LEFT_SHOULDER"], points["LEFT_ELBOW"], points["LEFT_WRIST"]
    )
    row["angle_right_elbow"] = calculate_angle(
        points["RIGHT_SHOULDER"], points["RIGHT_ELBOW"], points["RIGHT_WRIST"]
    )
    row["angle_left_knee"] = calculate_angle(points["LEFT_HIP"], points["LEFT_KNEE"], points["LEFT_ANKLE"])
    row["angle_right_knee"] = calculate_angle(points["RIGHT_HIP"], points["RIGHT_KNEE"], points["RIGHT_ANKLE"])
    row["angle_left_hip"] = calculate_angle(points["LEFT_SHOULDER"], points["LEFT_HIP"], points["LEFT_KNEE"])
    row["angle_right_hip"] = calculate_angle(points["RIGHT_SHOULDER"], points["RIGHT_HIP"], points["RIGHT_KNEE"])
    row.update(compute_quality_features_from_points(points))
    row["avg_visibility"] = visibility
    return row


def compute_quality_features_from_points(points: dict[str, np.ndarray]) -> dict[str, float]:
    left_knee = points["LEFT_KNEE"]
    right_knee = points["RIGHT_KNEE"]
    left_ankle = points["LEFT_ANKLE"]
    right_ankle = points["RIGHT_ANKLE"]
    left_shoulder = points["LEFT_SHOULDER"]
    right_shoulder = points["RIGHT_SHOULDER"]
    left_hip = points["LEFT_HIP"]
    right_hip = points["RIGHT_HIP"]

    knee_span = abs(left_knee[0] - right_knee[0])
    ankle_span = max(abs(left_ankle[0] - right_ankle[0]), 1e-5)
    knee_offset = float(max(0.0, 1.0 - knee_span / ankle_span))

    shoulder_center_y = float((left_shoulder[1] + right_shoulder[1]) / 2)
    hip_center_y = float((left_hip[1] + right_hip[1]) / 2)
    knee_center_y = float((left_knee[1] + right_knee[1]) / 2)

    torso_drop = float(abs(shoulder_center_y - hip_center_y))
    hip_depth = float(abs(hip_center_y - knee_center_y))
    return {
        "knee_offset": knee_offset,
        "torso_drop": torso_drop,
        "hip_depth": hip_depth,
    }


def sample_frames_from_media(path: Path, max_frames: int = 4) -> list[np.ndarray]:
    if path.suffix.lower() in IMAGE_EXTENSIONS:
        frame = cv2.imread(str(path))
        return [] if frame is None else [frame]

    capture = cv2.VideoCapture(str(path))
    if not capture.isOpened():
        return []
    total_frames = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
    if total_frames <= 0:
        total_frames = max_frames
    positions = sorted({int(index) for index in np.linspace(0, max(total_frames - 1, 0), num=max_frames)})
    frames = []
    for position in positions:
        capture.set(cv2.CAP_PROP_POS_FRAMES, position)
        ok, frame = capture.read()
        if ok and frame is not None:
            frames.append(frame)
    capture.release()
    return frames


def phase_metric_name(label: str) -> str:
    if label == "squat":
        return "knee"
    return "elbow"


def phase_metric_from_row(label: str, row: dict[str, float]) -> float:
    if label == "squat":
        return float((row["angle_left_knee"] + row["angle_right_knee"]) / 2)
    return float((row["angle_left_elbow"] + row["angle_right_elbow"]) / 2)
