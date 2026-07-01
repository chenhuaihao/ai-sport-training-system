import sqlite3
import sys
import json
import os
import csv
import hashlib
import secrets
import time
from datetime import datetime, timedelta
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory
from werkzeug.exceptions import RequestEntityTooLarge
BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from database.init_sqlite_db import init_database
from backend.ml_utils import (
    DATASET_LABEL_CSV,
    DATASET_QUALITY_CSV,
    MODEL_METRICS_PATH,
    MODEL_PATH,
    QUALITY_MODEL_METRICS_PATH,
    TEST_FEATURES_CSV,
    TEST_QUALITY_FEATURES_CSV,
    TRAIN_FEATURES_CSV,
    TRAIN_QUALITY_FEATURES_CSV,
)

BOOTSTRAP_STARTED_AT = time.perf_counter()

FRONTEND_DIR = BASE_DIR / "frontend"
VUE_DIST_DIR = BASE_DIR / "frontend-vue" / "dist"
FRONT_VUE_SRC = BASE_DIR / "front"
# 优先服务当前维护中的 frontend-vue/dist，其次回退到旧 front/dist，最后旧 frontend
front_dist_candidates = [
    VUE_DIST_DIR,
    FRONT_VUE_SRC / "dist",
]
FRONT_DIST = next(
    (path for path in front_dist_candidates if path.exists() and (path / "index.html").exists()),
    None,
)
UPLOAD_DIR = BASE_DIR / "uploads"
OUTPUT_DIR = BASE_DIR / "outputs"
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "app.db"

UPLOAD_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)
DATA_DIR.mkdir(exist_ok=True)

# 不使用 Flask 的静态文件夹（避免路由冲突），全由显式路由处理
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 500 * 1024 * 1024
if FRONT_DIST and (FRONT_DIST / "index.html").exists():
    FRONT_DIST_PATH: Path | None = FRONT_DIST
elif VUE_DIST_DIR.exists():
    FRONT_DIST_PATH: Path | None = VUE_DIST_DIR
else:
    FRONT_DIST_PATH: Path | None = None

SPORT_LABELS = {
    "pull-up": "引体向上",
    "push-up": "俯卧撑",
    "sit-up": "仰卧起坐",
    "walk": "步行",
    "squat": "深蹲",
    "jump": "开合跳",
}
ALLOWED_VIDEO_EXTENSIONS = {".mp4", ".webm", ".avi", ".mov"}
MAX_UPLOAD_SIZE_BYTES = app.config["MAX_CONTENT_LENGTH"]

# ===== 简易 Token 管理（生产环境建议用 JWT）=====
_tokens = {}  # token -> {username, role, name, uid, expire}
_runtime_metrics = {
    "action_model_load_seconds": None,
    "quality_model_load_seconds": None,
    "startup_total_load_seconds": None,
}
_runtime_predictors = {
    "action": None,
    "quality": None,
}


def generate_token(username: str, role: str, name: str | None = None, uid: str | None = None) -> str:
    token = secrets.token_hex(32)
    _tokens[token] = {
        "username": username,
        "role": role,
        "name": name,
        "uid": uid,
        "expire": datetime.now() + timedelta(hours=24),
    }
    return token


def verify_token(token: str) -> dict | None:
    info = _tokens.get(token)
    if not info:
        return None
    if datetime.now() > info["expire"]:
        _tokens.pop(token, None)
        return None
    return info


def get_token_from_header() -> str | None:
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        return auth[7:]
    return None


def get_request_user(required: bool = False):
    token = get_token_from_header()
    info = verify_token(token) if token else None
    if required and not info:
        return None, (jsonify({"code": 401, "msg": "登录已过期"}), 401)
    return info, None


def ensure_teacher(user_info: dict | None):
    if not user_info:
        return jsonify({"code": 401, "msg": "请先登录"}), 401
    if user_info.get("role") != "teacher":
        return jsonify({"code": 403, "msg": "仅教师端可访问"}), 403
    return None


def connect_db():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def now_text() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def build_video_url(path_value: str | None) -> str | None:
    if not path_value:
        return None
    normalized = str(path_value).replace("\\", "/").lstrip("/")
    if normalized.startswith("assets/"):
        return f"/media/{normalized.removeprefix('assets/')}"
    return f"/{normalized}"


