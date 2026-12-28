"""Royalty-free ambient background music synthesizer & audio mixer (100% copyright-free)."""

from __future__ import annotations

import subprocess
import wave
from pathlib import Path

import numpy as np

from .config import CategoryTheme

SAMPLE_RATE = 44100


def generate_ambient_pad(theme: CategoryTheme, duration_sec: float, out_wav: Path) -> Path:
    """Synthesize a warm, evolving ambient pad with gentle shimmer chimes."""
    n_samples = int(np.ceil(duration_sec * SAMPLE_RATE))
    t = np.linspace(0.0, duration_sec, n_samples, endpoint=False, dtype=np.float32)

    base_freqs = theme.chord_freqs
    # Slow breathing progression: root chord -> slightly shifted voicing -> back
    lfo1 = 0.55 + 0.45 * np.sin(2.0 * np.pi * 0.08 * t)
    lfo2 = 0.50 + 0.50 * np.sin(2.0 * np.pi * 0.05 * t + 1.2)

    signal = np.zeros(n_samples, dtype=np.float32)
    # Deep warm sub-drone
    signal += 0.28 * np.sin(2.0 * np.pi * (base_freqs[0] * 0.5) * t) * (0.85 + 0.15 * lfo1)

    # Lush detuned chord pad
    for i, freq in enumerate(base_freqs):
        detune = 1.0 + (0.0025 if i % 2 == 0 else -0.0025)
        mod = lfo1 if i % 2 == 0 else lfo2
        voice = (
            np.sin(2.0 * np.pi * freq * t)
            + 0.45 * np.sin(2.0 * np.pi * freq * detune * t + 0.4 * i)
            + 0.12 * np.sin(2.0 * np.pi * freq * 2.0 * t)
        )
        signal += (0.14 / len(base_freqs)) * voice * mod

    # Soft harp/bell shimmer every ~3.5 seconds for emotional storytelling feel
    rng = np.random.default_rng(abs(hash(theme.key)) % 10000)
    chime_interval = 3.2
    pos = 0.9
    while pos < duration_sec - 1.5:
        freq = float(rng.choice(base_freqs)) * 2.0
        start = int(pos * SAMPLE_RATE)
        length = min(int(2.4 * SAMPLE_RATE), n_samples - start)
        if length > 0:
            ct = np.linspace(0.0, length / SAMPLE_RATE, length, endpoint=False, dtype=np.float32)
            env = (1.0 - np.exp(-ct * 28.0)) * np.exp(-ct * 2.0)
            signal[start : start + length] += 0.065 * np.sin(2.0 * np.pi * freq * ct) * env
        pos += chime_interval

    # Smooth fade-in and fade-out
    fade_in = min(int(1.2 * SAMPLE_RATE), n_samples // 4)
    fade_out = min(int(2.2 * SAMPLE_RATE), n_samples // 3)
    signal[:fade_in] *= np.linspace(0.0, 1.0, fade_in, dtype=np.float32)
    signal[-fade_out:] *= np.linspace(1.0, 0.0, fade_out, dtype=np.float32)

    # Slight stereo widening via subtle phase offset on right channel
    shift = int(0.012 * SAMPLE_RATE)
    left = signal
    right = np.roll(signal, shift)
    stereo = np.stack([left, right], axis=1)

    peak = float(np.max(np.abs(stereo))) or 1.0
    stereo = (stereo / peak * 0.55 * 32767.0).astype(np.int16)

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(stereo.tobytes())

    return out_wav


def mix_voice_and_music(voice_wav: Path, bgm_wav: Path, out_m4a: Path, total_duration: float) -> Path:
    """Duck ambient music subtly beneath the Kannada voiceover and normalize loudness."""
    out_m4a.parent.mkdir(parents=True, exist_ok=True)
    filter_complex = (
        "[0:a]volume=1.18,highpass=f=80[v];"
        "[1:a]volume=0.16,lowpass=f=4200[m];"
        "[v][m]amix=inputs=2:duration=first:dropout_transition=2,"
        "loudnorm=I=-15:TP=-1.5:LRA=9[out]"
    )
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-i",
            str(voice_wav),
            "-i",
            str(bgm_wav),
            "-filter_complex",
            filter_complex,
            "-map",
            "[out]",
            "-t",
            f"{total_duration:.3f}",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-ar",
            "44100",
            str(out_m4a),
        ],
        check=True,
    )
    return out_m4a


def extract_amplitude_envelope(wav_path: Path, fps: int, total_duration: float) -> np.ndarray:
    """Compute normalized per-frame audio amplitude envelope for reactive visualizer bars."""
    n_frames = max(1, int(np.ceil(total_duration * fps)))
    try:
        with wave.open(str(wav_path), "rb") as wf:
            n_ch = wf.getnchannels()
            sr = wf.getframerate()
            raw = wf.readframes(wf.getnframes())
        samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
        if n_ch > 1:
            samples = samples.reshape(-1, n_ch).mean(axis=1)
        hop = max(1, int(sr / fps))
        env = np.zeros(n_frames, dtype=np.float32)
        for i in range(n_frames):
            seg = samples[i * hop : (i + 1) * hop]
            if seg.size > 0:
                env[i] = float(np.sqrt(np.mean(seg * seg)))
        mx = float(np.percentile(env, 98)) or 1.0
        env = np.clip(env / mx, 0.0, 1.0)
        # Smooth with short moving average for fluid motion
        kernel = np.array([0.2, 0.6, 0.2], dtype=np.float32)
        return np.convolve(env, kernel, mode="same")
    except Exception:
        t = np.linspace(0.0, total_duration, n_frames, dtype=np.float32)
        return 0.35 + 0.25 * np.sin(2.0 * np.pi * 2.1 * t)
