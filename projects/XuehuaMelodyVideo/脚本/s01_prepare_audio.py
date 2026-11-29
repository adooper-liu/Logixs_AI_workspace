"""s01：把范唱音频解码为 44.1k 单声道 wav，并做基本体检。

用法：
    python s01_prepare_audio.py
产物：
    产出/work/voice_44k.wav     统一音频（后续所有环节都用它）
    产出/work/audio_info.json    时长、起始静音、峰值等
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melody_common as mc

# ---------------------------------------------------------------- 输入
# 客户提供的范唱音频（带唱歌的演唱版，不是伴奏）
SOURCE_CANDIDATES = [
    mc.ASSET_DIR / "新范唱：雪花带来冬天的梦.mp3",
    mc.ASSET_DIR / "雪花带来冬天的梦.mp3",
]
FALLBACKS = [
    Path(r"D:\Logix_Pms\新范唱：雪花带来冬天的梦.mp3"),
    Path(r"D:\Logix_Pms\雪花带来冬天的梦.mp3"),
]


def pick_source() -> Path:
    for p in SOURCE_CANDIDATES:
        if p.is_file():
            return p
    for p in FALLBACKS:
        if p.is_file():
            return p
    raise FileNotFoundError("找不到范唱音频，请放入 素材/ 或检查 FALLBACKS 路径")


def main() -> int:
    mc.ensure_dirs()
    src = pick_source()
    wav_path = mc.WORK_DIR / "voice_44k.wav"

    print(f"[s01] 源文件：{src}")
    mc.run_ffmpeg([
        "-i", str(src),
        "-vn",
        "-ac", "1",
        "-ar", str(mc.SAMPLE_RATE),
        "-sample_fmt", "s16",
        str(wav_path),
    ])

    x = mc.read_wav_mono(wav_path)
    dur = len(x) / mc.SAMPLE_RATE
    peak = float(np.max(np.abs(x))) if len(x) else 0.0
    rms = float(np.sqrt(np.mean(x**2))) if len(x) else 0.0

    # 起始静音：能量低于全局 RMS 10% 的前段
    win = int(0.01 * mc.SAMPLE_RATE)
    n_win = max(1, len(x) // win)
    frames = x[: n_win * win].reshape(n_win, win)
    env = np.sqrt((frames**2).mean(axis=1))
    thr = max(rms * 0.1, 1e-4)
    loud = np.where(env > thr)[0]
    lead_silence = float(loud[0] * 0.01) if len(loud) else 0.0

    info = {
        "source": str(src),
        "wav": str(wav_path),
        "duration_sec": round(dur, 3),
        "peak": round(peak, 4),
        "rms": round(rms, 5),
        "lead_silence_sec": round(lead_silence, 3),
        "sample_rate": mc.SAMPLE_RATE,
    }
    mc.write_json(mc.WORK_DIR / "audio_info.json", info)
    print(f"[s01] 时长 {dur:.2f}s  峰值 {peak:.3f}  RMS {rms:.4f}  起始静音 {lead_silence:.2f}s")
    print(f"[s01] → {wav_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