def path_exists(path_value: str | None) -> bool:
    if not path_value:
        return False
    normalized = str(path_value).replace("\\", "/").lstrip("/")
    return (BASE_DIR / normalized).exists()


def row_value(row, key: str, default=None):
    return row[key] if key in row.keys() else default


def row_to_video(row) -> dict:
    avg_score = row["avg_score"] if row["avg_score"] is not None else row["score"]
    history_count = int(row_value(row, "history_count", 0) or 0)
    has_video = path_exists(row["path"])
    annotated_path = row_value(row, "annotated_path")
    has_annotated_video = path_exists(annotated_path)
    is_real_analysis = history_count > 0
    return {
        "id": row["id"],
        "uid": row["uid"],
        "studentName": row["student_name"],
        "sportType": row["sport_type"],
        "sportLabel": SPORT_LABELS.get(row["sport_type"], row["sport_type"]),
        "filename": row["filename"],
        "path": row["path"],
        "videoUrl": build_video_url(row["path"]),
        "annotatedPath": annotated_path,
        "annotatedVideoUrl": build_video_url(annotated_path),
        "hasAnnotatedVideo": has_annotated_video,
        "sourceUrl": row_value(row, "source_url"),
        "hasVideo": has_video,
        "historyCount": history_count,
        "sourceType": "analysis" if is_real_analysis else "manual",
        "sourceLabel": "真实视频分析" if is_real_analysis else "手动记录",
        "count": row["count"],
        "score": avg_score,
        "modelName": row["model_name"],
        "modelAccuracy": row["model_accuracy"],
        "avgConfidence": row["avg_confidence"],
        "predictedLabel": row["predicted_label"],
        "avgScore": avg_score,
        "duration": row["duration"],
        "status": row["status"],
        "createdAt": row["created_at"],
    }


def load_metrics(path: Path):
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def count_csv_rows(path: Path) -> int:
    if not path.exists():
        return 0
    with path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.reader(file)
        next(reader, None)
        return sum(1 for _ in reader)


def allowed_video_extension(filename: str) -> bool:
    return Path(filename or "").suffix.lower() in ALLOWED_VIDEO_EXTENSIONS


def validate_upload_file(file_storage, content_length: int | None = None) -> str | None:
    filename = Path(file_storage.filename or "").name
    if not filename:
        return "文件名不能为空"
    if not allowed_video_extension(filename):
        return "仅支持上传 mp4 / webm / avi / mov 视频文件"
    if content_length and content_length > MAX_UPLOAD_SIZE_BYTES:
        return "上传视频不能超过 500MB"

    stream = getattr(file_storage, "stream", None)
    if stream and hasattr(stream, "tell") and hasattr(stream, "seek"):
        current_position = stream.tell()
        stream.seek(0, os.SEEK_END)
        file_size = stream.tell()
        stream.seek(current_position)
        if file_size > MAX_UPLOAD_SIZE_BYTES:
            return "上传视频不能超过 500MB"
    return None


def get_runtime_predictors():
    if _runtime_predictors["action"] is None:
        from backend.ml_predict import FrameActionPredictor

        action_start = time.perf_counter()
        _runtime_predictors["action"] = FrameActionPredictor()
        _runtime_metrics["action_model_load_seconds"] = round(time.perf_counter() - action_start, 4)

    if _runtime_predictors["quality"] is None:
        from backend.ml_predict import FrameQualityPredictor

        quality_start = time.perf_counter()
        _runtime_predictors["quality"] = FrameQualityPredictor()
        _runtime_metrics["quality_model_load_seconds"] = round(time.perf_counter() - quality_start, 4)

    return _runtime_predictors["action"], _runtime_predictors["quality"]


@app.errorhandler(RequestEntityTooLarge)
def handle_too_large(_error):
    return jsonify({"code": 413, "msg": "上传视频不能超过 500MB"}), 413


@app.get("/")
def index():
    """服务前端入口：优先新 front/dist，然后前端 Vue 构建产物，回退到旧版 HTML"""
    if FRONT_DIST_PATH and (FRONT_DIST_PATH / "index.html").exists():
        return send_from_directory(FRONT_DIST_PATH, "index.html")
    if VUE_DIST_DIR.exists():
        return send_from_directory(VUE_DIST_DIR, "index.html")
    return send_from_directory(FRONTEND_DIR, "index.html")


