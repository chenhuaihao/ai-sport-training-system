from __future__ import annotations

import sqlite3
import sys
from datetime import datetime
from pathlib import Path
from urllib.request import Request, urlopen

BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from backend.ml_predict import FrameActionPredictor, analyze_video_file
from database.init_sqlite_db import init_database

DB_PATH = BASE_DIR / "data" / "app.db"
VIDEO_DIR = BASE_DIR / "assets" / "real_videos"

REAL_VIDEOS = [
    {
        "filename": "commons_pull_ups.webm",
        "sport_type": "pull-up",
        "source_url": "https://commons.wikimedia.org/wiki/Special:FilePath/Pull-ups_-_exercise_demonstration_video.webm",
    },
    {
        "filename": "commons_squat.webm",
        "sport_type": "squat",
        "source_url": "https://commons.wikimedia.org/wiki/Special:FilePath/Squat_-_exercise_demonstration_video.webm",
    },
    {
        "filename": "commons_push_up.webm",
        "sport_type": "push-up",
        "source_url": "https://commons.wikimedia.org/wiki/Special:FilePath/Conditioning_Drill-_Eight_Count_T_Push-Up.webm",
    },
]


def now_text() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def download_video(source_url: str, output_path: Path) -> None:
    if output_path.exists() and output_path.stat().st_size > 0:
        return
    request = Request(source_url, headers={"User-Agent": "Mozilla/5.0"})
    with urlopen(request, timeout=60) as response:
        data = response.read()
    output_path.write_bytes(data)


def insert_analysis(db: sqlite3.Connection, item: dict, result: dict, relative_path: str) -> int:
    created_at = now_text()
    predicted_label = result["predicted_label"] or "unknown"
    sport_type = item.get("sport_type") or predicted_label
    cursor = db.execute(
        """
        INSERT INTO videos
        (uid, student_name, sport_type, filename, path, count, score, model_name, model_accuracy,
         avg_confidence, predicted_label, avg_score, source_url, annotated_path, duration, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            "S24050101",
            "陈怀豪",
            sport_type,
            item["filename"],
            relative_path,
            result["count"],
            result["avg_score"],
            result["model_name"],
            result["model_accuracy"],
            result["avg_confidence"],
            predicted_label,
            result["avg_score"],
            item["source_url"],
            result.get("annotated_path"),
            "自动识别",
            "ML已分析",
            created_at,
        ),
    )
    video_id = cursor.lastrowid
    db.executemany(
        """
        INSERT INTO history
        (video_id, frame_no, frame_score, defect_types, knee_offset, torso_drop, hip_depth,
         quality_label, quality_confidence, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                video_id,
                row["frame_no"],
                row["frame_score"],
                row["defect_types"],
                row["knee_offset"],
                row["torso_drop"],
                row["hip_depth"],
                row["quality_label"],
                row["quality_confidence"],
                created_at,
            )
            for row in result["history_rows"]
        ],
    )
    return video_id


def main() -> None:
    init_database()
    VIDEO_DIR.mkdir(parents=True, exist_ok=True)
    predictor = FrameActionPredictor()

    with sqlite3.connect(DB_PATH) as db:
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("DELETE FROM history")
        db.execute("DELETE FROM videos")

        for item in REAL_VIDEOS:
            video_path = VIDEO_DIR / item["filename"]
            print(f"下载真实视频：{item['filename']}")
            download_video(item["source_url"], video_path)
            print(f"AI分析：{item['filename']}")
            result = analyze_video_file(
                video_path,
                predictor=predictor,
                max_frames=0,
                expected_sport=item["sport_type"],
                render_annotated=True,
            )
            relative_path = str(video_path.relative_to(BASE_DIR)).replace("\\", "/")
            video_id = insert_analysis(db, item, result, relative_path)
            print(
                f"入库 video_id={video_id} 动作={result['predicted_label']} "
                f"次数={result['count']} 平均分={result['avg_score']} 帧数={result['frames']}"
            )


if __name__ == "__main__":
    main()
