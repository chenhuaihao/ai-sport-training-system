from __future__ import annotations

import argparse
import os
import shutil
import sys
import tempfile
from pathlib import Path

import cv2
import pandas as pd
from sklearn.model_selection import train_test_split

BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from backend.ml_utils import (
    CLASS_DISTRIBUTION_CSV,
    DATASET_LABEL_CSV,
    DATASET_QUALITY_CSV,
    LOCAL_VIDEO_DIR,
    QUALITY_DISTRIBUTION_CSV,
    QUALITY_LABELS,
    RAW_DATASET_DIR,
    TARGET_LABELS,
    infer_label_from_path,
    is_media_file,
    render_synthetic_pose_image,
)

DEFAULT_KAGGLEHUB_SLUG = "truongnhatquangk18dn/the-gym-exercise-classification-dataset"
DEFAULT_KAGGLE_CACHE_DIR = Path("D:/kagglehub-cache")
DEFAULT_TEMP_DIR = Path("D:/temp")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="阶段1：下载 / 清洗体育动作数据集")
    parser.add_argument(
        "--slug",
        default=DEFAULT_KAGGLEHUB_SLUG,
        help="KaggleHub 数据集 slug，默认使用老师文档给出的公开数据集",
    )
    parser.add_argument("--force", action="store_true", help="强制重建 dataset_label.csv")
    parser.add_argument(
        "--strict-kagglehub",
        action="store_true",
        help="严格要求使用 KaggleHub 数据集；若下载失败则直接报错，不回退演示数据",
    )
    return parser.parse_args()


def prepare_download_runtime() -> tuple[Path, Path]:
    cache_dir = DEFAULT_KAGGLE_CACHE_DIR
    temp_dir = DEFAULT_TEMP_DIR

    cache_dir.mkdir(parents=True, exist_ok=True)
    temp_dir.mkdir(parents=True, exist_ok=True)

    os.environ["KAGGLEHUB_CACHE"] = str(cache_dir)
    os.environ["TEMP"] = str(temp_dir)
    os.environ["TMP"] = str(temp_dir)
    os.environ["TMPDIR"] = str(temp_dir)
    tempfile.tempdir = str(temp_dir)

    print(f"KaggleHub 缓存目录：{cache_dir}")
    print(f"系统临时目录：{temp_dir}")
    return cache_dir, temp_dir


def download_with_kagglehub(slug: str | None, strict: bool = False) -> Path | None:
    if not slug:
        return None
    try:
        prepare_download_runtime()
        import kagglehub

        print(f"正在通过 KaggleHub 下载数据集：{slug}")
        download_dir = Path(kagglehub.dataset_download(slug))
        print(f"KaggleHub 下载完成：{download_dir}")
        return download_dir
    except Exception as error:
        if strict:
            raise RuntimeError(f"KaggleHub 下载失败：{error}") from error
        print(f"KaggleHub 下载失败，切换本地演示数据集：{error}")
        return None


def laplacian_variance(image) -> float:
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    return float(cv2.Laplacian(gray, cv2.CV_64F).var())


def is_valid_sample(path: Path) -> bool:
    if path.suffix.lower() in {".jpg", ".jpeg", ".png", ".bmp", ".webp"}:
        image = cv2.imread(str(path))
        if image is None:
            return False
        height, width = image.shape[:2]
        if min(height, width) < 128:
            return False
        return laplacian_variance(image) > 10

    capture = cv2.VideoCapture(str(path))
    if not capture.isOpened():
        return False
    ok, frame = capture.read()
    capture.release()
    if not ok or frame is None:
        return False
    return min(frame.shape[:2]) >= 128


def collect_curated_demo_records() -> list[dict]:
    records = []
    curated_assets = [
        ("squat", Path("D:/ai_sport_training_mediapipe/assets/doc_images/image4.png")),
        ("push-up", Path("D:/ai_sport_training_mediapipe/assets/doc_images/image6.png")),
        ("squat", Path("D:/ai_sport_training_mediapipe/assets/teacher_demo_squat_static.mp4")),
    ]
    for label, asset_path in curated_assets:
        if not asset_path.exists():
            continue
        label_dir = RAW_DATASET_DIR / label
        label_dir.mkdir(parents=True, exist_ok=True)
        for index in range(6):
            copied_path = label_dir / f"curated_{label}_{index:02d}{asset_path.suffix.lower()}"
            if not copied_path.exists():
                shutil.copy2(asset_path, copied_path)
            records.append(
                {
                    "file_path": str(copied_path),
                    "label": label,
                    "source": "curated-asset",
                    "is_valid": True,
                }
            )
    squat_demo = Path("D:/ai_sport_training_mediapipe/assets/teacher_demo_squat_static.mp4")
    if squat_demo.exists():
        target = LOCAL_VIDEO_DIR / squat_demo.name
        if not target.exists():
            shutil.copy2(squat_demo, target)
    return records


def generate_synthetic_demo_records() -> list[dict]:
    records = []

    for label in TARGET_LABELS:
        label_dir = RAW_DATASET_DIR / label
        label_dir.mkdir(parents=True, exist_ok=True)
        for index in range(30):
            output_path = label_dir / f"{label}_{index:03d}.png"
            if not output_path.exists():
                render_synthetic_pose_image(label, output_path, seed=index)
            records.append(
                {
                    "file_path": str(output_path),
                    "label": label,
                    "source": "synthetic-demo",
                    "is_valid": True,
                }
            )
    return records


