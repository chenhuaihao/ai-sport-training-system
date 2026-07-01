import argparse
import math
import os
import sys
import time
import warnings
from pathlib import Path

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")
os.environ.setdefault("GLOG_minloglevel", "2")
warnings.filterwarnings("ignore", message="SymbolDatabase.GetPrototype() is deprecated.*")
warnings.filterwarnings("ignore", category=UserWarning, module="google.protobuf.symbol_database")

import cv2
import mediapipe as mp
import numpy as np

BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from backend.ml_predict import FrameActionPredictor, FrameQualityPredictor, SlidingWindowCounter, ScoreSmoother
from backend.ml_utils import MODEL_PATH, normalize_landmark_features
from backend.score_calc import calculate_quality_score


VISIBILITY_THRESHOLD = 0.5
HIGHLIGHT_LANDMARKS = {
    "LEFT_SHOULDER": ((0, 255, 255), 8),
    "RIGHT_SHOULDER": ((0, 255, 255), 8),
    "LEFT_HIP": ((255, 0, 255), 8),
    "RIGHT_HIP": ((255, 0, 255), 8),
    "LEFT_KNEE": ((0, 165, 255), 8),
    "RIGHT_KNEE": ((0, 165, 255), 8),
}
SPORT_SPECS = {
    "pullup": {
        "label": "Pull-up",
        "joint": "LEFT_ELBOW",
        "down_angle": 70,
        "up_angle": 150,
        "down_stage": "pull",
        "up_stage": "hang",
        "tip": "Elbow flexion learned by ML or counted by elbow phase",
    },
    "pushup": {
        "label": "Push-up",
        "joint": "LEFT_ELBOW",
        "down_angle": 90,
        "up_angle": 160,
        "down_stage": "down",
        "up_stage": "up",
        "tip": "Elbow bend <=90 then straighten >=160",
    },
    "squat": {
        "label": "Squat",
        "joint": "LEFT_KNEE",
        "down_angle": 100,
        "up_angle": 160,
        "down_stage": "down",
        "up_stage": "up",
        "tip": "Knee bend <=100 then stand >=160",
    },
    "curl": {
        "label": "Barbell Curl",
        "joint": "LEFT_ELBOW",
        "down_angle": 50,
        "up_angle": 155,
        "down_stage": "contract",
        "up_stage": "extend",
        "tip": "Elbow curl <=50 then extend >=155",
    },
    "legraise": {
        "label": "Leg Raise",
        "joint": "LEFT_HIP",
        "down_angle": 100,
        "up_angle": 165,
        "down_stage": "raise",
        "up_stage": "drop",
        "tip": "Hip angle <=100 then return >=165",
    },
}


class ExerciseCounter:
    def __init__(self, sport: str) -> None:
        self.sport = sport
        self.spec = SPORT_SPECS[sport]
        self.count = 0
        self.stage = "ready"
        self.last_angle = None
        self.last_score = 0

    def update(self, landmarks) -> tuple[float | None, int, str, int]:
        angle, _ = calculate_sport_angle(landmarks, self.sport)
        self.last_angle = angle
        if angle is None:
            return None, self.count, "low visibility", self.last_score

        down_angle = self.spec["down_angle"]
        up_angle = self.spec["up_angle"]
        score = int(np.interp(angle, [down_angle, up_angle], [100, 0]))
        self.last_score = int(np.clip(score, 0, 100))

        if angle >= up_angle:
            self.stage = self.spec["up_stage"]
        if angle <= down_angle and self.stage == self.spec["up_stage"]:
            self.stage = self.spec["down_stage"]
            self.count += 1
            print(f"完成动作 +1，当前计数：{self.count}")

        return angle, self.count, self.stage, self.last_score


def calculate_angle(first, middle, last) -> float:
    first_point = np.array([first.x, first.y])
    middle_point = np.array([middle.x, middle.y])
    last_point = np.array([last.x, last.y])
    radians = math.atan2(
        last_point[1] - middle_point[1],
        last_point[0] - middle_point[0],
    ) - math.atan2(
        first_point[1] - middle_point[1],
        first_point[0] - middle_point[0],
    )
    angle = abs(radians * 180.0 / math.pi)
    if angle > 180.0:
        angle = 360.0 - angle
    return angle


