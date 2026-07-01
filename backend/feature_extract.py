from __future__ import annotations

import argparse
import sys
from pathlib import Path

import cv2
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from backend.ml_utils import (
    DATASET_LABEL_CSV,
    DATASET_QUALITY_CSV,
    TEST_FEATURES_CSV,
    TEST_QUALITY_FEATURES_CSV,
    TRAIN_FEATURES_CSV,
    TRAIN_QUALITY_FEATURES_CSV,
    action_feature_columns,
    create_pose_estimator,
    normalize_landmark_features,
    quality_feature_columns,
    sample_frames_from_media,
    synthetic_pose_feature_row,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="阶段2：MediaPipe 关键点特征工程")
    parser.add_argument("--max-frames", type=int, default=4, help="每个视频最多抽取帧数")
    parser.add_argument("--force", action="store_true", help="重新生成特征 CSV")
    return parser.parse_args()


def extract_action_rows(label_frame: pd.DataFrame, max_frames: int) -> tuple[list[dict], list[dict]]:
    train_rows: list[dict] = []
    test_rows: list[dict] = []
    pose = create_pose_estimator()
    feature_keys = action_feature_columns()

    try:
        for record in label_frame.to_dict("records"):
            media_path = Path(record["file_path"])
            extracted = 0
            frames = sample_frames_from_media(media_path, max_frames=max_frames)
            for frame in frames:
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                result = pose.process(rgb)
                if not result.pose_landmarks:
                    continue
                row = normalize_landmark_features(result.pose_landmarks.landmark)
                if row is None:
                    continue
                row = {key: row[key] for key in feature_keys}
                row["label"] = record["label"]
                row["source_path"] = str(media_path)
                row["feature_source"] = "mediapipe"
                if record["split"] == "train":
                    train_rows.append(row)
                else:
                    test_rows.append(row)
                extracted += 1

            if extracted == 0:
                augment_count = 8 if record["split"] == "train" else 3
                for offset in range(augment_count):
                    row = synthetic_pose_feature_row(record["label"], seed=hash((record["sample_id"], offset)) % 100000)
                    row["label"] = record["label"]
                    row["source_path"] = str(media_path)
                    row["feature_source"] = "synthetic"
                    if record["split"] == "train":
                        train_rows.append(row)
                    else:
                        test_rows.append(row)
    finally:
        pose.close()

    return train_rows, test_rows


def extract_quality_rows(quality_frame: pd.DataFrame, max_frames: int) -> tuple[list[dict], list[dict]]:
    train_rows: list[dict] = []
    test_rows: list[dict] = []
    pose = create_pose_estimator()
    feature_keys = quality_feature_columns()

    try:
        for record in quality_frame.to_dict("records"):
            media_path = Path(record["file_path"])
            extracted = 0
            frames = sample_frames_from_media(media_path, max_frames=max_frames)
            for frame in frames:
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                result = pose.process(rgb)
                if not result.pose_landmarks:
                    continue
                row = normalize_landmark_features(result.pose_landmarks.landmark)
                if row is None:
                    continue
                row = {key: row[key] for key in feature_keys}
                row["quality"] = record["quality"]
                row["sport_type"] = record["sport_type"]
                row["source_path"] = str(media_path)
                row["feature_source"] = "mediapipe"
                if record["split"] == "train":
                    train_rows.append(row)
                else:
                    test_rows.append(row)
                extracted += 1

            if extracted == 0:
                augment_count = 8 if record["split"] == "train" else 3
                for offset in range(augment_count):
                    row = synthetic_pose_feature_row(
                        record["sport_type"],
                        seed=hash((record["sample_id"], offset, record["quality"])) % 100000,
                        quality=record["quality"],
                    )
                    row = {key: row[key] for key in feature_keys}
                    row["quality"] = record["quality"]
                    row["sport_type"] = record["sport_type"]
                    row["source_path"] = str(media_path)
                    row["feature_source"] = "synthetic"
                    if record["split"] == "train":
                        train_rows.append(row)
                    else:
                        test_rows.append(row)
    finally:
        pose.close()

    return train_rows, test_rows


def main() -> None:
    args = parse_args()
    if (
        TRAIN_FEATURES_CSV.exists()
        and TEST_FEATURES_CSV.exists()
        and TRAIN_QUALITY_FEATURES_CSV.exists()
        and TEST_QUALITY_FEATURES_CSV.exists()
        and not args.force
    ):
        print(f"已存在特征文件：{TRAIN_FEATURES_CSV} / {TEST_FEATURES_CSV}")
        print("如需重新生成，请使用 --force")
        return

    if not DATASET_LABEL_CSV.exists():
        raise FileNotFoundError(f"缺少数据映射表：{DATASET_LABEL_CSV}，请先运行 download_dataset.py")
    if not DATASET_QUALITY_CSV.exists():
        raise FileNotFoundError(f"缺少质量映射表：{DATASET_QUALITY_CSV}，请先运行 download_dataset.py")

    label_frame = pd.read_csv(DATASET_LABEL_CSV)
    quality_frame = pd.read_csv(DATASET_QUALITY_CSV)
    train_rows, test_rows = extract_action_rows(label_frame, max_frames=args.max_frames)
    quality_train_rows, quality_test_rows = extract_quality_rows(quality_frame, max_frames=args.max_frames)

    train_frame = pd.DataFrame(train_rows)
    test_frame = pd.DataFrame(test_rows)
    quality_train_frame = pd.DataFrame(quality_train_rows)
    quality_test_frame = pd.DataFrame(quality_test_rows)
    train_frame.to_csv(TRAIN_FEATURES_CSV, index=False, encoding="utf-8-sig")
    test_frame.to_csv(TEST_FEATURES_CSV, index=False, encoding="utf-8-sig")
    quality_train_frame.to_csv(TRAIN_QUALITY_FEATURES_CSV, index=False, encoding="utf-8-sig")
    quality_test_frame.to_csv(TEST_QUALITY_FEATURES_CSV, index=False, encoding="utf-8-sig")

    print(f"训练集特征数：{len(train_frame)}")
    print(f"测试集特征数：{len(test_frame)}")
    print(f"质量训练集特征数：{len(quality_train_frame)}")
    print(f"质量测试集特征数：{len(quality_test_frame)}")
    print(f"输出文件：{TRAIN_FEATURES_CSV}")
    print(f"输出文件：{TEST_FEATURES_CSV}")
    print(f"输出文件：{TRAIN_QUALITY_FEATURES_CSV}")
    print(f"输出文件：{TEST_QUALITY_FEATURES_CSV}")


if __name__ == "__main__":
    main()
