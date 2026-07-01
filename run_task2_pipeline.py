import subprocess
import sys
import os
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent
PYTHON = PROJECT_DIR / ".venv" / "Scripts" / "python.exe"
KAGGLE_CACHE_DIR = Path("D:/kagglehub-cache")
TEMP_DIR = Path("D:/temp")


def build_runtime_env() -> dict[str, str]:
    KAGGLE_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    TEMP_DIR.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["KAGGLEHUB_CACHE"] = str(KAGGLE_CACHE_DIR)
    env["TEMP"] = str(TEMP_DIR)
    env["TMP"] = str(TEMP_DIR)
    env["TMPDIR"] = str(TEMP_DIR)
    return env


def run_step(script_name: str, *extra_args: str) -> int:
    command = [str(PYTHON), str(PROJECT_DIR / "backend" / script_name), *extra_args]
    print(f"\n>>> {' '.join(command)}")
    return subprocess.call(command, cwd=PROJECT_DIR, env=build_runtime_env())


def main() -> int:
    print("正在执行任务2完整流水线：下载数据 -> 提特征 -> 训练模型")
    print(f"下载缓存目录：{KAGGLE_CACHE_DIR}")
    print(f"临时目录：{TEMP_DIR}")
    steps = [
        ("download_dataset.py", "--force"),
        ("feature_extract.py", "--force"),
        ("train_model.py",),
    ]
    for step in steps:
        code = run_step(step[0], *step[1:])
        if code != 0:
            return code
    print("\n任务2模型训练流程执行完成。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
