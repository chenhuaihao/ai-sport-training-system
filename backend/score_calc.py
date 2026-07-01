from __future__ import annotations

from typing import Any

import numpy as np


def _clip_score(value: float) -> float:
    return float(np.clip(value, 0.0, 100.0))


def score_grade(score: float) -> str:
    if score >= 90:
        return "A"
    if score >= 80:
        return "B"
    if score >= 70:
        return "C"
    if score >= 60:
        return "D"
    return "E"


def _scaled_penalty(value: float, good_threshold: float, bad_threshold: float, penalty_min: float, penalty_max: float) -> float:
    if good_threshold == bad_threshold:
        return penalty_max
    ratio = (value - good_threshold) / (bad_threshold - good_threshold)
    ratio = float(np.clip(ratio, 0.0, 1.0))
    return float(penalty_min + (penalty_max - penalty_min) * ratio)


def detect_defects(sport_type: str, features: dict[str, float]) -> list[dict[str, Any]]:
    knee_offset = float(features.get("knee_offset", 0.0))
    torso_drop = float(features.get("torso_drop", 0.0))
    hip_depth = float(features.get("hip_depth", 0.0))
    defects: list[dict[str, Any]] = []

    if sport_type == "squat":
        if knee_offset > 0.18:
            defects.append(
                {
                    "code": "knee_valgus",
                    "message": "膝盖内扣",
                    "penalty": _scaled_penalty(knee_offset, 0.18, 0.45, 10, 25),
                    "value": knee_offset,
                }
            )
        if torso_drop < 0.62:
            severity = 0.62 - torso_drop
            defects.append(
                {
                    "code": "torso_collapse",
                    "message": "腰部塌陷",
                    "penalty": _scaled_penalty(severity, 0.02, 0.24, 15, 30),
                    "value": torso_drop,
                }
            )
        if hip_depth < 0.56:
            severity = 0.56 - hip_depth
            defects.append(
                {
                    "code": "insufficient_depth",
                    "message": "起身不足",
                    "penalty": _scaled_penalty(severity, 0.02, 0.22, 10, 20),
                    "value": hip_depth,
                }
            )
    elif sport_type == "push-up":
        if torso_drop < 0.52:
            severity = 0.52 - torso_drop
            defects.append(
                {
                    "code": "torso_collapse",
                    "message": "腰部塌陷",
                    "penalty": _scaled_penalty(severity, 0.02, 0.18, 15, 30),
                    "value": torso_drop,
                }
            )
        if hip_depth < 0.08:
            severity = 0.08 - hip_depth
            defects.append(
                {
                    "code": "insufficient_amplitude",
                    "message": "起身不足",
                    "penalty": _scaled_penalty(severity, 0.01, 0.10, 10, 20),
                    "value": hip_depth,
                }
            )
    elif sport_type == "pull-up":
        if torso_drop < 0.68:
            severity = 0.68 - torso_drop
            defects.append(
                {
                    "code": "torso_collapse",
                    "message": "腰部塌陷",
                    "penalty": _scaled_penalty(severity, 0.02, 0.18, 15, 30),
                    "value": torso_drop,
                }
            )
        if hip_depth > 0.90:
            defects.append(
                {
                    "code": "insufficient_pull",
                    "message": "起身不足",
                    "penalty": _scaled_penalty(hip_depth, 0.90, 1.30, 10, 20),
                    "value": hip_depth,
                }
            )

    return defects


def calculate_quality_score(sport_type: str, good_confidence: float, features: dict[str, float]) -> dict[str, Any]:
    base_score = float(good_confidence) * 100.0
    defects = detect_defects(sport_type, features)
    total_penalty = float(sum(item["penalty"] for item in defects))
    score = _clip_score(base_score - total_penalty)
    return {
        "base_score": round(base_score, 2),
        "penalty_score": round(total_penalty, 2),
        "final_score": round(score, 2),
        "grade": score_grade(score),
        "defects": defects,
    }
