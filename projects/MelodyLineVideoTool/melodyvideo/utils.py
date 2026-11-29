# -*- coding: utf-8 -*-
"""通用工具函数：JSON / WAV / ffmpeg / 音高换算 / 外部程序定位。"""
from __future__ import annotations

import json
import shutil
import subprocess
import wave
from pathlib import Path

import numpy as np

from . import config as C


# ---------------------------------------------------------------- 外部程序
def resolve_tool(name: str) -> str:
    """定位 ffmpeg / ffprobe / tesseract 可执行文件。"""
    if name == "tesseract":
        for hint in C.TESSERACT_HINTS:
            if Path(hint).is_file():
                return hint
        found = shutil.which("tesseract")
        if found:
            return found
        raise FileNotFoundError("找不到 tesseract，请安装 Tesseract-OCR 或改 config.TESSERACT_HINTS")
    for hint in C._FFMPEG_HINTS:
        cand = Path(hint) / f"{name}.exe"
        if cand.is_file():
            return str(cand)
    found = shutil.which(name)
    if found:
        return found
    raise FileNotFoundError(f"找不到 {name}，请检查 E:\\ffmpeg\\bin 或 PATH")


def run_ffmpeg(args: list[str]) -> None:
    cmd = [resolve_tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y", *args]
    proc = subprocess.run(cmd, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg 失败：{proc.stderr.strip()}")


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
    """读 16-bit PCM wav，返回单声道 float32 [-1, 1]。"""
    with wave.open(str(path), "rb") as wf:
        if wf.getsampwidth() != 2:
            raise ValueError(f"只支持 16-bit PCM：{path}")
        channels = wf.getnchannels()
        frames = wf.readframes(wf.getnframes())
    data = np.frombuffer(frames, dtype="<i2").astype(np.float32) / 32768.0
    if channels > 1:
        data = data.reshape(-1, channels).mean(axis=1)
    return data


def decode_audio_to_wav(src: Path | str, dst: Path | str,
                        sample_rate: int = C.SAMPLE_RATE) -> Path:
    """任意音频（mp3/m4a/wav…）→ 单声道 wav。"""
    dst = Path(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    run_ffmpeg(["-i", str(src), "-ac", "1", "-ar", str(sample_rate),
                "-c:a", "pcm_s16le", str(dst)])
    return dst


def wav_duration(path: Path | str) -> float:
    """wav 的精确时长（采样数 ÷ 采样率）。

    容器时长（ffprobe 报的 format duration）常常和实际音频差几十毫秒，
    帧数按它算会导致视频尾部比音频短或长。渲染时长以这个为准。
    """
    with wave.open(str(path), "rb") as wf:
        return wf.getnframes() / wf.getframerate()


# ---------------------------------------------------------------- 音高换算
def midi_to_hz(midi: float) -> float:
    return 440.0 * (2.0 ** ((midi - 69.0) / 12.0))


def hz_to_midi(hz):
    hz = np.asarray(hz, dtype=np.float64)
    with np.errstate(divide="ignore", invalid="ignore"):
        return 69.0 + 12.0 * np.log2(hz / 440.0)


# ---------------------------------------------------------------- 图像工具
def crop_padded(gray: np.ndarray, comp: dict, pad: int = 4) -> np.ndarray:
    x0 = max(0, comp["x"] - pad)
    y0 = max(0, comp["y"] - pad)
    x1 = min(gray.shape[1], comp["x"] + comp["w"] + pad)
    y1 = min(gray.shape[0], comp["y"] + comp["h"] + pad)
    return gray[y0:y1, x0:x1]