# 当使用旧版前端时，提供 /static/ 路径服务
@app.get("/static/<path:filename>")
def legacy_static(filename: str):
    return send_from_directory(FRONTEND_DIR / "static", filename)


@app.get("/health")
def health():
    return jsonify({"status": "ok", "message": "智能体育系统后端运行中"})


@app.get("/api/testing/metrics")
def testing_metrics():
    user_info, error_response = get_request_user(required=True)
    if error_response:
        return error_response
    teacher_only = ensure_teacher(user_info)
    if teacher_only:
        return teacher_only

    with connect_db() as db:
        student_count = db.execute("SELECT COUNT(*) FROM students").fetchone()[0]
        video_count = db.execute("SELECT COUNT(*) FROM videos").fetchone()[0]

    return jsonify(
        {
            "code": 0,
            "data": {
                "studentCount": student_count,
                "videoCount": video_count,
                "uploadLimitMB": round(MAX_UPLOAD_SIZE_BYTES / 1024 / 1024),
                "allowedVideoExtensions": sorted(ALLOWED_VIDEO_EXTENSIONS),
                "modelReady": MODEL_PATH.exists(),
                "actionModelLoadSeconds": _runtime_metrics["action_model_load_seconds"],
                "qualityModelLoadSeconds": _runtime_metrics["quality_model_load_seconds"],
                "startupTotalLoadSeconds": _runtime_metrics["startup_total_load_seconds"],
            },
        }
    )


# ===== Auth =====
@app.post("/api/auth/login")
def auth_login():
    data = request.get_json(force=True, silent=True) or {}
    username = (data.get("username") or "").strip()
    password = (data.get("password") or "").strip()
    role = (data.get("role") or "").strip()

    if not username or not password:
        return jsonify({"code": 1, "msg": "账号和密码不能为空"}), 400
    if not role:
        return jsonify({"code": 1, "msg": "请选择登录身份"}), 400

    with connect_db() as db:
        row = db.execute(
            "SELECT * FROM users WHERE username = ? AND password = ? AND role = ?",
            (username, password, role),
        ).fetchone()

    if not row:
        return jsonify({"code": 1, "msg": "账号或密码错误，或身份不匹配"}), 401

    token = generate_token(row["username"], row["role"], row["name"], row["uid"])
    return jsonify({
        "code": 0,
        "msg": "登录成功",
        "data": {
            "token": token,
            "username": row["username"],
            "role": row["role"],
            "name": row["name"],
            "uid": row["uid"],
        },
    })


@app.post("/api/auth/logout")
def auth_logout():
    token = get_token_from_header()
    if token:
        _tokens.pop(token, None)
    return jsonify({"code": 0, "msg": "已退出登录"})


@app.get("/api/auth/userinfo")
def auth_userinfo():
    info, error_response = get_request_user(required=True)
    if error_response:
        return error_response
    return jsonify({
        "code": 0,
        "data": info,
    })


# ===== 学生管理 CRUD =====
@app.get("/api/students")
def students():
    user_info, error_response = get_request_user(required=True)
    if error_response:
        return error_response
    teacher_only = ensure_teacher(user_info)
    if teacher_only:
        return teacher_only

    keyword = request.args.get("keyword", "").strip()
    page = request.args.get("page", 1, type=int)
    page_size = request.args.get("pageSize", 10, type=int)

    sql = "SELECT * FROM students"
    count_sql = "SELECT COUNT(*) FROM students"
    params = []
    if keyword:
        cond = " WHERE name LIKE ? OR uid LIKE ?"
        sql += cond
        count_sql += cond
        params.extend([f"%{keyword}%", f"%{keyword}%"])

    sql += " ORDER BY id DESC LIMIT ? OFFSET ?"
    offset = (page - 1) * page_size

    with connect_db() as db:
        total = db.execute(count_sql, params[:2] if keyword else []).fetchone()[0]
        rows = db.execute(sql, params + [page_size, offset]).fetchall()

    return jsonify({
        "data": {
            "total": total,
            "rows": [
                {
                    "id": row["id"],
                    "uid": row["uid"],
                    "name": row["name"],
                    "sex": row["sex"],
                    "age": row["age"],
                    "height": row["height"],
                    "weight": row["weight"],
                    "createdAt": row["created_at"],
                }
                for row in rows
            ],
        }
    })