def get_sport_candidates(sport: str) -> list[tuple[str, str, str]]:
    if sport in ("pullup", "pushup", "curl"):
        return [
            ("LEFT_SHOULDER", "LEFT_ELBOW", "LEFT_WRIST"),
            ("RIGHT_SHOULDER", "RIGHT_ELBOW", "RIGHT_WRIST"),
        ]
    if sport == "squat":
        return [
            ("LEFT_HIP", "LEFT_KNEE", "LEFT_ANKLE"),
            ("LEFT_HIP", "LEFT_KNEE", "LEFT_HEEL"),
            ("LEFT_HIP", "LEFT_KNEE", "LEFT_FOOT_INDEX"),
            ("RIGHT_HIP", "RIGHT_KNEE", "RIGHT_ANKLE"),
            ("RIGHT_HIP", "RIGHT_KNEE", "RIGHT_HEEL"),
            ("RIGHT_HIP", "RIGHT_KNEE", "RIGHT_FOOT_INDEX"),
        ]
    if sport == "legraise":
        return [
            ("LEFT_SHOULDER", "LEFT_HIP", "LEFT_KNEE"),
            ("RIGHT_SHOULDER", "RIGHT_HIP", "RIGHT_KNEE"),
        ]
    return []


def pick_visible_points(landmarks, sport: str):
    pose_landmark = mp.solutions.pose.PoseLandmark
    best_points = None
    best_visibility = 0
    for names in get_sport_candidates(sport):
        indexes = [pose_landmark[name].value for name in names]
        selected = [landmarks[index] for index in indexes]
        visibility = sum(point.visibility for point in selected) / len(selected)
        if visibility >= VISIBILITY_THRESHOLD and visibility > best_visibility:
            best_points = selected
            best_visibility = visibility
    return best_points


def calculate_sport_angle(landmarks, sport: str) -> tuple[float | None, list | None]:
    selected = pick_visible_points(landmarks, sport)
    if not selected:
        return None, None
    return calculate_angle(*selected), selected


def choose_video_file() -> str | None:
    try:
        import tkinter as tk
        from tkinter import filedialog, messagebox

        root = tk.Tk()
        root.withdraw()
        path = filedialog.askopenfilename(
            title="请选择本地 MP4 视频",
            filetypes=[("MP4 video", "*.mp4")],
        )
        root.destroy()
        if not path:
            print("未选择视频文件，程序退出。")
            return None
        selected = Path(path)
        if not selected.exists():
            messagebox.showerror("文件不存在", f"路径不存在：{selected}")
            return None
        if selected.suffix.lower() != ".mp4":
            messagebox.showerror("格式错误", "请选择 .mp4 视频文件。")
            return None
        return str(selected)
    except Exception as error:
        print(f"文件选择弹窗打开失败：{error}")
        return None


def open_camera_or_fallback(camera_index: int, fallback_video: str | None) -> cv2.VideoCapture:
    capture = cv2.VideoCapture(camera_index)
    if capture.isOpened():
        capture.set(cv2.CAP_PROP_FRAME_WIDTH, 960)
        capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 540)
        print(f"已打开摄像头设备：{camera_index}")
        return capture

    print("未检测到可用摄像头。")
    if fallback_video:
        print(f"切换到视频模式：{fallback_video}")
        return cv2.VideoCapture(fallback_video)

    try:
        import tkinter as tk
        from tkinter import messagebox

        root = tk.Tk()
        root.withdraw()
        messagebox.showwarning("摄像头不可用", "未检测到摄像头，请改用本地视频模式。")
        root.destroy()
    except Exception:
        pass
    return capture


def print_video_metadata(capture: cv2.VideoCapture) -> None:
    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
    total_frames = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
    original_fps = capture.get(cv2.CAP_PROP_FPS)
    duration = total_frames / original_fps if total_frames > 0 and original_fps > 0 else 0
    print("视频元数据：")
    print(f"- 分辨率：{width} x {height}")
    print(f"- 总帧数：{total_frames}")
    print(f"- 原始帧率：{original_fps:.2f}")
    print(f"- 总时长：{duration:.2f} 秒")


def draw_visible_connections(frame, landmarks, width: int, height: int) -> None:
    pose_connections = mp.solutions.pose.POSE_CONNECTIONS
    for start_index, end_index in pose_connections:
        start = landmarks[start_index]
        end = landmarks[end_index]
        if start.visibility < VISIBILITY_THRESHOLD or end.visibility < VISIBILITY_THRESHOLD:
            continue
        start_point = (int(start.x * width), int(start.y * height))
        end_point = (int(end.x * width), int(end.y * height))
        cv2.line(frame, start_point, end_point, (0, 255, 0), 2)


