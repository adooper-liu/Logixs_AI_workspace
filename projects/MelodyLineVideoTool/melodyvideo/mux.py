# -*- coding: utf-8 -*-
"""合成最终 MP4：视频轨 + 范唱音频。

要点
----
* 音频用 AAC 44.1kHz，微信/微信内置播放器兼容性最好
* ``-movflags +faststart`` —— moov 前置，微信里点开能秒播，不用等整段下载
* ``-shortest`` —— 以音频时长为准，避免尾部多出一段黑帧
"""
from __future__ import annotations

from pathlib import Path

from .utils import resolve_tool, run_ffmpeg


def mux(video: Path | str, audio: Path | str, out: Path | str,
        audio_bitrate: str = "192k", sample_rate: int = 44100) -> Path:
    """把无声视频轨和音频合成 MP4。"""
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    run_ffmpeg([
        "-i", str(video), "-i", str(audio),
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", audio_bitrate, "-ar", str(sample_rate),
        "-shortest", "-movflags", "+faststart",
        str(out),
    ])
    return out


def probe(path: Path | str) -> dict:
    """用 ffprobe 读视频/音频流信息。"""
    import json
    import subprocess
    proc = subprocess.run(
        [resolve_tool("ffprobe"), "-v", "error", "-print_format", "json",
         "-show_format", "-show_streams", str(path)],
        capture_output=True, text=True, encoding="utf-8", errors="replace")
    return json.loads(proc.stdout or "{}")