@app.post("/api/students")
def student_add():
    user_info, error_response = get_request_user(required=True)
    if error_response:
        return error_response
    teacher_only = ensure_teacher(user_info)
    if teacher_only:
        return teacher_only

    data = request.get_json(force=True, silent=True) or {}
    uid = (data.get("uid") or "").strip()
    name = (data.get("name") or "").strip()
    sex = data.get("sex", "男")
    age = data.get("age", "20")
    height = data.get("height", "170")
    weight = data.get("weight", "65")

    if not uid or not name:
        return jsonify({"code": 1, "msg": "学号和姓名不能为空"}), 400

    with connect_db() as db:
        try:
            db.execute(
                "INSERT INTO students (uid, name, sex, age, height, weight, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (uid, name, sex, str(age), str(height), str(weight), now_text()),
            )
        except sqlite3.IntegrityError:
            return jsonify({"code": 1, "msg": f"学号 {uid} 已存在"}), 409

    return jsonify({"code": 0, "msg": "新增成功"})


@app.put("/api/students")
def student_edit():
    user_info, error_response = get_request_user(required=True)
    if error_response:
        return error_response
    teacher_only = ensure_teacher(user_info)
    if teacher_only:
        return teacher_only

    data = request.get_json(force=True, silent=True) or {}
    uid = (data.get("uid") or "").strip()
    name = (data.get("name") or "").strip()
    sex = data.get("sex", "男")
    age = data.get("age", "20")
    height = data.get("height", "170")
    weight = data.get("weight", "65")

    with connect_db() as db:
        db.execute(
            "UPDATE students SET name=?, sex=?, age=?, height=?, weight=? WHERE uid=?",
            (name, sex, str(age), str(height), str(weight), uid),
        )
    return jsonify({"code": 0, "msg": "修改成功"})


@app.delete("/api/students")
def student_del():
    user_info, error_response = get_request_user(required=True)
    if error_response:
        return error_response
    teacher_only = ensure_teacher(user_info)
    if teacher_only:
        return teacher_only

    uid = request.args.get("uid", "").strip()
    if not uid:
        return jsonify({"code": 1, "msg": "缺少学号"}), 400
    with connect_db() as db:
        db.execute("DELETE FROM students WHERE uid = ?", (uid,))
    return jsonify({"code": 0, "msg": "删除成功"})


@app.get("/api/dashboard")
def dashboard():
    user_info, error_response = get_request_user(required=True)
    if error_response:
        return error_response

    video_sql = """
        SELECT videos.*, COUNT(history.id) AS history_count
        FROM videos
        LEFT JOIN history ON history.video_id = videos.id
    """
    video_params = []
    student_count_sql = "SELECT * FROM students"
    if user_info.get("role") == "student" and user_info.get("uid"):
        video_sql += " WHERE videos.uid = ?"
        video_params.append(user_info["uid"])
        student_count_sql = "SELECT * FROM students WHERE uid = ?"

    video_sql += " GROUP BY videos.id"
    with connect_db() as db:
        videos = db.execute(video_sql, video_params).fetchall()
        students = db.execute(
            student_count_sql,
            [user_info["uid"]] if student_count_sql.endswith("uid = ?") else [],
        ).fetchall()

    total_count = sum(row["count"] for row in videos)
    score_values = [(row["avg_score"] if row["avg_score"] is not None else row["score"]) for row in videos]
    avg_score = round(sum(score_values) / max(len(score_values), 1), 1)
    excellent = sum(1 for score in score_values if score >= 85)
    sport_summary = {}
    for row in videos:
        sport_summary.setdefault(row["sport_type"], 0)
        sport_summary[row["sport_type"]] += row["count"]

    return jsonify(
        {
            "studentCount": len(students),
            "videoCount": len(videos),
            "totalCount": total_count,
            "avgScore": avg_score,
            "excellentRate": round(excellent / max(len(videos), 1) * 100),
            "analysisCount": sum(1 for row in videos if row["history_count"] > 0),
            "demoCount": sum(1 for row in videos if row["history_count"] == 0),
            "mlReady": MODEL_PATH.exists(),
            "sportSummary": [
                {
                    "type": sport,
                    "label": SPORT_LABELS.get(sport, sport),
                    "count": count,
                }
                for sport, count in sport_summary.items()
            ],
        }
    )


