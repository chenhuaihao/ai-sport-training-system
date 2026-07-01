import subprocess
import sys
import time
import webbrowser
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent
PYTHON = PROJECT_DIR / ".venv" / "Scripts" / "python.exe"


def main() -> int:
    # 确保数据库已初始化（含新用户表）
    subprocess.call([str(PYTHON), str(PROJECT_DIR / "database" / "init_sqlite_db.py")])

    print("正在启动 AI 智能体育训练系统...")
    print("前端地址：http://127.0.0.1:5000")
    time.sleep(1)
    webbrowser.open("http://127.0.0.1:5000")
    return subprocess.call([str(PYTHON), str(PROJECT_DIR / "backend" / "app.py")])


if __name__ == "__main__":
    sys.exit(main())
