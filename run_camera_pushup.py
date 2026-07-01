import subprocess
import sys
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent
PYTHON = PROJECT_DIR / ".venv" / "Scripts" / "python.exe"


def main() -> int:
    print("正在启动摄像头俯卧撑实时检测...")
    return subprocess.call(
        [
            str(PYTHON),
            str(PROJECT_DIR / "backend" / "main.py"),
            "--mode",
            "camera",
            "--sport",
            "pushup",
        ]
    )


if __name__ == "__main__":
    sys.exit(main())
