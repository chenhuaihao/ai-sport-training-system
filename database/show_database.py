import sqlite3
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_DIR / "data" / "app.db"


def print_rows(title: str, rows) -> None:
    print(f"\n=== {title} ===")
    for row in rows:
        print(dict(row))


def main() -> None:
    if not DB_PATH.exists():
        print("数据库不存在，请先运行 database/init_sqlite_db.py")
        return

    with sqlite3.connect(DB_PATH) as db:
        db.row_factory = sqlite3.Row
        tables = db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall()
        print("数据库文件：", DB_PATH)
        print("数据表：", [row["name"] for row in tables])

        students = db.execute("SELECT * FROM students ORDER BY id").fetchall()
        videos = db.execute("SELECT * FROM videos ORDER BY id").fetchall()
        print_rows("students 学生表", students)
        print_rows("videos 视频训练记录表", videos)


if __name__ == "__main__":
    main()
