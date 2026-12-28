"""FREE Kannada voiceover synthesis using edge-tts neural voices (with gTTS fallback)."""

from __future__ import annotations

import asyncio
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import List

from .config import THEMES
from .story_generator import Story


@dataclass
class TimedSegment:
    """One narrated scene synced with its exact spoken audio clip."""

    kind: str  # "title" | "body" | "moral" | "cta"
    text_kn: str
    audio_path: Path | None
    duration: float
    start: float = 0.0
    end: float = 0.0


def probe_duration(path: Path) -> float:
    """Measure exact audio duration in seconds via ffprobe."""
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        text=True,
    ).strip()
    return max(0.5, float(out))


async def _synth_edge_tts(text: str, voice: str, out_mp3: Path, rate: str = "-6%") -> None:
    import edge_tts

    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate)
    await communicate.save(str(out_mp3))


def _synth_gtts(text: str, out_mp3: Path) -> None:
    from gtts import gTTS

    tts = gTTS(text=text, lang="kn", slow=False)
    tts.save(str(out_mp3))


def synthesize_line(text: str, voice: str, out_mp3: Path, rate: str = "-6%") -> Path | None:
    """Synthesize a single Kannada phrase to MP3 via edge-tts, falling back to gTTS."""
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    try:
        asyncio.run(_synth_edge_tts(text, voice, out_mp3, rate=rate))
        if out_mp3.is_file() and out_mp3.stat().st_size > 200:
            return out_mp3
    except Exception as exc:
        print(f"[tts] edge-tts failed ({exc}); trying gTTS fallback...")

    try:
        _synth_gtts(text, out_mp3)
        if out_mp3.is_file() and out_mp3.stat().st_size > 200:
            return out_mp3
    except Exception as exc:
        print(f"[tts] gTTS failed ({exc}); using timed silent beat.")

    return None


def _pad_and_normalize_wav(src_mp3: Path | None, dst_wav: Path, pad_before: float, pad_after: float, fallback_dur: float) -> float:
    """Convert clip to uniform 44.1kHz stereo WAV with breathing pauses."""
    if src_mp3 is not None and src_mp3.is_file():
        adelay_ms = int(pad_before * 1000)
        cmd = [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-i",
            str(src_mp3),
            "-af",
            f"adelay={adelay_ms}|{adelay_ms},apad=pad_dur={pad_after:.3f}",
            "-ar",
            "44100",
            "-ac",
            "2",
            str(dst_wav),
        ]
        subprocess.run(cmd, check=True)
        return probe_duration(dst_wav)

    # Silent clip if both TTS backends are offline
    total = pad_before + fallback_dur + pad_after
    cmd = [
        "ffmpeg",
        "-y",
        "-loglevel",
        "error",
        "-f",
        "lavfi",
        "-i",
        "anullsrc=r=44100:cl=stereo",
        "-t",
        f"{total:.3f}",
        str(dst_wav),
    ]
    subprocess.run(cmd, check=True)
    return total


def build_voiceover_segments(
    story: Story,
    work_dir: Path,
    voice_override: str = "auto",
) -> tuple[List[TimedSegment], Path, float]:
    """Synthesize every scene in Kannada, join into one voiceover track, return timings."""
    work_dir.mkdir(parents=True, exist_ok=True)
    theme = THEMES[story.category]
    voice = theme.voice if (not voice_override or voice_override == "auto") else voice_override
    print(f"[tts] Using Kannada voice: {voice}")

    specs: list[tuple[str, str, float, float, float]] = [
        # (kind, text_kn, pad_before, pad_after, fallback_dur)
        ("title", story.title_kn, 0.35, 0.55, 2.8),
    ]
    for line in story.lines:
        specs.append(("body", line, 0.18, 0.48, 3.8))
    specs.append(("moral", story.moral_kn, 0.25, 0.65, 4.0))
    specs.append(("cta", "ಈ ಮಾತು ಇಷ್ಟವಾದರೆ ಲೈಕ್, ಶೇರ್ ಮತ್ತು ಫಾಲೋ ಮಾಡಿ.", 0.15, 0.90, 3.0))

    segments: List[TimedSegment] = []
    wav_paths: List[Path] = []
    cursor = 0.0

    for idx, (kind, text_kn, pad_b, pad_a, fb_dur) in enumerate(specs):
        raw_mp3 = work_dir / f"seg_{idx:02d}_{kind}.mp3"
        wav_path = work_dir / f"seg_{idx:02d}_{kind}.wav"
        rate = "-8%" if kind in ("title", "moral") else "-5%"
        mp3_ok = synthesize_line(text_kn, voice, raw_mp3, rate=rate)
        dur = _pad_and_normalize_wav(mp3_ok, wav_path, pad_b, pad_a, fb_dur)
        seg = TimedSegment(
            kind=kind,
            text_kn=text_kn,
            audio_path=wav_path,
            duration=dur,
            start=cursor,
            end=cursor + dur,
        )
        segments.append(seg)
        wav_paths.append(wav_path)
        cursor += dur

    # Concatenate all WAV clips cleanly
    concat_txt = work_dir / "concat.txt"
    concat_txt.write_text(
        "\n".join(f"file '{p.resolve().as_posix()}'" for p in wav_paths) + "\n",
        encoding="utf-8",
    )
    voice_wav = work_dir / "voiceover_full.wav"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_txt),
            "-c:a",
            "pcm_s16le",
            str(voice_wav),
        ],
        check=True,
    )
    total_dur = probe_duration(voice_wav)
    print(f"[tts] Full Kannada voiceover ready: {total_dur:.2f}s ({len(segments)} scenes)")
    return segments, voice_wav, total_dur
