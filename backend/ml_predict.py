from __future__ import annotations

from collections import Counter, deque
from pathlib import Path
import sys
import time

import cv2
import joblib
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from backend.ml_utils import (
    MODEL_PATH,
    QUALITY_MODEL_PATH,
    create_pose_estimator,
    infer_action_heuristic,
    normalize_landmark_features,
    phase_metric_from_row,
)
from backend.score_calc import calculate_quality_score
from backend.video_renderer import AnnotatedVideoWriter, default_annotated_path


class FrameActionPredictor:
    def __init__(self, model_path: Path | None = None) -> None:
        bundle = joblib.load(model_path or MODEL_PATH)
        self.pipeline = bundle["pipeline"]
        self.feature_columns = bundle["feature_columns"]
        self.best_accuracy = float(bundle["best_accuracy"])
        self.model_name = bundle["model_name"]
        self.phase_profiles = bundle["phase_profiles"]

    def predict_observation(self, row: dict[str, float] | None) -> dict:
        if row is None:
            return {
                "label": "unknown",
                "confidence": 0.0,
                "accuracy": self.best_accuracy,
                "model_name": self.model_name,
                "phase_metric": None,
            }

        feature_vector = pd.DataFrame([[row[column] for column in self.feature_columns]], columns=self.feature_columns)
        probabilities = self.pipeline.predict_proba(feature_vector)[0]
        classes = list(self.pipeline.classes_)
        top_index = int(probabilities.argmax())
        label = classes[top_index]
        confidence = float(probabilities[top_index])
        heuristic = infer_action_heuristic(row)
        if heuristic:
            heuristic_label = str(heuristic["label"])
            heuristic_confidence = float(heuristic["confidence"])
            if heuristic_label != label and confidence < 0.95:
                label = heuristic_label
                confidence = max(confidence, heuristic_confidence)
        return {
            "label": label,
            "confidence": confidence,
            "accuracy": self.best_accuracy,
            "model_name": self.model_name,
            "phase_metric": phase_metric_from_row(label, row),
        }


class FrameQualityPredictor:
    def __init__(self, model_path: Path | None = None) -> None:
        bundle = joblib.load(model_path or QUALITY_MODEL_PATH)
        self.pipeline = bundle["pipeline"]
        self.feature_columns = bundle["feature_columns"]
        self.best_accuracy = float(bundle["best_accuracy"])
        self.model_name = bundle["model_name"]

    def predict_quality(self, row: dict[str, float] | None) -> dict:
        if row is None:
            return {
                "label": "bad",
                "good_confidence": 0.0,
                "bad_confidence": 1.0,
                "accuracy": self.best_accuracy,
                "model_name": self.model_name,
            }

        feature_vector = pd.DataFrame([[row[column] for column in self.feature_columns]], columns=self.feature_columns)
        probabilities = self.pipeline.predict_proba(feature_vector)[0]
        classes = list(self.pipeline.classes_)
        probability_map = {label: float(probabilities[index]) for index, label in enumerate(classes)}
        label = classes[int(probabilities.argmax())]
        return {
            "label": label,
            "good_confidence": float(probability_map.get("good", 0.0)),
            "bad_confidence": float(probability_map.get("bad", 0.0)),
            "accuracy": self.best_accuracy,
            "model_name": self.model_name,
        }


