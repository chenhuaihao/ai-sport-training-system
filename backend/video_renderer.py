from __future__ import annotations

from pathlib import Path
from typing import Any

import cv2
import mediapipe as mp
import numpy as np
from PIL import Image, ImageDraw, ImageFont


BASE_DIR = Path(__file__).resolve().parents[1]
ANNOTATED_DIR = BASE_DIR / "outputs" / "annotated"
VISIBILITY_THRESHOLD = 0.35

ACTION_LABELS = {
    "pull-up": "引体向上",
    "push-up": "俯卧撑",
    "sit-up": "仰卧起坐",
    "walk": "步行",
    "squat": "深蹲",
    "jump": "开合跳",
    "unknown": "未知动作",
}

DEFECT_DISPLAY = {
    "起身不到位": "起身不足",
}


def default_annotated_path(video_path: str | Path) -> Path:
    source_path = Path(video_path)
    ANNOTATED_DIR.mkdir(parents=True, exist_ok=True)
    return ANNOTATED_DIR / f"{source_path.stem}_ai_annotated.webm"


def _font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    font_candidates = [
        Path("C:/Windows/Fonts/msyh.ttc"),
        Path("C:/Windows/Fonts/simhei.ttf"),
        Path("C:/Windows/Fonts/simsun.ttc"),
    ]
    for font_path in font_candidates:
        if font_path.exists():
            return ImageFont.truetype(str(font_path), size=size)
    return ImageFont.load_default()


def _score_color(score: float | None) -> tuple[int, int, int, int]:
    if score is None:
        return (148, 163, 184, 255)
    if score >= 85:
        return (52, 211, 153, 255)
    if score >= 70:
        return (250, 204, 21, 255)
    return (248, 113, 113, 255)


def _percent(value: float | None) -> str:
    if value is None:
        return "-"
    return f"{float(value) * 100:.1f}%"


def _display_defects(defects: list[str] | None) -> list[str]:
    if not defects:
        return ["标准"]
    return [DEFECT_DISPLAY.get(defect, defect) for defect in defects]


