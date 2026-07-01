# 数据库说明

项目提供两套数据库材料：

## 1. SQLite 演示数据库

课堂展示默认使用 SQLite，原因是无需安装 MySQL，双击或运行 Python 文件即可使用。

数据库文件：

```text
D:\ai_sport_training_mediapipe\data\app.db
```

初始化数据库：

```powershell
cd D:\ai_sport_training_mediapipe
.\.venv\Scripts\python.exe database\init_sqlite_db.py
```

查看数据库内容：

```powershell
.\.venv\Scripts\python.exe database\show_database.py
```

包含表：

- `students`：学生信息表
- `videos`：训练视频记录表
- `messages`：留言表

## 2. MySQL 建表脚本

如果老师要求 MySQL，可以使用：

```text
D:\ai_sport_training_mediapipe\database\ai_db.sql
```

导入方式：

```powershell
mysql -u root -p < database\ai_db.sql
```

课堂说明建议：

> 项目演示环境使用 SQLite，方便在任意电脑直接运行；同时保留 MySQL 建表脚本，满足文档中 MySQL 数据库设计要求。