class SlidingWindowCounter:
    def __init__(self, phase_profiles: dict, window_size: int = 12, majority_ratio: float = 0.7) -> None:
        self.phase_profiles = phase_profiles
        self.window_size = window_size
        self.majority_ratio = majority_ratio
        self.labels = deque(maxlen=window_size)
        self.confidences = deque(maxlen=window_size)
        self.current_label = None
        self.current_state = "idle"
        self.count = 0

    def stable_label(self) -> str | None:
        if not self.labels:
            return None
        label, count = Counter(self.labels).most_common(1)[0]
        if label == "unknown":
            return None
        if count / len(self.labels) >= self.majority_ratio:
            return label
        return None

    def update(self, prediction: dict) -> dict:
        self.labels.append(prediction["label"])
        self.confidences.append(prediction["confidence"])
        stable = self.stable_label()
        if stable is None:
            return {
                "stable_label": None,
                "count": self.count,
                "avg_confidence": float(sum(self.confidences) / max(len(self.confidences), 1)),
            }

        self.current_label = stable
        metric = prediction["phase_metric"]
        profile = self.phase_profiles.get(stable, {})
        low = profile.get("low")
        high = profile.get("high")
        if metric is not None and low is not None and high is not None:
            if metric <= low:
                self.current_state = "compressed"
            elif metric >= high and self.current_state == "compressed":
                self.current_state = "extended"
                self.count += 1

        return {
            "stable_label": stable,
            "count": self.count,
            "avg_confidence": float(sum(self.confidences) / max(len(self.confidences), 1)),
        }


class ScoreSmoother:
    def __init__(self, window_size: int = 6) -> None:
        self.values = deque(maxlen=window_size)

    def update(self, score: float) -> float:
        self.values.append(float(score))
        return float(sum(self.values) / len(self.values))