def draw_visible_landmarks(frame, landmarks, width: int, height: int) -> None:
    pose_landmark = mp.solutions.pose.PoseLandmark
    highlighted_indexes = {}
    for name, (color, radius) in HIGHLIGHT_LANDMARKS.items():
        highlighted_indexes[pose_landmark[name].value] = (color, radius)

    for index, landmark in enumerate(landmarks):
        if landmark.visibility < VISIBILITY_THRESHOLD:
            continue
        x = int(landmark.x * width)
        y = int(landmark.y * height)
        color, radius = highlighted_indexes.get(index, ((0, 0, 255), 4))
        cv2.circle(frame, (x, y), radius, color, -1)
        print(
            f"id={index:02d}, x={x:4d}, y={y:4d}, "
            f"visibility={landmark.visibility:.2f}"
        )


def draw_sport_angle(frame, landmarks, sport: str, width: int, height: int) -> None:
    selected = pick_visible_points(landmarks, sport)
    if not selected:
        return
    points = []
    for landmark in selected:
        points.append((int(landmark.x * width), int(landmark.y * height)))

    cv2.line(frame, points[0], points[1], (255, 255, 0), 4)
    cv2.line(frame, points[1], points[2], (255, 255, 0), 4)
    cv2.circle(frame, points[1], 12, (0, 255, 255), -1)


def draw_status_panel(frame, lines: list[str]) -> None:
    panel_height = 155
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (430, panel_height), (0, 0, 0), -1)
    cv2.addWeighted(overlay, 0.55, frame, 0.45, 0, frame)
    for row, line in enumerate(lines):
        cv2.putText(
            frame,
            line,
            (20, 28 + row * 22),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 255, 0) if row < 5 else (255, 255, 255),
            2 if row < 5 else 1,
        )


def draw_defect_messages(frame, defects: list[str]) -> None:
    if not defects:
        return
    for index, message in enumerate(defects[:3]):
        cv2.putText(
            frame,
            f"Defect: {message}",
            (620, 34 + index * 28),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.75,
            (0, 0, 255),
            2,
        )


