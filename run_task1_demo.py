import subprocess
import sys
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent
PYTHON = PROJECT_DIR / ".venv" / "Scripts" / "python.exe"
DEMO_VIDEO = PROJECT_DIR / "assets" / "teacher_demo_squat_static.mp4"


def main() -> int:
    print("正在启动任务1：MediaPipe 姿态识别演示...")
    print("演示内容：33关键点、骨架绘制、FPS、角度、计数、评分、遮挡容错")
    return subprocess.call(
        [
            str(PYTHON),
            str(PROJECT_DIR / "backend" / "main.py"),
            "--mode",
            "video",
            "--video",
            str(DEMO_VIDEO),
            "--sport",
            "squat",
        ]
    )


if __name__ == "__main__":
    sys.exit(main())