@app.get("/api/ml/summary")
def ml_summary():
    action_metrics = load_metrics(MODEL_METRICS_PATH)
    quality_metrics = load_metrics(QUALITY_MODEL_METRICS_PATH)
    if not action_metrics and not quality_metrics:
        return jsonify(
            {
                "ready": False,
                "message": "尚未训练模型，请先运行 download_dataset.py / feature_extract.py / train_model.py",
            }
        )
    return jsonify(
        {
            "ready": True,
            "action": action_metrics,
            "quality": quality_metrics,
        }
    )


@app.get("/api/data/summary")
def data_summary():
    return jsonify(
        {
            "datasetLabelRows": count_csv_rows(DATASET_LABEL_CSV),
            "datasetQualityRows": count_csv_rows(DATASET_QUALITY_CSV),
            "trainFeatureRows": count_csv_rows(TRAIN_FEATURES_CSV),
            "testFeatureRows": count_csv_rows(TEST_FEATURES_CSV),
            "trainQualityFeatureRows": count_csv_rows(TRAIN_QUALITY_FEATURES_CSV),
            "testQualityFeatureRows": count_csv_rows(TEST_QUALITY_FEATURES_CSV),
            "actionModelReady": MODEL_PATH.exists(),
            "qualityModelReady": QUALITY_MODEL_METRICS_PATH.exists(),
        }
    )


@app.get("/api/videos")
def videos():
    user_info, error_response = get_request_user(required=True)
    if error_response:
        return error_response

    keyword = request.args.get("keyword", "").strip()
    sport_type = request.args.get("type", "").strip()
    page = request.args.get("page", 1, type=int)
    page_size = request.args.get("pageSize", 20, type=int)

    sql = """
        SELECT videos.*, COUNT(history.id) AS history_count
        FROM videos
        LEFT JOIN history ON history.video_id = videos.id
        WHERE 1=1
    """
    count_sql = """
        SELECT COUNT(*) FROM (
            SELECT videos.id FROM videos
            LEFT JOIN history ON history.video_id = videos.id
            WHERE 1=1
    """
    params = []
    if user_info.get("role") == "student" and user_info.get("uid"):
        sql += " AND videos.uid = ?"
        count_sql += " AND videos.uid = ?"
        params.append(user_info["uid"])
    if keyword:
        cond = " AND (videos.student_name LIKE ? OR videos.filename LIKE ? OR videos.uid LIKE ?)"
        sql += cond
        count_sql += cond
        params.extend([f"%{keyword}%", f"%{keyword}%", f"%{keyword}%"])
    if sport_type:
        cond = " AND videos.sport_type = ?"
        sql += cond
        count_sql += cond
        params.append(sport_type)
    sql += " GROUP BY videos.id ORDER BY videos.id DESC LIMIT ? OFFSET ?"
    count_sql += " GROUP BY videos.id) AS sub"
    offset = (page - 1) * page_size

    with connect_db() as db:
        total = db.execute(count_sql, params[:]).fetchone()[0]
        rows = db.execute(sql, params + [page_size, offset]).fetchall()

    return jsonify({
        "data": {
            "total": total,
            "list": [row_to_video(row) for row in rows],
        }
    })


