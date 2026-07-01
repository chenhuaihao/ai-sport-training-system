from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from backend.ml_utils import (
    MODEL_METRICS_PATH,
    MODEL_PATH,
    QUALITY_MODEL_METRICS_PATH,
    QUALITY_MODEL_PATH,
    TEST_FEATURES_CSV,
    TEST_QUALITY_FEATURES_CSV,
    TRAIN_FEATURES_CSV,
    TRAIN_QUALITY_FEATURES_CSV,
    action_feature_columns,
    quality_feature_columns,
    phase_metric_from_row,
)


def load_action_features():
    train_frame = pd.read_csv(TRAIN_FEATURES_CSV)
    test_frame = pd.read_csv(TEST_FEATURES_CSV)
    columns = action_feature_columns()
    x_train = train_frame[columns]
    y_train = train_frame["label"]
    x_test = test_frame[columns]
    y_test = test_frame["label"]
    return train_frame, test_frame, x_train, y_train, x_test, y_test, columns


def load_quality_features():
    train_frame = pd.read_csv(TRAIN_QUALITY_FEATURES_CSV)
    test_frame = pd.read_csv(TEST_QUALITY_FEATURES_CSV)
    columns = quality_feature_columns()
    x_train = train_frame[columns]
    y_train = train_frame["quality"]
    x_test = test_frame[columns]
    y_test = test_frame["quality"]
    return train_frame, test_frame, x_train, y_train, x_test, y_test, columns


def build_action_models():
    return {
        "random_forest": Pipeline(
            [
                ("scaler", StandardScaler()),
                ("model", RandomForestClassifier(n_estimators=240, random_state=42)),
            ]
        ),
        "svc_rbf": Pipeline(
            [
                ("scaler", StandardScaler()),
                ("model", SVC(probability=True, kernel="rbf", C=4.0, gamma="scale", random_state=42)),
            ]
        ),
    }


def build_quality_models():
    return {
        "quality_random_forest": Pipeline(
            [
                ("scaler", StandardScaler()),
                ("model", RandomForestClassifier(n_estimators=260, random_state=42)),
            ]
        ),
        "quality_svc_rbf": Pipeline(
            [
                ("scaler", StandardScaler()),
                ("model", SVC(probability=True, kernel="rbf", C=3.0, gamma="scale", random_state=42)),
            ]
        ),
    }


def phase_profiles(train_frame: pd.DataFrame) -> dict:
    profiles = {}
    for label in sorted(train_frame["label"].unique()):
        metric_values = train_frame[train_frame["label"] == label].apply(
            lambda row: phase_metric_from_row(label, row), axis=1
        )
        profiles[label] = {
            "low": float(metric_values.quantile(0.2)),
            "high": float(metric_values.quantile(0.8)),
            "mean": float(metric_values.mean()),
        }
    return profiles


def train_action_model() -> dict:
    train_frame, test_frame, x_train, y_train, x_test, y_test, columns = load_action_features()
    models = build_action_models()
    results = []
    best_bundle = None
    best_accuracy = -1.0

    for model_name, pipeline in models.items():
        pipeline.fit(x_train, y_train)
        prediction = pipeline.predict(x_test)
        accuracy = float(accuracy_score(y_test, prediction))
        report = classification_report(y_test, prediction, output_dict=True, zero_division=0)
        result = {
            "model_name": model_name,
            "accuracy": accuracy,
            "per_class_accuracy": {
                label: float(report[label]["recall"]) for label in sorted(y_test.unique())
            },
        }
        results.append(result)
        print(f"{model_name}: accuracy={accuracy:.4f}")
        if accuracy > best_accuracy:
            best_accuracy = accuracy
            best_bundle = {
                "pipeline": pipeline,
                "feature_columns": columns,
                "best_accuracy": accuracy,
                "model_name": model_name,
                "per_class_accuracy": result["per_class_accuracy"],
                "phase_profiles": phase_profiles(train_frame),
                "trained_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }

    joblib.dump(best_bundle, MODEL_PATH)
    metrics = {
        "best_model": best_bundle["model_name"],
        "best_accuracy": best_bundle["best_accuracy"],
        "per_class_accuracy": best_bundle["per_class_accuracy"],
        "phase_profiles": best_bundle["phase_profiles"],
        "models": results,
        "train_rows": int(len(train_frame)),
        "test_rows": int(len(test_frame)),
        "trained_at": best_bundle["trained_at"],
        "threshold_passed": {
            "overall": best_bundle["best_accuracy"] >= 0.85,
            "per_class": all(value >= 0.8 for value in best_bundle["per_class_accuracy"].values()),
        },
    }
    MODEL_METRICS_PATH.write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"动作分类模型已保存：{MODEL_PATH}")
    print(f"动作分类指标已保存：{MODEL_METRICS_PATH}")
    return metrics


def train_quality_model() -> dict:
    train_frame, test_frame, x_train, y_train, x_test, y_test, columns = load_quality_features()
    models = build_quality_models()
    results = []
    best_bundle = None
    best_accuracy = -1.0

    for model_name, pipeline in models.items():
        pipeline.fit(x_train, y_train)
        prediction = pipeline.predict(x_test)
        accuracy = float(accuracy_score(y_test, prediction))
        report = classification_report(y_test, prediction, output_dict=True, zero_division=0)
        cm = confusion_matrix(y_test, prediction, labels=["good", "bad"])
        per_sport_precision = {}
        for sport_type in sorted(test_frame["sport_type"].unique()):
            sport_mask = test_frame["sport_type"] == sport_type
            sport_truth = y_test[sport_mask]
            sport_pred = pd.Series(prediction, index=y_test.index)[sport_mask]
            sport_report = classification_report(sport_truth, sport_pred, output_dict=True, zero_division=0)
            per_sport_precision[sport_type] = {
                label: float(sport_report.get(label, {}).get("precision", 0.0))
                for label in sorted(y_test.unique())
            }
        result = {
            "model_name": model_name,
            "accuracy": accuracy,
            "per_class_precision": {
                label: float(report[label]["precision"]) for label in sorted(y_test.unique())
            },
            "per_sport_precision": per_sport_precision,
            "confusion_matrix": cm.tolist(),
        }
        results.append(result)
        print(f"{model_name}: accuracy={accuracy:.4f}")
        if accuracy > best_accuracy:
            best_accuracy = accuracy
            best_bundle = {
                "pipeline": pipeline,
                "feature_columns": columns,
                "best_accuracy": accuracy,
                "model_name": model_name,
                "per_class_precision": result["per_class_precision"],
                "per_sport_precision": per_sport_precision,
                "confusion_matrix": result["confusion_matrix"],
                "trained_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }

    joblib.dump(best_bundle, QUALITY_MODEL_PATH)
    metrics = {
        "best_model": best_bundle["model_name"],
        "best_accuracy": best_bundle["best_accuracy"],
        "per_class_precision": best_bundle["per_class_precision"],
        "per_sport_precision": best_bundle["per_sport_precision"],
        "confusion_matrix": best_bundle["confusion_matrix"],
        "models": results,
        "train_rows": int(len(train_frame)),
        "test_rows": int(len(test_frame)),
        "trained_at": best_bundle["trained_at"],
        "threshold_passed": best_bundle["best_accuracy"] >= 0.82,
    }
    QUALITY_MODEL_METRICS_PATH.write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"质量评估模型已保存：{QUALITY_MODEL_PATH}")
    print(f"质量评估指标已保存：{QUALITY_MODEL_METRICS_PATH}")
    return metrics


def main() -> None:
    train_action_model()
    train_quality_model()


if __name__ == "__main__":
    main()
