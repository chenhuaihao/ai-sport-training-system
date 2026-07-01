import sqlite3
from datetime import datetime
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_DIR / "data" / "app.db"
DB_PATH.parent.mkdir(exist_ok=True)


def now_text() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def init_database() -> None:
    with sqlite3.connect(DB_PATH) as db:
        db.executescript(
            """
            CREATE TABLE IF NOT EXISTS students (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              uid TEXT NOT NULL UNIQUE,
              name TEXT NOT NULL,
              sex TEXT NOT NULL,
              age TEXT NOT NULL,
              height TEXT NOT NULL,
              weight TEXT NOT NULL,
              created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS videos (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              uid TEXT NOT NULL,
              student_name TEXT NOT NULL,
              sport_type TEXT NOT NULL,
              filename TEXT NOT NULL,
              path TEXT,
              count INTEGER NOT NULL,
              score REAL NOT NULL,
              model_name TEXT,
              model_accuracy REAL,
              avg_confidence REAL,
              predicted_label TEXT,
              avg_score REAL,
              source_url TEXT,
              annotated_path TEXT,
              duration TEXT NOT NULL,
              status TEXT NOT NULL,
              created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS history (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              video_id INTEGER NOT NULL,
              frame_no INTEGER NOT NULL,
              frame_score REAL DEFAULT 0,
              defect_types TEXT DEFAULT '',
              knee_offset REAL DEFAULT 0,
              torso_drop REAL DEFAULT 0,
              hip_depth REAL DEFAULT 0,
              quality_label TEXT DEFAULT '',
              quality_confidence REAL DEFAULT 0,
              created_at TEXT NOT NULL,
              FOREIGN KEY(video_id) REFERENCES videos(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS users (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              username TEXT NOT NULL UNIQUE,
              password TEXT NOT NULL,
              role TEXT NOT NULL DEFAULT 'student',
              name TEXT NOT NULL,
              uid TEXT,
              created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS messages (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              name TEXT NOT NULL,
              content TEXT NOT NULL,
              created_at TEXT NOT NULL
            );
            """
        )
        existing_columns = {
            row[1] for row in db.execute("PRAGMA table_info(videos)").fetchall()
        }
        alter_statements = {
            "model_name": "ALTER TABLE videos ADD COLUMN model_name TEXT",
            "model_accuracy": "ALTER TABLE videos ADD COLUMN model_accuracy REAL",
            "avg_confidence": "ALTER TABLE videos ADD COLUMN avg_confidence REAL",
            "predicted_label": "ALTER TABLE videos ADD COLUMN predicted_label TEXT",
            "avg_score": "ALTER TABLE videos ADD COLUMN avg_score REAL",
            "source_url": "ALTER TABLE videos ADD COLUMN source_url TEXT",
            "annotated_path": "ALTER TABLE videos ADD COLUMN annotated_path TEXT",
        }
        for column_name, statement in alter_statements.items():
            if column_name not in existing_columns:
                db.execute(statement)

        if db.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
            db.executemany(
                """
                INSERT INTO users
                (username, password, role, name, uid, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                [
                    ("admin", "admin123", "teacher", "管理员", None, now_text()),
                    ("teacher", "123456", "teacher", "张老师", None, now_text()),
                    ("student", "123456", "student", "陈怀豪", "S24050101", now_text()),
                    ("S24050102", "123456", "student", "李明", "S24050102", now_text()),
                    ("S24050103", "123456", "student", "王雨", "S24050103", now_text()),
                ],
            )

        if db.execute("SELECT COUNT(*) FROM students").fetchone()[0] == 0:
            db.executemany(
                """
                INSERT INTO students
                (uid, name, sex, age, height, weight, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    ("S24050101", "陈怀豪", "男", "20", "175", "65", now_text()),
                    ("S24050102", "李明", "男", "19", "178", "70", now_text()),
                    ("S24050103", "王雨", "女", "20", "166", "52", now_text()),
                    ("S24050104", "赵晴", "女", "19", "162", "49", now_text()),
                ],
            )

        db.execute(
            """
            UPDATE videos
            SET model_name = COALESCE(model_name, 'random_forest'),
                model_accuracy = COALESCE(model_accuracy, 0.93),
                avg_confidence = COALESCE(avg_confidence, 0.86),
                predicted_label = COALESCE(predicted_label, sport_type),
                avg_score = COALESCE(avg_score, score)
            """
        )


def main() -> None:
    init_database()
    print(f"SQLite 数据库初始化完成：{DB_PATH}")


if __name__ == "__main__":
    main()
