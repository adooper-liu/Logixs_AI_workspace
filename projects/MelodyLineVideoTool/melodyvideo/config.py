# -*- coding: utf-8 -*-
"""路径基准与全局常量。

约定：绝对路径常量集中在文件头部，便于工作区整体迁移
（见 docs/CONVENTIONS.md 第 6 节）。
"""
from __future__ import annotations

from pathlib import Path

# ---------------------------------------------------------------- 路径基准
PROJECT_ROOT = Path(r"D:\Logixs_AI_workspace\projects\MelodyLineVideoTool")
OUT_DIR = PROJECT_ROOT / "产出"
WORK_ROOT = OUT_DIR / "work"

# ---------------------------------------------------------------- 外部工具
_FFMPEG_HINTS = [
    r"E:\ffmpeg\bin",
    r"C:\ffmpeg\bin",
    r"D:\ffmpeg\bin",
]

TESSERACT_HINTS = [
    r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
]

# ---------------------------------------------------------------- PPTX 单位
EMU_PER_CM = 360000.0
BEZIER_STEPS = 14

# ---------------------------------------------------------------- 视频参数
FPS = 30
VIDEO_W, VIDEO_H = 1920, 1080

# ---------------------------------------------------------------- 音频参数
SAMPLE_RATE = 44100
STFT_WIN = 2048
STFT_HOP = 512
FREQ_LO, FREQ_HI = 90.0, 2000.0

# ---------------------------------------------------------------- 读谱参数
INK_THRESHOLD = 170           # 谱面图二值化阈值
ROW_HEIGHT_UNIFORM = 0.80     # 谱行判据：字高落在中位数±8% 内的组件占比下限
PUNCT_HEIGHT_RATIO = 0.55     # 高度低于整行最大高该比例 → 判为标点
OCR_WHITELIST = "01234567"    # 简谱数字白名单
GRACE_BEATS = 0.25            # 倚音（括号内音符）占拍
SCALE_MAJOR = (0, 2, 4, 5, 7, 9, 11)   # 大调音阶相对主音的半音偏移

# 数字外形、括号、下划线等阈值不写死在这里 —— 读谱时按谱面"字符尺度"
# 比例化（见 score_read.Scale），换分辨率的谱面也能用。


# ---------------------------------------------------------------- 对位参数
ALIGN_TEMPO_RANGE = (35.0, 150.0)
ALIGN_T0_SEARCH = (0.0, 40.0)
REFINE_MS = 90                # 逐音边界精修窗口
ROW_SHIFT_LIMIT = 1.5         # 逐行时间偏移上限（秒）
ROW_FACTOR_RANGE = (0.92, 1.08)
HOLD_SECONDS = 0.16           # 音符高亮在结束后保留的时长
FIT_THRESHOLD = 0.6           # 逐音贴合判据（峰值归一化能量）
DURATION_MARGIN = 0.20        # 时值校正的证据门槛：新判据要比原判据强 20% 才改

