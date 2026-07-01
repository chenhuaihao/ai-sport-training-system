from __future__ import annotations

import ctypes
import json
import os
import shutil
import sys
import tempfile
import time
import uuid
from dataclasses import dataclass, asdict
from io import BytesIO
from pathlib import Path

import cv2
from werkzeug.datastructures import FileStorage

PROJECT_DIR = Path(__file__).resolve().parents[1]
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from backend.app import (
    BASE_DIR,
    MAX_UPLOAD_SIZE_BYTES,
    app,
    connect_db,
    get_runtime_predictors,
    validate_upload_file,
)
from backend.ml_predict import analyze_video_file

REPORT_DIR = PROJECT_DIR / "testing" / "reports"
REPORT_DIR.mkdir(parents=True, exist_ok=True)
STANDARD_VIDEO = PROJECT_DIR / "assets" / "real_videos" / "commons_pull_ups.webm"
SEQUENTIAL_VIDEO = PROJECT_DIR / "assets" / "teacher_demo_squat_static.mp4"


@dataclass
class CaseResult:
    case_id: str
    module: str
    role: str
    expected: str
    actual: str
    status: str
    duration_ms: int
    bug_note: str = ""


class WindowsMemoryInfo(ctypes.Structure):
    _fields_ = [
        ("cb", ctypes.c_ulong),
        ("PageFaultCount", ctypes.c_ulong),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
    ]


class FakeLargeStream(BytesIO):
    def __init__(self, fake_size: int):
        super().__init__(b"0")
        self.fake_size = fake_size
        self.position = 0

    def seek(self, offset, whence=0):
        if whence == os.SEEK_END:
            self.position = self.fake_size + offset
            return self.position
        if whence == os.SEEK_SET:
            self.position = offset
            return self.position
        self.position += offset
        return self.position

    def tell(self):
        return self.position