def process_stream(
    capture: cv2.VideoCapture,
    window_name: str,
    sport: str,
    predictor_mode: str = "rule",
    show_window: bool = True,
    max_frames: int = 0,
) -> int:
    if not capture.isOpened():
        print("视频或摄像头打开失败，请检查路径、文件是否损坏或设备是否可用。")
        return 1

    print_video_metadata(capture)

    previous_time = time.time()
    counter = ExerciseCounter(sport)
    ml_predictor = None
    quality_predictor = None
    ml_counter = None
    score_smoother = None
    score_history: list[float] = []
    ml_label_map = {"pullup": "pull-up", "pushup": "push-up", "squat": "squat"}
    if predictor_mode == "ml" and MODEL_PATH.exists() and sport in ml_label_map:
        ml_predictor = FrameActionPredictor()
        quality_predictor = FrameQualityPredictor()
        ml_counter = SlidingWindowCounter(ml_predictor.phase_profiles)
        score_smoother = ScoreSmoother()
        print(f"已加载 ML 模型：{ml_predictor.model_name} | accuracy={ml_predictor.best_accuracy:.4f}")
    elif predictor_mode == "ml":
        print("ML 模式不可用，已回退到规则模式。")

    with mp.solutions.pose.Pose(
        static_image_mode=False,
        model_complexity=1,
        enable_segmentation=False,
        min_detection_confidence=0.5,
        min_tracking_confidence=0.5,
    ) as pose:
        frame_index = 0
        while True:
            success, frame = capture.read()
            if not success:
                print("视频读取结束或当前帧读取失败。")
                break
            frame_index += 1

            frame = cv2.resize(frame, (960, 540), interpolation=cv2.INTER_AREA)
            height, width = frame.shape[:2]
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = pose.process(rgb_frame)

            if results.pose_landmarks:
                landmarks = results.pose_landmarks.landmark
                draw_visible_connections(frame, landmarks, width, height)
                draw_visible_landmarks(frame, landmarks, width, height)
                if ml_predictor and ml_counter and quality_predictor and score_smoother:
                    observation = normalize_landmark_features(landmarks)
                    prediction = ml_predictor.predict_observation(observation)
                    counter_state = ml_counter.update(prediction)
                    predicted_label = counter_state["stable_label"] or prediction["label"]
                    quality_state = quality_predictor.predict_quality(observation)
                    score_state = calculate_quality_score(
                        ml_label_map.get(sport, predicted_label),
                        quality_state["good_confidence"],
                        observation or {},
                    )
                    smoothed_score = score_smoother.update(score_state["final_score"])
                    score_history.append(smoothed_score)
                    confidence = prediction["confidence"]
                    angle = prediction["phase_metric"]
                    stage = ml_counter.current_state
                    angle_text = "N/A" if angle is None else f"{angle:.1f}"
                    avg_score = sum(score_history) / len(score_history)
                    print(
                        f"ML状态：Label={predicted_label} | "
                        f"Confidence={confidence:.2f} | Stage={stage} | "
                        f"Count={counter_state['count']} | Accuracy={prediction['accuracy']:.3f} | "
                        f"Score={smoothed_score:.1f} | Defects={','.join(item['message'] for item in score_state['defects']) or '标准'}"
                    )
                    lines = [
                        f"FPS: 0.0",
                        f"Action: {predicted_label}",
                        f"Count: {counter_state['count']}",
                        f"Stage: {stage}",
                        f"Score: {smoothed_score:.1f}  Avg: {avg_score:.1f}",
                        f"Conf: {confidence:.2f}  Quality: {quality_state['good_confidence']:.2f}",
                        f"Model: {prediction['model_name']} / {quality_state['model_name']}",
                    ]
                    draw_defect_messages(frame, [item["message"] for item in score_state["defects"]])
                else:
                    angle, _, stage, _ = counter.update(landmarks)
                    draw_sport_angle(frame, landmarks, sport, width, height)
                    angle_text = "N/A" if angle is None else f"{angle:.1f}"
                    print(
                        f"运动状态：{counter.spec['label']} | "
                        f"Angle={angle_text} | Stage={stage} | "
                        f"Count={counter.count} | Score={counter.last_score}"
                    )
                    lines = [
                        "FPS: 0.0",
                        f"Sport: {counter.spec['label']}",
                        f"Count: {counter.count}",
                        f"Stage: {stage}",
                        f"Angle: {angle_text}  Score: {counter.last_score}",
                        counter.spec["tip"],
                    ]
            else:
                print("当前帧未检测到人体姿态。")
                lines = [
                    "FPS: 0.0",
                    "Action: no person",
                    "Count: 0",
                    "Stage: no person",
                    "Angle: N/A",
                    "Waiting for valid pose...",
                ]

            current_time = time.time()
            fps = 1 / max(current_time - previous_time, 1e-6)
            previous_time = current_time
            lines[0] = f"FPS: {fps:.1f}"
            draw_status_panel(frame, lines)

            if show_window:
                cv2.imshow(window_name, frame)
                if cv2.waitKey(1) & 0xFF in (ord("q"), 27):
                    print("用户退出。")
                    break
            if max_frames > 0 and frame_index >= max_frames:
                print(f"已完成测试帧数：{max_frames}")
                break

    capture.release()
    if show_window:
        cv2.destroyAllWindows()
    if score_history:
        print(f"本次训练平均分：{sum(score_history) / len(score_history):.2f}")
    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="MediaPipe 人体姿态估计基础开发")
    parser.add_argument(
        "--mode",
        choices=["video", "camera"],
        default="video",
        help="video 使用本地视频，camera 使用摄像头实时检测。",
    )
    parser.add_argument("--video", help="本地 mp4 视频路径。")
    parser.add_argument("--camera-index", type=int, default=0, help="摄像头设备编号。")
    parser.add_argument(
        "--sport",
        choices=sorted(SPORT_SPECS),
        default="pushup",
        help="计数运动类型：pullup、pushup、squat、curl、legraise。",
    )
    parser.add_argument(
        "--predictor",
        choices=["rule", "ml"],
        default="ml",
        help="rule 为传统规则计数，ml 为机器学习动作分类 + 时序计数。",
    )
    parser.add_argument(
        "--no-dialog",
        action="store_true",
        help="视频模式下不弹出文件选择窗口。",
    )
    parser.add_argument(
        "--no-window",
        action="store_true",
        help="不显示 OpenCV 窗口，适合自动化验证。",
    )
    parser.add_argument(
        "--max-frames",
        type=int,
        default=0,
        help="最多处理多少帧，0 表示不限制。",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    if args.mode == "camera":
        capture = open_camera_or_fallback(args.camera_index, args.video)
        return process_stream(
            capture,
            "MediaPipe Camera Pose",
            sport=args.sport,
            predictor_mode=args.predictor,
            show_window=not args.no_window,
            max_frames=args.max_frames,
        )

    video_path = args.video
    if not video_path and not args.no_dialog:
        video_path = choose_video_file()
    if not video_path:
        print("请通过 --video 指定视频路径，或取消 --no-dialog 使用弹窗选择。")
        return 1

    video = Path(video_path)
    if not video.exists() or video.suffix.lower() != ".mp4":
        print(f"无效视频路径或格式不是 mp4：{video}")
        return 1

    capture = cv2.VideoCapture(str(video))
    return process_stream(
        capture,
        "MediaPipe Video Pose",
        sport=args.sport,
        predictor_mode=args.predictor,
        show_window=not args.no_window,
        max_frames=args.max_frames,
    )


if __name__ == "__main__":
    sys.exit(main())
