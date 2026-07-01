import subprocess
import sys
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent
PYTHON = PROJECT_DIR / ".venv" / "Scripts" / "python.exe"
DEMO_VIDEO = PROJECT_DIR / "assets" / "web_videos" / "mixkit_squat_24305_720.mp4"


def main() -> int:
    print("正在启动任务2：MediaPipe + 机器学习动作分类与自动计数演示...")
    print(f"演示视频：{DEMO_VIDEO.name}")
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
            "--predictor",
            "ml",
        ],
        cwd=PROJECT_DIR,
    )


if __name__ == "__main__":
    sys.exit(main())
