"""公共模块：路径基准、音频 IO、音高换算。

约定：绝对路径常量集中在文件头部，便于工作区整体迁移
（见 docs/CONVENTIONS.md 第 6 节）。
"""
from __future__ import annotations

import json
import shutil
import subprocess
import wave
from pathlib import Path

import numpy as np

# ---------------------------------------------------------------- 路径基准
PROJECT_ROOT = Path(r"D:\Logixs_AI_workspace\projects\XuehuaMelodyVideo")
SCRIPT_DIR = PROJECT_ROOT / "脚本"
ASSET_DIR = PROJECT_ROOT / "素材"
REF_DIR = PROJECT_ROOT / "参考资料"
OUT_DIR = PROJECT_ROOT / "产出"
TRACK_DIR = PROJECT_ROOT / "跟踪"

WORK_DIR = OUT_DIR / "work"
SCORE_DIR = OUT_DIR / "score"
FRAME_DIR = WORK_DIR / "frames"

# ---------------------------------------------------------------- 外部工具
_FFMPEG_HINTS = [
    r"E:\ffmpeg\bin",
    r"C:\ffmpeg\bin",
    r"D:\ffmpeg\bin",
]


def resolve_tool(name: str) -> str:
    """按 name（ffmpeg / ffprobe）定位可执行文件绝对路径。"""
    for hint in _FFMPEG_HINTS:
        cand = Path(hint) / f"{name}.exe"
        if cand.is_file():
            return str(cand)
    found = shutil.which(name)
    if found:
        return found
    raise FileNotFoundError(f"找不到 {name}，请检查 E:\\ffmpeg\\bin 或 PATH")


# ---------------------------------------------------------------- 音频参数
SAMPLE_RATE = 44100
FRAME_LEN = 2048
HOP_LEN = 512
F0_MIN = 80.0
F0_MAX = 1200.0


def ensure_dirs() -> None:
    for d in (ASSET_DIR, REF_DIR, OUT_DIR, TRACK_DIR, WORK_DIR, SCORE_DIR, FRAME_DIR):
        d.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------- JSON IO
def read_json(path: Path | str):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def write_json(path: Path | str, obj) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)


# ---------------------------------------------------------------- WAV IO
def read_wav_mono(path: Path | str) -> np.ndarray:
    """读 16-bit PCM 单声道 wav，返回 float32 [-1, 1]。"""
    with wave.open(str(path), "rb") as wf:
        if wf.getsampwidth() != 2:
            raise ValueError(f"只支持 16-bit PCM：{path} (sampwidth={wf.getsampwidth()})")
        channels = wf.getnchannels()
        frames = wf.readframes(wf.getnframes())
    data = np.frombuffer(frames, dtype="<i2").astype(np.float32) / 32768.0
    if channels > 1:
        data = data.reshape(-1, channels).mean(axis=1)
    return data


def write_wav_mono(path: Path | str, x: np.ndarray, sample_rate: int = SAMPLE_RATE) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    clipped = np.clip(np.asarray(x, dtype=np.float32), -1.0, 1.0)
    pcm = (clipped * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm.tobytes())


def run_ffmpeg(args: list[str]) -> None:
    cmd = [resolve_tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y", *args]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg 失败：{proc.stderr.strip()}")


# ---------------------------------------------------------------- 音高换算
def hz_to_midi(hz: np.ndarray | float) -> np.ndarray:
    hz = np.asarray(hz, dtype=np.float64)
    with np.errstate(divide="ignore", invalid="ignore"):
        out = 69.0 + 12.0 * np.log2(hz / 440.0)
    return out


def midi_to_hz(midi: float) -> float:
    return 440.0 * (2.0 ** ((midi - 69.0) / 12.0))


def fold_to_midi(f0_hz: np.ndarray, midi: float) -> tuple[np.ndarray, np.ndarray]:
    """把实际基频折叠到目标音高所在八度。

    返回 (折叠后偏差半音数, 八度偏移数)。
    偏差为 [-6, 6)，八度偏移为整数（0 表示同八度）。
    """
    m = hz_to_midi(f0_hz)
    diff = m - float(midi)
    oct_shift = np.round(diff / 12.0)
    folded = diff - 12.0 * oct_shift
    return folded, oct_shift


def semitone_cost(folded: np.ndarray, oct_shift: np.ndarray) -> np.ndarray:
    """把折叠偏差换算为逐帧匹配代价。

    - 同音高（|folded| <= 0.6 半音）代价近似 0，允许演唱略偏；
    - 超出容差后线性惩罚，最大约 1.0；
    - 跨八度额外加一点点惩罚（避免八度错配被完全免费接受）。
    """
    a = np.abs(folded)
    cost = np.where(a <= 0.6, 0.15 * a / 0.6, 1.0 + 1.2 * (a - 0.6) / 5.4)
    cost = cost + 0.05 * np.abs(oct_shift)
    return cost


def median_filter_1d(x: np.ndarray, k: int = 5) -> np.ndarray:
    """一维中值滤波（边缘用反射填充），用于压掉倍频跳变。"""
    if k < 3:
        return x
    pad = k // 2
    padded = np.pad(x, pad, mode="edge")
    windows = np.lib.stride_tricks.sliding_window_view(padded, k)
    return np.median(windows, axis=-1)