def analyze_video_file(
    video_path: str | Path,
    predictor: FrameActionPredictor | None = None,
    quality_predictor: FrameQualityPredictor | None = None,
    max_frames: int | None = 0,
    expected_sport: str | None = None,
    render_annotated: bool = False,
    annotated_output_path: str | Path | None = None,
) -> dict:
    local_predictor = predictor or FrameActionPredictor()
    local_quality_predictor = quality_predictor or FrameQualityPredictor()
    counter = SlidingWindowCounter(local_predictor.phase_profiles)
    smoother = ScoreSmoother()
    analyze_start = time.perf_counter()
    capture = cv2.VideoCapture(str(video_path))
    if not capture.isOpened():
        raise RuntimeError(f"无法打开视频：{video_path}")

    source_width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH)) or 960
    source_height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT)) or 540
    source_fps = float(capture.get(cv2.CAP_PROP_FPS)) or 25.0
    renderer = None
    if render_annotated:
        renderer = AnnotatedVideoWriter(
            annotated_output_path or default_annotated_path(video_path),
            source_fps,
            source_width,
            source_height,
        )

    pose = create_pose_estimator()
    frames = 0
    pure_inference_seconds = 0.0
    final_label = "unknown"
    frame_scores: list[float] = []
    defect_names: list[str] = []
    history_rows: list[dict] = []
    label_votes: list[str] = []
    confidence_values: list[float] = []
    counter_state = {"avg_confidence": 0.0}
    try:
        while True:
            ok, frame = capture.read()
            if not ok:
                break
            frames += 1
            frame_started = time.perf_counter()
            inference_frame = frame
            height, width = frame.shape[:2]
            longest_edge = max(height, width)
            if longest_edge > 320:
                scale = 320 / longest_edge
                inference_frame = cv2.resize(frame, (int(width * scale), int(height * scale)))
            rgb = cv2.cvtColor(inference_frame, cv2.COLOR_BGR2RGB)
            result = pose.process(rgb)
            observation = None
            if result.pose_landmarks:
                observation = normalize_landmark_features(result.pose_landmarks.landmark)
            prediction = local_predictor.predict_observation(observation)
            if prediction["label"] != "unknown":
                label_votes.append(prediction["label"])
                confidence_values.append(float(prediction["confidence"]))
            counter_state = counter.update(prediction)
            final_label = counter_state["stable_label"] or prediction["label"]
            quality_prediction = local_quality_predictor.predict_quality(observation)
            if observation is None:
                pure_inference_seconds += time.perf_counter() - frame_started
                if renderer:
                    renderer.write(
                        frame,
                        None,
                        {
                            "action": final_label,
                            "count": counter.count,
                            "stage": "未检测到人体",
                            "frame_score": None,
                            "avg_score": round(sum(frame_scores) / len(frame_scores), 2) if frame_scores else None,
                            "action_confidence": prediction["confidence"],
                            "quality_confidence": 0.0,
                            "base_score": None,
                            "penalty_score": None,
                            "defects": ["未检测到人体"],
                        },
                    )
                history_rows.append(
                    {
                        "frame_no": frames,
                        "frame_score": None,
                        "defect_types": "未检测到人体",
                        "knee_offset": 0.0,
                        "torso_drop": 0.0,
                        "hip_depth": 0.0,
                        "quality_label": "none",
                        "quality_confidence": 0.0,
                    }
                )
                if max_frames and max_frames > 0 and frames >= max_frames:
                    break
                continue
            current_sport = final_label if final_label and final_label != "unknown" else prediction["label"]
            if (not current_sport or current_sport == "unknown") and expected_sport:
                current_sport = expected_sport
            score_state = calculate_quality_score(
                current_sport,
                quality_prediction["good_confidence"],
                observation,
            )
            smoothed_score = smoother.update(score_state["final_score"])
            frame_scores.append(smoothed_score)
            defect_names.extend([item["message"] for item in score_state["defects"]])
            pure_inference_seconds += time.perf_counter() - frame_started
            if renderer:
                renderer.write(
                    frame,
                    result.pose_landmarks.landmark,
                    {
                        "action": current_sport,
                        "count": counter.count,
                        "stage": counter.current_state,
                        "frame_score": smoothed_score,
                        "avg_score": sum(frame_scores) / len(frame_scores),
                        "action_confidence": prediction["confidence"],
                        "quality_confidence": quality_prediction["good_confidence"],
                        "base_score": score_state["base_score"],
                        "penalty_score": score_state["penalty_score"],
                        "defects": [item["message"] for item in score_state["defects"]],
                    },
                )
            history_rows.append(
                {
                    "frame_no": frames,
                    "frame_score": round(smoothed_score, 2),
                    "defect_types": "、".join(item["message"] for item in score_state["defects"]) or "标准",
                    "knee_offset": round(float(observation.get("knee_offset", 0.0)), 4),
                    "torso_drop": round(float(observation.get("torso_drop", 0.0)), 4),
                    "hip_depth": round(float(observation.get("hip_depth", 0.0)), 4),
                    "quality_label": quality_prediction["label"],
                    "quality_confidence": round(quality_prediction["good_confidence"], 4),
                }
            )
            if max_frames and max_frames > 0 and frames >= max_frames:
                break
    finally:
        capture.release()
        pose.close()
        if renderer:
            renderer.close()

    avg_score = round(sum(frame_scores) / len(frame_scores), 2) if frame_scores else 0.0
    main_defects = [label for label, _ in Counter(defect_names).most_common(3)]
    if label_votes:
        final_label = Counter(label_votes).most_common(1)[0][0]
    avg_confidence = (
        round(sum(confidence_values) / len(confidence_values), 4)
        if confidence_values
        else round(counter_state["avg_confidence"], 4) if frames else 0.0
    )
    elapsed_seconds = max(time.perf_counter() - analyze_start, 1e-6)
    return {
        "predicted_label": final_label,
        "count": counter.count,
        "avg_confidence": avg_confidence,
        "model_accuracy": round(local_predictor.best_accuracy, 4),
        "model_name": local_predictor.model_name,
        "quality_model_accuracy": round(local_quality_predictor.best_accuracy, 4),
        "quality_model_name": local_quality_predictor.model_name,
        "avg_score": avg_score,
        "grade": "A" if avg_score >= 90 else "B" if avg_score >= 80 else "C" if avg_score >= 70 else "D" if avg_score >= 60 else "E",
        "defects": main_defects,
        "history_rows": history_rows,
        "frames": frames,
        "elapsed_seconds": round(elapsed_seconds, 4),
        "avg_fps": round(frames / pure_inference_seconds, 2) if pure_inference_seconds > 0 else 0.0,
        "annotated_path": str(renderer.output_path.relative_to(BASE_DIR)).replace("\\", "/")
        if renderer and renderer.output_path.exists()
        else None,
    }