@app.post("/api/upload")
def upload_video():
    user_info, error_response = get_request_user(required=True)
    if error_response:
        return error_response

    file = request.files.get("file")
    if not file:
        return jsonify({"error": "请上传视频文件"}), 400
    validation_error = validate_upload_file(file, request.content_length)
    if validation_error:
        return jsonify({"code": 1, "msg": validation_error}), 400

    selected_sport_type = request.form.get("sportType", "").strip()
    uid = request.form.get("uid", "S24050101")
    student_name = request.form.get("studentName", "陈怀豪")
    if user_info.get("role") == "student":
        uid = user_info.get("uid") or uid
        student_name = user_info.get("name") or student_name
    original_filename = Path(file.filename).name
    saved_filename = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{original_filename}"
    save_path = UPLOAD_DIR / saved_filename
    file.save(save_path)

    if not MODEL_PATH.exists():
        return jsonify({"error": "动作识别模型不存在，请先训练模型"}), 500

    try:
        from backend.ml_predict import analyze_video_file

        action_predictor, quality_predictor = get_runtime_predictors()
        analyze_start = time.perf_counter()
        result = analyze_video_file(
            save_path,
            predictor=action_predictor,
            quality_predictor=quality_predictor,
            max_frames=0,
            expected_sport=selected_sport_type if selected_sport_type in SPORT_LABELS else None,
            render_annotated=True,
        )
        analyze_seconds = round(time.perf_counter() - analyze_start, 4)
    except Exception as error:
        return jsonify({"error": f"ML 视频分析失败：{error}"}), 500

    predicted_label = result["predicted_label"] or selected_sport_type or "unknown"
    sport_type = predicted_label if predicted_label != "unknown" else selected_sport_type or "unknown"
    count = result["count"]
    avg_confidence = result["avg_confidence"]
    model_accuracy = result["model_accuracy"]
    model_name = result["model_name"]
    avg_score = result["avg_score"]
    score = avg_score
    history_rows = result.get("history_rows", [])
    annotated_path = result.get("annotated_path")
    status = "ML已分析"

    with connect_db() as db:
        cursor = db.execute(
            """
            INSERT INTO videos
            (uid, student_name, sport_type, filename, path, count, score, model_name, model_accuracy, avg_confidence,
             predicted_label, avg_score, source_url, annotated_path, duration, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                uid,
                student_name,
                sport_type,
                original_filename,
                str(save_path.relative_to(BASE_DIR)).replace("\\", "/"),
                count,
                score,
                model_name,
                model_accuracy,
                avg_confidence,
                predicted_label,
                avg_score,
                "本地上传",
                annotated_path,
                "00:30",
                status,
                now_text(),
            ),
        )
        video_id = cursor.lastrowid
        if history_rows:
            db.executemany(
                """
                INSERT INTO history
                (video_id, frame_no, frame_score, defect_types, knee_offset, torso_drop, hip_depth, quality_label, quality_confidence, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        video_id,
                        row["frame_no"],
                        row["frame_score"],
                        row["defect_types"],
                        row["knee_offset"],
                        row["torso_drop"],
                        row["hip_depth"],
                        row["quality_label"],
                        row["quality_confidence"],
                        now_text(),
                    )
                    for row in history_rows
                ],
            )
    return jsonify(
        {
            "ok": True,
            "message": "上传并分析完成",
            "videoId": video_id,
            "count": count,
            "score": score,
            "avgScore": avg_score,
            "annotatedVideoUrl": build_video_url(annotated_path),
            "predictedLabel": predicted_label,
            "modelAccuracy": model_accuracy,
            "avgConfidence": avg_confidence,
            "frames": result.get("frames", 0),
            "avgFps": result.get("avg_fps", 0.0),
            "analyzeSeconds": analyze_seconds,
        }
    )


@app.post("/api/videos/<int:video_id>/score")
def score_video(video_id: int):
    user_info, error_response = get_request_user(required=True)
    if error_response:
        return error_response
    teacher_only = ensure_teacher(user_info)
    if teacher_only:
        return teacher_only

    with connect_db() as db:
        row = db.execute("SELECT avg_score FROM videos WHERE id = ?", (video_id,)).fetchone()
        score = float(row["avg_score"]) if row and row["avg_score"] is not None else 0.0
        db.execute("UPDATE videos SET score = ?, status = ? WHERE id = ?", (score, "已评分", video_id))
    return jsonify({"ok": True, "score": score, "message": "AI 质量评分完成"})


@app.get("/api/videos/<int:video_id>/history")
def video_history(video_id: int):
    user_info, error_response = get_request_user(required=True)
    if error_response:
        return error_response

    with connect_db() as db:
        owner_row = db.execute("SELECT uid FROM videos WHERE id = ?", (video_id,)).fetchone()
        if not owner_row:
            return jsonify({"code": 404, "msg": "视频不存在"}), 404
        if user_info.get("role") == "student" and owner_row["uid"] != user_info.get("uid"):
            return jsonify({"code": 403, "msg": "仅可查看自己的训练记录"}), 403
        rows = db.execute(
            """
            SELECT frame_no, frame_score, defect_types, knee_offset, torso_drop, hip_depth, quality_label, quality_confidence, created_at
            FROM history
            WHERE video_id = ?
            ORDER BY frame_no ASC
            """,
            (video_id,),
        ).fetchall()
    return jsonify(
        [{
            "frameNo": row["frame_no"],
            "score": row["frame_score"],
            "frameScore": row["frame_score"],
            "defectTypes": row["defect_types"],
            "kneeOffset": row["knee_offset"],
            "torsoDrop": row["torso_drop"],
            "hipDepth": row["hip_depth"],
            "qualityLabel": row["quality_label"],
            "confidence": row["quality_confidence"],
            "qualityConfidence": row["quality_confidence"],
            "createdAt": row["created_at"],
        } for row in rows]
    )