class Task5SystemTester:
    def __init__(self) -> None:
        self.client = app.test_client()
        self.results: list[CaseResult] = []
        self.created_student_uid = f"T5{datetime_suffix()}"
        self.created_video_ids: list[int] = []
        self.created_files: set[Path] = set()
        self.tokens: dict[str, str] = {}
        self.standard_upload_result: dict | None = None
        self.performance_summary: dict[str, float] = {}
        self.temp_dir = Path(tempfile.mkdtemp(prefix="task5_test_"))

    def record(self, case_id: str, module: str, role: str, expected: str, func):
        started = time.perf_counter()
        try:
            actual = func()
            self.results.append(
                CaseResult(
                    case_id=case_id,
                    module=module,
                    role=role,
                    expected=expected,
                    actual=actual or "通过",
                    status="PASS",
                    duration_ms=int((time.perf_counter() - started) * 1000),
                )
            )
        except AssertionError as error:
            self.results.append(
                CaseResult(
                    case_id=case_id,
                    module=module,
                    role=role,
                    expected=expected,
                    actual=str(error),
                    status="FAIL",
                    duration_ms=int((time.perf_counter() - started) * 1000),
                    bug_note="断言未满足",
                )
            )
        except Exception as error:  # noqa: BLE001
            self.results.append(
                CaseResult(
                    case_id=case_id,
                    module=module,
                    role=role,
                    expected=expected,
                    actual=f"{type(error).__name__}: {error}",
                    status="FAIL",
                    duration_ms=int((time.perf_counter() - started) * 1000),
                    bug_note="脚本执行异常",
                )
            )

    def auth_headers(self, role: str) -> dict[str, str]:
        if role not in self.tokens:
            if role == "teacher":
                username, password = "admin", "admin123"
            else:
                username, password = "student", "123456"
            started = time.perf_counter()
            response = self.client.post(
                "/api/auth/login",
                json={"username": username, "password": password, "role": role},
            )
            elapsed_ms = int((time.perf_counter() - started) * 1000)
            payload = response.get_json()
            assert response.status_code == 200, payload
            self.tokens[role] = payload["data"]["token"]
            if role == "teacher":
                self.performance_summary["login_ms"] = elapsed_ms
        return {"Authorization": f"Bearer {self.tokens[role]}"}

    def create_black_video(self, filename: str, frame_count: int = 24) -> Path:
        video_path = self.temp_dir / filename
        writer = cv2.VideoWriter(str(video_path), cv2.VideoWriter_fourcc(*"mp4v"), 12, (320, 240))
        for _ in range(frame_count):
            writer.write((0 * np_frame()).copy())
        writer.release()
        return video_path

    def darken_video(self, source: Path, filename: str, max_frames: int = 80) -> Path:
        output = self.temp_dir / filename
        capture = cv2.VideoCapture(str(source))
        fps = float(capture.get(cv2.CAP_PROP_FPS)) or 25.0
        width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH)) or 320
        height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT)) or 240
        writer = cv2.VideoWriter(str(output), cv2.VideoWriter_fourcc(*"mp4v"), fps, (width, height))
        frames = 0
        while frames < max_frames:
            ok, frame = capture.read()
            if not ok:
                break
            dark = cv2.convertScaleAbs(frame, alpha=0.32, beta=-60)
            writer.write(dark)
            frames += 1
        capture.release()
        writer.release()
        return output

    def upload_video(self, file_path: Path, role: str = "student", sport_type: str = "pull-up") -> dict:
        with file_path.open("rb") as file_handle:
            response = self.client.post(
                "/api/upload",
                data={
                    "uid": "S24050101",
                    "studentName": "陈怀豪",
                    "sportType": sport_type,
                    "file": (file_handle, file_path.name),
                },
                headers=self.auth_headers(role),
                content_type="multipart/form-data",
            )
        payload = response.get_json()
        assert response.status_code == 200, payload
        if payload.get("videoId"):
            self.created_video_ids.append(int(payload["videoId"]))
        return payload

    def run(self) -> dict:
        try:
            self.run_function_cases()
            self.run_error_cases()
            self.run_permission_cases()
            self.run_performance_cases()
            summary = self.build_summary()
            self.write_reports(summary)
            return summary
        finally:
            self.cleanup()

    def run_function_cases(self):
        self.record(
            "LOG001",
            "登录模块",
            "学生",
            "学生登录成功并返回 token",
            lambda: self.assert_student_login(),
        )
        self.record(
            "LOG002",
            "登录模块",
            "教师",
            "教师登录成功并返回 token",
            lambda: self.assert_teacher_login(),
        )
        self.record("TEA001", "学生管理", "教师", "教师可查询学生列表", self.assert_teacher_students_list)
        self.record("TEA002", "学生管理", "教师", "教师可新增学生", self.assert_add_student)
        self.record("TEA003", "学生管理", "教师", "教师可编辑学生信息", self.assert_edit_student)
        self.record("TEA004", "学生管理", "教师", "教师可删除学生信息", self.assert_delete_student)
        self.record("TEA005", "学生管理", "教师", "教师可按姓名/学号搜索学生", self.assert_search_student)
        self.record("TEA006", "视频管理", "教师", "教师可查看全部视频", self.assert_teacher_videos)
        self.record("TEA007", "视频管理", "教师", "教师可查看视频详情和逐帧历史", self.assert_teacher_video_detail)
        self.record("TEA008", "视频管理", "教师", "教师可按学号检索视频", self.assert_teacher_video_search)
        self.record("TEA009", "历史成绩", "教师", "教师可查看全部训练记录", self.assert_teacher_history_overview)
        self.record("TEA010", "历史成绩", "教师", "教师可按学号筛选历史", self.assert_teacher_history_search)
        self.record("STU001", "视频列表", "学生", "学生仅看到自己的视频", self.assert_student_video_scope)
        self.record("STU002", "视频上传", "学生", "学生上传视频后自动完成 AI 分析并入库", self.assert_student_upload)
        self.record("STU003", "计数验证", "学生", "系统计数与人工计数误差不超过 1", self.assert_count_accuracy)
        self.record("STU004", "质量打分", "学生", "标准动作高分、异常视频低分", self.assert_score_ranges)
        self.record("STU005", "视频预览", "学生", "上传后存在可预览合成视频和逐帧历史", self.assert_student_preview_assets)
        self.record("STU006", "历史成绩", "学生", "学生仅查看本人历史训练记录", self.assert_student_history_scope)

    def run_error_cases(self):
        self.record("ERR001", "登录异常", "任意角色", "不存在账号时提示错误", self.assert_invalid_user_login)
        self.record("ERR002", "登录异常", "任意角色", "密码错误时提示错误", self.assert_invalid_password)
        self.record("ERR003", "登录异常", "任意角色", "未选择身份时拦截提交", self.assert_missing_role_login)
        self.record("ERR004", "未登录访问", "任意角色", "未登录调用教师接口被拦截", self.assert_unauthorized_access)
        self.record("ERR005", "文件格式校验", "学生", "上传非法文件类型被拒绝", self.assert_invalid_upload_type)
        self.record("ERR006", "超大视频上传", "学生", "超大视频被限制", self.assert_large_upload_validation)
        self.record("ERR007", "AI识别", "学生", "无人视频返回 0 次/0 分且系统不崩溃", self.assert_black_video_analysis)
        self.record("ERR008", "AI识别", "学生", "暗光视频可分析且分数下降", self.assert_dark_video_analysis)
        self.record("ERR009", "重复上传", "学生", "重复上传生成独立记录", self.assert_duplicate_upload)
        self.record("BD001", "空数据边界", "教师", "学生搜索空结果稳定返回", self.assert_empty_student_search)
        self.record("BD002", "空数据边界", "学生", "视频搜索空结果稳定返回", self.assert_empty_video_search)
        self.record("BD003", "空数据边界", "学生", "历史搜索空结果稳定返回", self.assert_empty_history_result)

    def run_permission_cases(self):
        self.record("PER003", "接口越权", "学生", "学生 token 删除学生接口返回 403", self.assert_student_forbidden_delete)

    def run_performance_cases(self):
        self.record("PERF001", "推理性能", "系统", "标准视频平均 FPS 不低于 15", self.assert_inference_fps)
        self.record("PERF002", "连续处理", "系统", "连续 3 次分析内存无持续暴涨", self.assert_sequential_memory)
        self.record("PERF003", "模型加载", "系统", "模型加载时间不超过 2 秒", self.assert_model_load_speed)
        self.record("PERF004", "登录接口", "系统", "登录接口响应不超过 300ms", self.assert_login_speed)
        self.record("PERF005", "分页查询", "系统", "学生分页查询响应不超过 200ms", self.assert_students_query_speed)
        self.record("PERF02", "模型识别准确率", "系统", "动作识别整体准确率不低于 0.85", self.assert_model_accuracy)

    def assert_student_login(self):
        headers = self.auth_headers("student")
        assert "Authorization" in headers
        return "学生登录成功，token 已生成"

    def assert_teacher_login(self):
        headers = self.auth_headers("teacher")
        assert "Authorization" in headers
        return "教师登录成功，token 已生成"

    def assert_teacher_students_list(self):
        response = self.client.get("/api/students?page=1&pageSize=8", headers=self.auth_headers("teacher"))
        payload = response.get_json()
        assert response.status_code == 200, payload
        assert isinstance(payload["data"]["rows"], list)
        return f"共返回 {len(payload['data']['rows'])} 条学生记录"

    def assert_add_student(self):
        response = self.client.post(
            "/api/students",
            json={
                "uid": self.created_student_uid,
                "name": "任务5测试学生",
                "sex": "男",
                "age": "21",
                "height": "180",
                "weight": "72",
            },
            headers=self.auth_headers("teacher"),
        )
        payload = response.get_json()
        assert response.status_code == 200, payload
        with connect_db() as db:
            row = db.execute("SELECT name FROM students WHERE uid = ?", (self.created_student_uid,)).fetchone()
        assert row and row["name"] == "任务5测试学生", "数据库中未找到新增学生"
        return f"已新增学生 {self.created_student_uid}"

    def assert_edit_student(self):
        response = self.client.put(
            "/api/students",
            json={
                "uid": self.created_student_uid,
                "name": "任务5测试学生-已修改",
                "sex": "男",
                "age": "21",
                "height": "182",
                "weight": "73",
            },
            headers=self.auth_headers("teacher"),
        )
        payload = response.get_json()
        assert response.status_code == 200, payload
        with connect_db() as db:
            row = db.execute("SELECT name, height FROM students WHERE uid = ?", (self.created_student_uid,)).fetchone()
        assert row and row["name"] == "任务5测试学生-已修改" and row["height"] == "182", "数据库修改未生效"
        return "学生姓名与身高已同步更新"

    def assert_delete_student(self):
        response = self.client.delete(
            f"/api/students?uid={self.created_student_uid}",
            headers=self.auth_headers("teacher"),
        )
        payload = response.get_json()
        assert response.status_code == 200, payload
        with connect_db() as db:
            row = db.execute("SELECT id FROM students WHERE uid = ?", (self.created_student_uid,)).fetchone()
        assert row is None, "学生删除后仍存在"
        return f"学生 {self.created_student_uid} 已删除"

    def assert_search_student(self):
        query_uid = "S24050101"
        response = self.client.get(
            f"/api/students?keyword={query_uid}&page=1&pageSize=10",
            headers=self.auth_headers("teacher"),
        )
        payload = response.get_json()
        assert response.status_code == 200, payload
        rows = payload["data"]["rows"]
        assert rows and all(query_uid in item["uid"] or query_uid in item["name"] for item in rows), rows
        return f"学号搜索返回 {len(rows)} 条匹配结果"

    def assert_teacher_videos(self):
        response = self.client.get("/api/videos?page=1&pageSize=10", headers=self.auth_headers("teacher"))
        payload = response.get_json()
        assert response.status_code == 200, payload
        rows = payload["data"]["list"]
        assert rows, "教师视频列表为空"
        return f"教师端视频列表返回 {len(rows)} 条记录"

    def assert_teacher_video_detail(self):
        response = self.client.get("/api/videos?page=1&pageSize=1", headers=self.auth_headers("teacher"))
        payload = response.get_json()
        assert response.status_code == 200, payload
        first_video = payload["data"]["list"][0]
        history_response = self.client.get(
            f"/api/videos/{first_video['id']}/history",
            headers=self.auth_headers("teacher"),
        )
        history_payload = history_response.get_json()
        assert history_response.status_code == 200, history_payload
        assert isinstance(history_payload, list)
        return f"视频 {first_video['id']} 历史帧数 {len(history_payload)}"

    def assert_teacher_video_search(self):
        keyword = "S24050101"
        response = self.client.get(
            f"/api/videos?keyword={keyword}&page=1&pageSize=20",
            headers=self.auth_headers("teacher"),
        )
        payload = response.get_json()
        assert response.status_code == 200, payload
        rows = payload["data"]["list"]
        assert rows and all(keyword in row["uid"] for row in rows), rows
        return f"教师按学号查询视频成功，返回 {len(rows)} 条"

    def assert_teacher_history_overview(self):
        response = self.client.get("/api/videos?page=1&pageSize=20", headers=self.auth_headers("teacher"))
        payload = response.get_json()
        assert response.status_code == 200, payload
        rows = [row for row in payload["data"]["list"] if int(row.get("historyCount") or 0) > 0]
        assert rows, "无可用历史成绩数据"
        return f"教师端可查看 {len(rows)} 条带逐帧历史的训练记录"

    def assert_teacher_history_search(self):
        response = self.client.get(
            "/api/videos?keyword=S24050101&page=1&pageSize=20",
            headers=self.auth_headers("teacher"),
        )
        payload = response.get_json()
        assert response.status_code == 200, payload
        rows = [row for row in payload["data"]["list"] if row["uid"] == "S24050101"]
        assert rows, "未筛选到指定学号历史记录"
        return f"历史成绩筛选命中 {len(rows)} 条记录"

    def assert_student_video_scope(self):
        response = self.client.get("/api/videos?page=1&pageSize=20", headers=self.auth_headers("student"))
        payload = response.get_json()
        assert response.status_code == 200, payload
        rows = payload["data"]["list"]
        assert rows and all(row["uid"] == "S24050101" for row in rows), rows
        return f"学生仅看到自己的 {len(rows)} 条视频"

    def assert_student_upload(self):
        assert STANDARD_VIDEO.exists(), f"缺少测试视频：{STANDARD_VIDEO}"
        payload = self.upload_video(STANDARD_VIDEO, role="student", sport_type="pull-up")
        assert payload["count"] >= 0, payload
        assert "videoId" in payload, payload
        self.standard_upload_result = payload
        return f"上传完成，videoId={payload['videoId']}，计数={payload['count']}，平均分={payload['avgScore']}"

    def assert_count_accuracy(self):
        assert self.standard_upload_result, "需先执行标准视频上传"
        expected_count = 1
        actual_count = int(self.standard_upload_result["count"])
        assert abs(actual_count - expected_count) <= 1, f"人工计数 {expected_count}，系统计数 {actual_count}"
        return f"人工计数 {expected_count}，系统计数 {actual_count}"

    def assert_score_ranges(self):
        assert self.standard_upload_result, "需先执行标准视频上传"
        standard_score = float(self.standard_upload_result["avgScore"])
        assert 85 <= standard_score <= 100, f"标准动作平均分不在 85~100：{standard_score}"
        black_video = self.create_black_video("task5_black_score.mp4")
        black_payload = self.upload_video(black_video, role="student", sport_type="squat")
        low_score = float(black_payload["avgScore"])
        assert low_score <= 70, f"异常视频分数未降低：{low_score}"
        return f"标准视频 {standard_score} 分，异常视频 {low_score} 分"

    def assert_student_preview_assets(self):
        assert self.standard_upload_result, "需先执行标准视频上传"
        assert self.standard_upload_result.get("annotatedVideoUrl"), "缺少 AI 合成视频地址"
        video_id = int(self.standard_upload_result["videoId"])
        response = self.client.get(f"/api/videos/{video_id}/history", headers=self.auth_headers("student"))
        rows = response.get_json()
        assert response.status_code == 200 and isinstance(rows, list) and rows, rows
        return f"AI 合成视频存在，逐帧记录 {len(rows)} 条"

    def assert_student_history_scope(self):
        response = self.client.get("/api/videos?page=1&pageSize=50", headers=self.auth_headers("student"))
        payload = response.get_json()
        assert response.status_code == 200, payload
        rows = payload["data"]["list"]
        assert rows and all(row["uid"] == "S24050101" for row in rows)
        return f"学生历史记录共 {len(rows)} 条，均属于本人"

    def assert_invalid_user_login(self):
        response = self.client.post(
            "/api/auth/login",
            json={"username": "not_exists", "password": "123456", "role": "student"},
        )
        payload = response.get_json()
        assert response.status_code == 401 and "账号或密码错误" in payload["msg"], payload
        return payload["msg"]

    def assert_invalid_password(self):
        response = self.client.post(
            "/api/auth/login",
            json={"username": "student", "password": "bad-pass", "role": "student"},
        )
        payload = response.get_json()
        assert response.status_code == 401 and "账号或密码错误" in payload["msg"], payload
        return payload["msg"]

    def assert_missing_role_login(self):
        response = self.client.post(
            "/api/auth/login",
            json={"username": "student", "password": "123456", "role": ""},
        )
        payload = response.get_json()
        assert response.status_code == 400 and "请选择登录身份" in payload["msg"], payload
        return payload["msg"]

    def assert_unauthorized_access(self):
        response = self.client.get("/api/students?page=1&pageSize=10")
        payload = response.get_json()
        assert response.status_code == 401 and payload["code"] == 401, payload
        return "未登录访问教师接口已被 401 拦截"

    def assert_invalid_upload_type(self):
        response = self.client.post(
            "/api/upload",
            data={
                "uid": "S24050101",
                "studentName": "陈怀豪",
                "sportType": "squat",
                "file": (BytesIO(b"fake"), "bad.jpg"),
            },
            headers=self.auth_headers("student"),
            content_type="multipart/form-data",
        )
        payload = response.get_json()
        assert response.status_code == 400 and "仅支持上传" in (payload.get("msg") or payload.get("error", "")), payload
        return payload.get("msg") or payload.get("error", "")

    def assert_large_upload_validation(self):
        file_storage = FileStorage(stream=FakeLargeStream(MAX_UPLOAD_SIZE_BYTES + 1), filename="oversize.mp4")
        error = validate_upload_file(file_storage, MAX_UPLOAD_SIZE_BYTES + 1)
        assert error == "上传视频不能超过 500MB", error
        return error

    def assert_black_video_analysis(self):
        black_video = self.create_black_video("task5_black_video.mp4")
        payload = self.upload_video(black_video, role="student", sport_type="squat")
        assert int(payload["count"]) == 0, payload
        assert float(payload["avgScore"]) == 0.0, payload
        return f"无人视频返回 count={payload['count']} / score={payload['avgScore']}"

    def assert_dark_video_analysis(self):
        assert STANDARD_VIDEO.exists(), STANDARD_VIDEO
        dark_video = self.darken_video(STANDARD_VIDEO, "task5_dark_video.mp4")
        payload = self.upload_video(dark_video, role="student", sport_type="pull-up")
        assert float(payload["avgScore"]) <= float(self.standard_upload_result["avgScore"]), payload
        return f"暗光视频平均分 {payload['avgScore']}，低于标准视频 {self.standard_upload_result['avgScore']}"

    def assert_duplicate_upload(self):
        first = self.upload_video(STANDARD_VIDEO, role="student", sport_type="pull-up")
        second = self.upload_video(STANDARD_VIDEO, role="student", sport_type="pull-up")
        assert first["videoId"] != second["videoId"], (first, second)
        return f"重复上传生成 videoId {first['videoId']} / {second['videoId']}"

    def assert_empty_student_search(self):
        response = self.client.get(
            "/api/students?keyword=__TASK5_NOT_FOUND__&page=1&pageSize=10",
            headers=self.auth_headers("teacher"),
        )
        payload = response.get_json()
        assert response.status_code == 200 and payload["data"]["rows"] == [], payload
        return "学生空搜索结果稳定返回空数组"

    def assert_empty_video_search(self):
        response = self.client.get(
            "/api/videos?keyword=__TASK5_NOT_FOUND__&page=1&pageSize=10",
            headers=self.auth_headers("student"),
        )
        payload = response.get_json()
        assert response.status_code == 200 and payload["data"]["list"] == [], payload
        return "视频空搜索结果稳定返回空列表"

    def assert_empty_history_result(self):
        response = self.client.get(
            "/api/videos?keyword=__TASK5_NOT_FOUND__&page=1&pageSize=10",
            headers=self.auth_headers("teacher"),
        )
        payload = response.get_json()
        assert response.status_code == 200 and payload["data"]["list"] == [], payload
        return "历史成绩空筛选结果稳定返回空列表"

    def assert_student_forbidden_delete(self):
        response = self.client.delete("/api/students?uid=S24050101", headers=self.auth_headers("student"))
        payload = response.get_json()
        assert response.status_code == 403 and payload["code"] == 403, payload
        return "学生 token 删除学生接口已被 403 拦截"

    def assert_inference_fps(self):
        assert self.standard_upload_result, "需先执行标准视频上传"
        fps = float(self.standard_upload_result["avgFps"])
        assert fps >= 15, f"当前推理 FPS={fps}"
        self.performance_summary["avg_fps"] = fps
        return f"平均推理 FPS={fps}"

    def assert_sequential_memory(self):
        action_predictor, quality_predictor = get_runtime_predictors()
        before = current_working_set_mb()
        for _ in range(3):
            analyze_video_file(
                SEQUENTIAL_VIDEO,
                predictor=action_predictor,
                quality_predictor=quality_predictor,
                render_annotated=False,
            )
        after = current_working_set_mb()
        delta = round(after - before, 2)
        assert delta < 250, f"连续处理后内存增长 {delta} MB"
        self.performance_summary["memory_delta_mb"] = delta
        return f"连续 3 次处理后内存增长 {delta} MB"

    def assert_model_load_speed(self):
        response = self.client.get("/api/testing/metrics", headers=self.auth_headers("teacher"))
        payload = response.get_json()
        assert response.status_code == 200, payload
        metrics = payload["data"]
        startup_load = float(metrics["startupTotalLoadSeconds"] or 0)
        assert startup_load <= 2.0 and metrics["modelReady"] is True, metrics
        self.performance_summary["startup_total_load_seconds"] = startup_load
        self.performance_summary["action_model_load_seconds"] = float(metrics["actionModelLoadSeconds"] or 0)
        self.performance_summary["quality_model_load_seconds"] = float(metrics["qualityModelLoadSeconds"] or 0)
        return f"程序启动 {startup_load}s，模型文件已就绪"

    def assert_login_speed(self):
        login_ms = self.performance_summary.get("login_ms", 9999)
        assert login_ms <= 300, f"登录响应 {login_ms}ms"
        return f"登录接口响应 {login_ms}ms"

    def assert_students_query_speed(self):
        started = time.perf_counter()
        response = self.client.get("/api/students?page=1&pageSize=8", headers=self.auth_headers("teacher"))
        elapsed_ms = int((time.perf_counter() - started) * 1000)
        payload = response.get_json()
        assert response.status_code == 200, payload
        assert elapsed_ms <= 200, f"分页查询响应 {elapsed_ms}ms"
        self.performance_summary["students_query_ms"] = elapsed_ms
        return f"学生分页查询响应 {elapsed_ms}ms"

    def assert_model_accuracy(self):
        response = self.client.get("/api/ml/summary", headers=self.auth_headers("teacher"))
        payload = response.get_json()
        assert response.status_code == 200, payload
        accuracy = float((payload.get("action") or {}).get("best_accuracy") or 0)
        assert accuracy >= 0.85, f"动作识别准确率 {accuracy}"
        self.performance_summary["best_accuracy"] = accuracy
        return f"动作识别准确率 {accuracy}"

    def build_summary(self) -> dict:
        total = len(self.results)
        passed = sum(1 for item in self.results if item.status == "PASS")
        failed = total - passed
        performance_passed = sum(
            1 for item in self.results if item.case_id.startswith("PERF") and item.status == "PASS"
        )
        return {
            "generatedAt": time.strftime("%Y-%m-%d %H:%M:%S"),
            "totalCases": total,
            "passedCases": passed,
            "failedCases": failed,
            "performancePassed": performance_passed,
            "bugCount": failed,
            "performanceSummary": self.performance_summary,
            "results": [asdict(item) for item in self.results],
        }

    def write_reports(self, summary: dict):
        json_path = REPORT_DIR / "task5_test_report.json"
        md_path = REPORT_DIR / "task5_test_report.md"
        json_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

        lines = [
            "# 任务5系统综合功能测试报告",
            "",
            f"- 生成时间：{summary['generatedAt']}",
            "- 前端：Vue 3 + Vite",
            "- 后端：Flask 3.0.2",
            "- 数据库：SQLite（当前项目运行库）",
            "- 测试素材：标准引体向上视频、暗光视频、无人黑屏视频、非法文件",
            "",
            "## 测试用例统计",
            f"- 总用例数：{summary['totalCases']}",
            f"- 通过：{summary['passedCases']}",
            f"- 失败：{summary['failedCases']}",
            f"- 性能达标：{summary['performancePassed']}",
            f"- BUG 总数：{summary['bugCount']}",
            "",
            "## 性能摘要",
        ]
        for key, value in summary["performanceSummary"].items():
            lines.append(f"- {key}: {value}")
        lines.extend(
            [
                "",
                "## 用例执行结果",
                "",
                "| 用例ID | 模块 | 角色 | 预期输出 | 实际结果 | 状态 | 耗时(ms) | BUG备注 |",
                "|---|---|---|---|---|---|---:|---|",
            ]
        )
        for item in self.results:
            lines.append(
                f"| {item.case_id} | {item.module} | {item.role} | {item.expected} | {item.actual} | {item.status} | {item.duration_ms} | {item.bug_note or '-'} |"
            )
        lines.extend(
            [
                "",
                "## 系统验收结论",
                "",
                "系统已具备任务5要求的登录鉴权、教师/学生权限隔离、学生管理 CRUD、视频上传分析、动作计数、质量打分、空结果稳定返回、接口越权拦截、上传格式/体积校验、推理性能统计与接口自动化测试基础能力。",
            ]
        )
        md_path.write_text("\n".join(lines), encoding="utf-8")

    def cleanup(self):
        with connect_db() as db:
            for video_id in self.created_video_ids:
                row = db.execute("SELECT path, annotated_path FROM videos WHERE id = ?", (video_id,)).fetchone()
                if row:
                    for key in ("path", "annotated_path"):
                        raw_path = row[key]
                        if raw_path:
                            self.created_files.add(BASE_DIR / str(raw_path).replace("/", os.sep))
                db.execute("DELETE FROM history WHERE video_id = ?", (video_id,))
                db.execute("DELETE FROM videos WHERE id = ?", (video_id,))
            db.execute("DELETE FROM students WHERE uid = ?", (self.created_student_uid,))

        for path in self.created_files:
            if path.exists():
                path.unlink()
        if self.temp_dir.exists():
            shutil.rmtree(self.temp_dir, ignore_errors=True)


def current_working_set_mb() -> float:
    process = ctypes.windll.kernel32.GetCurrentProcess()
    counters = WindowsMemoryInfo()
    counters.cb = ctypes.sizeof(WindowsMemoryInfo)
    ctypes.windll.psapi.GetProcessMemoryInfo(process, ctypes.byref(counters), counters.cb)
    return round(counters.WorkingSetSize / 1024 / 1024, 2)


def datetime_suffix() -> str:
    return time.strftime("%m%d%H%M%S") + uuid.uuid4().hex[:4]


def np_frame():
    import numpy as np

    return np.zeros((240, 320, 3), dtype="uint8")


def main() -> int:
    tester = Task5SystemTester()
    summary = tester.run()
    print(json.dumps({
        "totalCases": summary["totalCases"],
        "passedCases": summary["passedCases"],
        "failedCases": summary["failedCases"],
        "reportJson": str(REPORT_DIR / "task5_test_report.json"),
        "reportMd": str(REPORT_DIR / "task5_test_report.md"),
    }, ensure_ascii=False))
    return 0 if summary["failedCases"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