class AnnotatedVideoWriter:
    def __init__(self, output_path: str | Path, fps: float, width: int, height: int, max_width: int = 960) -> None:
        self.output_path = Path(output_path)
        self.output_path.parent.mkdir(parents=True, exist_ok=True)

        safe_fps = float(fps) if fps and fps > 0 else 25.0
        scale = min(1.0, max_width / max(width, 1))
        output_width = max(2, int(width * scale) // 2 * 2)
        output_height = max(2, int(height * scale) // 2 * 2)

        self.width = output_width
        self.height = output_height
        self.writer = cv2.VideoWriter(
            str(self.output_path),
            cv2.VideoWriter_fourcc(*"VP80"),
            safe_fps,
            (self.width, self.height),
        )
        if not self.writer.isOpened():
            fallback_path = self.output_path.with_suffix(".mp4")
            self.output_path = fallback_path
            self.writer = cv2.VideoWriter(
                str(self.output_path),
                cv2.VideoWriter_fourcc(*"mp4v"),
                safe_fps,
                (self.width, self.height),
            )
        if not self.writer.isOpened():
            raise RuntimeError("AI 标注视频写入器初始化失败")

        self.title_font = _font(24)
        self.main_font = _font(20)
        self.small_font = _font(16)

    def write(self, frame: np.ndarray, landmarks: Any | None, state: dict[str, Any]) -> None:
        output_frame = cv2.resize(frame, (self.width, self.height), interpolation=cv2.INTER_AREA)
        if landmarks:
            self._draw_pose(output_frame, landmarks)
        self._draw_overlay(output_frame, state)
        self.writer.write(output_frame)

    def close(self) -> None:
        self.writer.release()

    def _draw_pose(self, frame: np.ndarray, landmarks: Any) -> None:
        pose_connections = mp.solutions.pose.POSE_CONNECTIONS
        for start_index, end_index in pose_connections:
            start_landmark = landmarks[start_index]
            end_landmark = landmarks[end_index]
            if start_landmark.visibility < VISIBILITY_THRESHOLD or end_landmark.visibility < VISIBILITY_THRESHOLD:
                continue
            start_point = (int(start_landmark.x * self.width), int(start_landmark.y * self.height))
            end_point = (int(end_landmark.x * self.width), int(end_landmark.y * self.height))
            cv2.line(frame, start_point, end_point, (65, 255, 160), 3)

        for landmark in landmarks:
            if landmark.visibility < VISIBILITY_THRESHOLD:
                continue
            center = (int(landmark.x * self.width), int(landmark.y * self.height))
            cv2.circle(frame, center, 4, (0, 240, 255), -1)
            cv2.circle(frame, center, 7, (0, 0, 0), 1)

    def _draw_overlay(self, frame: np.ndarray, state: dict[str, Any]) -> None:
        image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)).convert("RGBA")
        overlay = Image.new("RGBA", image.size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)

        action = str(state.get("action") or "unknown")
        action_label = ACTION_LABELS.get(action, action)
        count = int(state.get("count") or 0)
        frame_score = state.get("frame_score")
        avg_score = state.get("avg_score")
        action_confidence = state.get("action_confidence")
        quality_confidence = state.get("quality_confidence")
        base_score = state.get("base_score")
        penalty_score = state.get("penalty_score")
        defects = _display_defects(state.get("defects") or [])
        stage = str(state.get("stage") or "识别中")

        panel_width = min(520, self.width - 28)
        draw.rounded_rectangle((16, 16, panel_width, 218), radius=18, fill=(3, 8, 23, 210))
        draw.text((34, 28), "AI运动质量评估", font=self.title_font, fill=(125, 247, 212, 255))
        draw.text((34, 66), f"动作：{action_label}（{action}）", font=self.main_font, fill=(241, 245, 249, 255))
        draw.text((34, 96), f"计数：{count} 次    阶段：{stage}", font=self.main_font, fill=(241, 245, 249, 255))

        score_text = "-" if frame_score is None else f"{float(frame_score):.1f}"
        avg_text = "-" if avg_score is None else f"{float(avg_score):.1f}"
        draw.text((34, 126), f"实时分数：{score_text}    平均分：{avg_text}", font=self.main_font, fill=_score_color(frame_score))
        draw.text(
            (34, 156),
            f"动作置信度：{_percent(action_confidence)}    质量置信度：{_percent(quality_confidence)}",
            font=self.small_font,
            fill=(203, 213, 225, 255),
        )
        penalty_text = "-" if penalty_score is None else f"-{float(penalty_score):.1f}"
        base_text = "-" if base_score is None else f"{float(base_score):.1f}"
        draw.text(
            (34, 184),
            f"阶梯扣分：基础 {base_text}，瑕疵扣分 {penalty_text}",
            font=self.small_font,
            fill=(226, 232, 240, 255),
        )

        alert_width = min(360, self.width - 36)
        alert_left = max(16, self.width - alert_width - 16)
        alert_height = 82 + max(1, len(defects[:3])) * 30
        alert_fill = (69, 10, 10, 220) if defects != ["标准"] else (6, 78, 59, 210)
        alert_title = "姿态错误提示" if defects != ["标准"] else "姿态标准"
        draw.rounded_rectangle(
            (alert_left, 16, self.width - 16, 16 + alert_height),
            radius=18,
            fill=alert_fill,
        )
        draw.text((alert_left + 18, 30), alert_title, font=self.title_font, fill=(255, 255, 255, 255))
        for index, defect in enumerate(defects[:3]):
            prefix = "状态：" if defect == "标准" else "问题："
            draw.text(
                (alert_left + 20, 70 + index * 30),
                f"{prefix}{defect}",
                font=self.main_font,
                fill=(254, 226, 226, 255) if defect != "标准" else (187, 247, 208, 255),
            )

        footer_top = self.height - 48
        draw.rounded_rectangle((16, footer_top, self.width - 16, self.height - 14), radius=14, fill=(15, 23, 42, 190))
        draw.text(
            (32, footer_top + 8),
            "画面已实时渲染：骨架关键点 / 0~100评分 / 错误文字提示 / 动作计数",
            font=self.small_font,
            fill=(226, 232, 240, 255),
        )

        composited = Image.alpha_composite(image, overlay).convert("RGB")
        frame[:, :, :] = cv2.cvtColor(np.array(composited), cv2.COLOR_RGB2BGR)