def generate_quality_demo_records() -> list[dict]:
    records = []
    for label in TARGET_LABELS:
        label_dir = RAW_DATASET_DIR / label
        label_dir.mkdir(parents=True, exist_ok=True)
        for quality in QUALITY_LABELS:
            for index in range(24):
                output_path = label_dir / f"quality_{quality}_{label}_{index:03d}.png"
                if not output_path.exists():
                    render_synthetic_pose_image(label, output_path, seed=index + (1000 if quality == "bad" else 0), quality=quality)
                records.append(
                    {
                        "file_path": str(output_path),
                        "sport_type": label,
                        "quality": quality,
                        "source": "synthetic-quality",
                        "is_valid": True,
                    }
                )
    return records


def collect_records(download_dir: Path | None) -> list[dict]:
    records = []
    if download_dir and download_dir.exists():
        for path in download_dir.rglob("*"):
            if not path.is_file() or not is_media_file(path):
                continue
            label = infer_label_from_path(path)
            if label not in TARGET_LABELS:
                continue
            valid = is_valid_sample(path)
            records.append(
                {
                    "file_path": str(path),
                    "label": label,
                    "source": "kagglehub",
                    "is_valid": valid,
                }
            )
    return records


def build_label_csv(records: list[dict]) -> pd.DataFrame:
    frame = pd.DataFrame(records)
    frame = frame[frame["is_valid"]].copy()
    frame["sample_id"] = [f"S{index:05d}" for index in range(len(frame))]
    train_index, test_index = train_test_split(
        frame.index,
        test_size=0.2,
        stratify=frame["label"],
        random_state=42,
    )
    frame["split"] = "train"
    frame.loc[test_index, "split"] = "test"
    return frame[["sample_id", "file_path", "label", "split", "source", "is_valid"]]


def build_quality_csv(records: list[dict]) -> pd.DataFrame:
    frame = pd.DataFrame(records)
    frame = frame[frame["is_valid"]].copy()
    if frame.empty:
        raise RuntimeError("质量标注记录为空，无法生成 dataset_quality.csv")
    frame["sample_id"] = [f"Q{index:05d}" for index in range(len(frame))]
    frame["stratify_key"] = frame["sport_type"] + "__" + frame["quality"]
    train_index, test_index = train_test_split(
        frame.index,
        test_size=0.2,
        stratify=frame["stratify_key"],
        random_state=42,
    )
    frame["split"] = "train"
    frame.loc[test_index, "split"] = "test"
    return frame[["sample_id", "file_path", "sport_type", "quality", "split", "source", "is_valid"]]


def save_distribution(frame: pd.DataFrame) -> None:
    stats = (
        frame.groupby(["label", "split"])
        .size()
        .reset_index(name="sample_count")
        .sort_values(["label", "split"])
    )
    stats.to_csv(CLASS_DISTRIBUTION_CSV, index=False, encoding="utf-8-sig")
    print("\n样本分布统计：")
    print(stats.to_string(index=False))


def save_quality_distribution(frame: pd.DataFrame) -> None:
    stats = (
        frame.groupby(["sport_type", "quality", "split"])
        .size()
        .reset_index(name="sample_count")
        .sort_values(["sport_type", "quality", "split"])
    )
    stats.to_csv(QUALITY_DISTRIBUTION_CSV, index=False, encoding="utf-8-sig")
    print("\n质量样本分布统计：")
    print(stats.to_string(index=False))


def main() -> None:
    args = parse_args()
    if DATASET_LABEL_CSV.exists() and not args.force:
        print(f"已存在数据映射表：{DATASET_LABEL_CSV}")
        print("如需重新生成，请使用 --force")
        return

    download_dir = download_with_kagglehub(args.slug, strict=args.strict_kagglehub)
    records = collect_records(download_dir)
    records.extend(collect_curated_demo_records())
    label_counts = {label: 0 for label in TARGET_LABELS}
    for record in records:
        label_counts[record["label"]] += 1

    if any(count < 8 for count in label_counts.values()):
        if args.strict_kagglehub:
            raise RuntimeError("KaggleHub 下载得到的有效样本不足，严格模式下不允许回退演示数据。")
        print("可用真实样本不足，自动补充离线演示数据集。")
        records.extend(generate_synthetic_demo_records())

    frame = build_label_csv(records)
    frame.to_csv(DATASET_LABEL_CSV, index=False, encoding="utf-8-sig")
    save_distribution(frame)
    print(f"\n数据集映射表已生成：{DATASET_LABEL_CSV}")

    quality_records = [
        {
            "file_path": record["file_path"],
            "sport_type": record["label"],
            "quality": "good",
            "source": f"{record['source']}-default-good",
            "is_valid": record["is_valid"],
        }
        for record in records
    ]
    quality_records.extend(generate_quality_demo_records())
    quality_frame = build_quality_csv(quality_records)
    quality_frame.to_csv(DATASET_QUALITY_CSV, index=False, encoding="utf-8-sig")
    save_quality_distribution(quality_frame)
    print(f"质量标注文件已生成：{DATASET_QUALITY_CSV}")


if __name__ == "__main__":
    main()
