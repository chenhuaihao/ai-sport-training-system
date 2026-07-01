import subprocess
import sys
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent
PYTHON = PROJECT_DIR / ".venv" / "Scripts" / "python.exe"


def main() -> int:
    print("正在启动本地视频选择模式...")
    print("请选择 mp4 视频文件。")
    return subprocess.call(
        [
            str(PYTHON),
            str(PROJECT_DIR / "backend" / "main.py"),
            "--mode",
            "video",
            "--sport",
            "squat",
        ]
    )


if __name__ == "__main__":
    sys.exit(main())
