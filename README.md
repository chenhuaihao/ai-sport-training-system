# 基于 MediaPipe + Flask + SQLite/MySQL 的 AI 辅助体育训练系统

本项目已按操作文档搭建独立虚拟环境、AI 姿态识别、Flask 后端接口和可视化前端管理界面。

## 已完成内容

- 创建独立 Python 虚拟环境：`.venv`
- 提供后端依赖：`requirements.txt`
- 提供 MediaPipe 姿态检测入口：`backend/main.py`
- 提供运动角度计算、动作计数与评分：俯卧撑、深蹲、弯举、举腿
- 提供 Flask 后端接口与 SQLite 演示数据库：`backend/app.py`
- 提供前端管理界面：`frontend/index.html`
- 提供 Vue 3 前端管理系统：`frontend-vue/`
- 提供任务 2 机器学习流水线：`download_dataset.py`、`feature_extract.py`、`train_model.py`、`ml_predict.py`
- 提供 MySQL 初始化脚本：`database/ai_db.sql`
- 提供项目级 Codex 规则：`AGENTS.md`

## 环境说明

当前虚拟环境路径：

```powershell
D:\ai_sport_training_mediapipe\.venv
```

激活环境：

```powershell
cd D:\ai_sport_training_mediapipe
.\.venv\Scripts\Activate.ps1
```

如果 PowerShell 禁止激活脚本，可直接使用：

```powershell
.\.venv\Scripts\python.exe --version
```

## 运行 MediaPipe 本地视频检测

弹窗选择 mp4 视频：

```powershell
.\.venv\Scripts\python.exe backend\main.py --mode video
```

指定视频路径：

```powershell
.\.venv\Scripts\python.exe backend\main.py --mode video --video D:\path\to\demo.mp4 --sport pushup
```

无窗口快速验证：

```powershell
.\.venv\Scripts\python.exe backend\main.py --mode video --video D:\path\to\demo.mp4 --no-window --max-frames 30
```

运行时功能：

- 读取本地 mp4 视频
- 绘制可见人体骨架
- 控制台打印 33 个关键点坐标
- 左上角实时显示 FPS
- 关键点可见度低于 0.5 时自动过滤
- 打印视频分辨率、总帧数、总时长和原始帧率
- 计算运动夹角并显示 Count、Stage、Angle、Score

## 运行摄像头实时检测

```powershell
.\.venv\Scripts\python.exe backend\main.py --mode camera --sport pushup
```

无摄像头时可传入备用视频：

```powershell
.\.venv\Scripts\python.exe backend\main.py --mode camera --video D:\path\to\demo.mp4
```

摄像头模式会对画面缩放，并用不同颜色突出左右肩、髋、膝盖关键点。

支持运动类型：

```text
pushup    俯卧撑：肩-肘-腕夹角
squat     深蹲：髋-膝-踝夹角
curl      弯举：肩-肘-腕夹角
legraise  举腿：肩-髋-膝夹角
```

## 一键验收脚本

推荐老师用 VS Code 打开后，直接运行这些 `.py` 文件：

```text
run_full_system.py      启动完整前后端系统
run_task1_demo.py       启动任务1姿态识别演示
run_task2_pipeline.py   执行任务2训练流水线
run_task2_demo.py       启动任务2 ML 动作分类演示
run_camera_squat.py     摄像头深蹲检测
run_camera_pushup.py    摄像头俯卧撑检测
run_video_dialog.py     弹窗选择本地视频
run_backend.py          只启动 Flask 后端
```

Windows 双击备用脚本：

```powershell
.\run_full_system.ps1
.\run_video_dialog.ps1
.\run_camera_pushup.ps1
.\run_camera_squat.ps1
.\run_flask_backend.ps1
```

如果 PowerShell 策略拦截脚本，双击对应的 `.bat` 文件：

```text
run_doc_demo_squat.bat
run_full_system.bat
run_video_dialog.bat
run_camera_pushup.bat
run_camera_squat.bat
run_flask_backend.bat
```

## 运行 Flask 后端

```powershell
.\.venv\Scripts\python.exe backend\app.py
```

健康检查接口：

```text
http://127.0.0.1:5000/health
```

完整前后端页面：

```text
http://127.0.0.1:5000
```

一键启动并打开浏览器：

```powershell
.\run_full_system.ps1
```

## 数据库部分

课堂演示默认使用 SQLite，数据库文件会自动生成：

```text
D:\ai_sport_training_mediapipe\data\app.db
```

初始化数据库：

```powershell
.\.venv\Scripts\python.exe database\init_sqlite_db.py
```

查看数据库内容：

```powershell
.\.venv\Scripts\python.exe database\show_database.py
```

如果老师要求 MySQL，建表脚本也已准备好：

```text
D:\ai_sport_training_mediapipe\database\ai_db.sql
```

## 任务2机器学习流程

```powershell
.\.venv\Scripts\python.exe backend\download_dataset.py --force
.\.venv\Scripts\python.exe backend\feature_extract.py --force
.\.venv\Scripts\python.exe backend\train_model.py
.\.venv\Scripts\python.exe backend\main.py --mode video --video assets\teacher_demo_squat_static.mp4 --sport squat --predictor ml
```

训练结果产物：

```text
backend\dataset\dataset_label.csv
backend\dataset\processed\train_features.csv
backend\dataset\processed\test_features.csv
backend\models\best_model.pkl
backend\models\model_metrics.json
```

## 初始化 MySQL

先确保本机 MySQL 已启动，然后导入：

```powershell
mysql -u root -p < database\ai_db.sql
```

如需修改数据库账号密码，请编辑 `backend/app.py` 中的 `DB_CONFIG`。

## Codex 使用方式

以后继续做这个项目时，从项目根目录进入并启动 Codex：

```powershell
cd D:\ai_sport_training_mediapipe
.\.venv\Scripts\Activate.ps1
codex
```

也可以不激活环境，直接要求 Codex 使用：

```text
请使用 D:\ai_sport_training_mediapipe\.venv\Scripts\python.exe 运行和安装依赖。
```
