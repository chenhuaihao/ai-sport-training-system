import subprocess
import sys
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent
PYTHON = PROJECT_DIR / ".venv" / "Scripts" / "python.exe"
SCRIPT = PROJECT_DIR / "testing" / "task5_system_test.py"


def main() -> int:
    print("正在执行任务5系统综合功能测试...")
    return subprocess.call([str(PYTHON), str(SCRIPT)])


if __name__ == "__main__":
    sys.exit(main())
