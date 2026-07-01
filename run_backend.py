import subprocess
import sys
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent
PYTHON = PROJECT_DIR / ".venv" / "Scripts" / "python.exe"


def main() -> int:
    print("正在启动 Flask 后端服务...")
    print("访问：http://127.0.0.1:5000")
    return subprocess.call([str(PYTHON), str(PROJECT_DIR / "backend" / "app.py")])


if __name__ == "__main__":
    sys.exit(main())