@app.delete("/api/videos/<int:video_id>")
def delete_video(video_id: int):
    user_info, error_response = get_request_user(required=True)
    if error_response:
        return error_response
    teacher_only = ensure_teacher(user_info)
    if teacher_only:
        return teacher_only

    with connect_db() as db:
        db.execute("DELETE FROM history WHERE video_id = ?", (video_id,))
        db.execute("DELETE FROM videos WHERE id = ?", (video_id,))
    return jsonify({"ok": True, "message": "训练记录已删除"})


@app.get("/assets/<path:filename>")
def assets(filename: str):
    if FRONT_DIST_PATH:
        frontend_asset = FRONT_DIST_PATH / "assets" / filename
        if frontend_asset.exists() and frontend_asset.is_file():
            return send_from_directory(FRONT_DIST_PATH / "assets", filename)
    return send_from_directory(BASE_DIR / "assets", filename)


@app.get("/media/<path:filename>")
def media(filename: str):
    return send_from_directory(BASE_DIR / "assets", filename)


@app.get("/uploads/<path:filename>")
def uploads(filename: str):
    return send_from_directory(UPLOAD_DIR, filename)


@app.get("/outputs/<path:filename>")
def outputs(filename: str):
    return send_from_directory(OUTPUT_DIR, filename)


# Vue 构建产物的静态文件路径（必须在 SPA fallback 之前）
@app.get("/js/<path:filename>")
def vue_js(filename: str):
    if FRONT_DIST_PATH:
        return send_from_directory(FRONT_DIST_PATH / "js", filename)
    return {"error": "Not Found"}, 404


@app.get("/css/<path:filename>")
def vue_css(filename: str):
    if FRONT_DIST_PATH:
        return send_from_directory(FRONT_DIST_PATH / "css", filename)
    return {"error": "Not Found"}, 404


@app.get("/fonts/<path:filename>")
def vue_fonts(filename: str):
    if FRONT_DIST_PATH:
        return send_from_directory(FRONT_DIST_PATH / "fonts", filename)
    return {"error": "Not Found"}, 404


@app.get("/favicon.ico")
def favicon():
    if FRONT_DIST_PATH:
        return send_from_directory(FRONT_DIST_PATH, "favicon.ico")
    return "", 204

# SPA 路由回退：非 API / 非静态资源的路径统一返回 index.html
@app.get("/<path:path>")
def spa_fallback(path: str):
    """Vue Router history 模式回退 — 对于未知路径返回前端入口"""
    excluded = ("api/", "assets/", "uploads/", "outputs/", "static/", "health", "media/")
    # 前端静态文件直接服务（js/css/fonts 已在专门路由中处理）
    if FRONT_DIST_PATH:
        candidate = FRONT_DIST_PATH / path
        if candidate.exists() and candidate.is_file():
            return send_from_directory(FRONT_DIST_PATH, path)
    # 已知后端路径不命中时返回 404
    if path.startswith(excluded):
        return {"error": "Not Found"}, 404
    if FRONT_DIST_PATH and (FRONT_DIST_PATH / "index.html").exists():
        return send_from_directory(FRONT_DIST_PATH, "index.html")
    if FRONT_DIST and (FRONT_DIST / "index.html").exists():
        return send_from_directory(FRONT_DIST, "index.html")
    if VUE_DIST_DIR.exists():
        return send_from_directory(VUE_DIST_DIR, "index.html")
    return send_from_directory(FRONTEND_DIR, "index.html")


init_database()
_runtime_metrics["startup_total_load_seconds"] = round(time.perf_counter() - BOOTSTRAP_STARTED_AT, 4)

if __name__ == "__main__":
    debug_mode = os.getenv("APP_DEBUG", "0").strip().lower() in {"1", "true", "yes", "on"}
    app.run(host="127.0.0.1", port=5000, debug=debug_mode, use_reloader=debug_mode)
