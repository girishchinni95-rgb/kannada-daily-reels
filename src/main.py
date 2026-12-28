"""Main entry point: generate a daily animated Kannada Reel and optionally upload to Instagram."""

from __future__ import annotations

import argparse
import json
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

from .audio_composer import (
    extract_amplitude_envelope,
    generate_ambient_pad,
    mix_voice_and_music,
)
from .config import CATEGORY_ORDER, OUTPUT_DIR, THEMES, VIDEO_FPS
from .instagram_uploader import host_video_publicly, publish_instagram_reel
from .story_generator import pick_story
from .tts_engine import build_voiceover_segments
from .video_renderer import KannadaReelRenderer


def run_pipeline(
    category: str = "rotate",
    slot: str = "any",
    voice: str = "auto",
    use_ai: bool = False,
    upload: bool = False,
    handle: str = "",
    bio_link_cta: str = "",
    output_dir: Path = OUTPUT_DIR,
    fps: int = VIDEO_FPS,
    record_history: bool = True,
) -> dict:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    story = pick_story(
        category=category,
        slot=slot,
        use_ai=use_ai,
        record_history=record_history,
    )
    theme = THEMES[story.category]

    run_dir = output_dir / f"{stamp}_{story.category}_{story.id}"
    work_dir = run_dir / "work"
    run_dir.mkdir(parents=True, exist_ok=True)

    # 1. Kannada Voiceover (FREE neural TTS via edge-tts, gTTS fallback)
    segments, voice_wav, total_dur = build_voiceover_segments(
        story=story,
        work_dir=work_dir,
        voice_override=voice,
    )

    # 2. Royalty-free ambient background music & mix
    bgm_wav = work_dir / "ambient_bgm.wav"
    mixed_m4a = work_dir / "final_audio.m4a"
    generate_ambient_pad(theme, total_dur + 0.5, bgm_wav)
    mix_voice_and_music(voice_wav, bgm_wav, mixed_m4a, total_dur)
    amp_env = extract_amplitude_envelope(voice_wav, fps=fps, total_duration=total_dur)

    # 3. Animated 1080x1920 Vertical Instagram Reel MP4
    out_mp4 = run_dir / f"kannada_reel_{story.category}_{stamp}.mp4"
    cover_jpg = run_dir / "cover.jpg"
    renderer = KannadaReelRenderer(story=story, segments=segments, handle=handle)
    renderer.render_video(
        mixed_audio_m4a=mixed_m4a,
        amp_env=amp_env,
        total_duration=total_dur,
        out_mp4=out_mp4,
        cover_jpg=cover_jpg,
        fps=fps,
    )

    # 4. Save ready-to-paste caption (with comment prompt + optional monetization bio link CTA)
    caption = story.full_caption(handle=handle, bio_link_cta=bio_link_cta)
    caption_txt = run_dir / "caption.txt"
    caption_txt.write_text(caption, encoding="utf-8")

    # Clean intermediate WAV/MP3 files to keep disk lean
    shutil.rmtree(work_dir, ignore_errors=True)

    summary = {
        "story_id": story.id,
        "slot": slot,
        "category": story.category,
        "category_kn": theme.label_kn,
        "title_kn": story.title_kn,
        "duration_sec": round(total_dur, 2),
        "video_path": str(out_mp4),
        "cover_path": str(cover_jpg),
        "caption_path": str(caption_txt),
        "uploaded": False,
        "instagram_media_id": None,
    }

    # 5. Optional automatic Instagram publish (FREE official Graph API)
    if upload:
        if not os.getenv("IG_USER_ID", "").strip() or not os.getenv("IG_ACCESS_TOKEN", "").strip():
            print(
                "[instagram] IG_USER_ID / IG_ACCESS_TOKEN not configured yet. "
                "Video & caption saved locally; skipping upload."
            )
        else:
            public_url = host_video_publicly(out_mp4)
            res = publish_instagram_reel(video_url=public_url, caption=caption)
            summary["uploaded"] = True
            summary["instagram_media_id"] = res.get("id")
            summary["public_url"] = public_url

    (run_dir / "metadata.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print("\n=== DAILY KANNADA REEL SUMMARY ===")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return summary


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(
        description="Daily Automated Animated Kannada Instagram Reels Generator (100% FREE)"
    )
    parser.add_argument(
        "--category",
        default=os.getenv("DEFAULT_CATEGORY", "rotate"),
        choices=["rotate", *CATEGORY_ORDER],
        help="Story category (default: rotate across morning/evening high-retention pools)",
    )
    parser.add_argument(
        "--slot",
        default="any",
        choices=["any", "morning", "evening"],
        help="Time slot pool: morning (inspire/business/money/life) | evening (love/friends/family/selfrespect)",
    )
    parser.add_argument(
        "--voice",
        default=os.getenv("KANNADA_VOICE", "auto"),
        help="Kannada neural voice: auto | kn-IN-GaganNeural | kn-IN-SapnaNeural",
    )
    parser.add_argument(
        "--use-ai",
        action="store_true",
        help="Use free Gemini API to generate a brand-new Kannada story (falls back to built-in library)",
    )
    parser.add_argument(
        "--upload",
        action="store_true",
        help="Host MP4 publicly and upload directly to Instagram via official Graph API",
    )
    parser.add_argument(
        "--handle",
        default=os.getenv("INSTAGRAM_HANDLE", ""),
        help="Optional Instagram @handle watermark shown on the Reel & caption",
    )
    parser.add_argument(
        "--bio-link-cta",
        default=os.getenv("BIO_LINK_CTA", ""),
        help="Optional monetization CTA line appended to captions (affiliate/ebook/course/link in bio)",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=OUTPUT_DIR,
        help="Directory where generated MP4, cover.jpg, and caption.txt are saved",
    )
    parser.add_argument(
        "--fps",
        type=int,
        default=VIDEO_FPS,
        help="Frames per second (default: 30)",
    )
    parser.add_argument(
        "--no-history",
        action="store_true",
        help="Do not update data/history.json (useful for test runs)",
    )
    args = parser.parse_args()

    run_pipeline(
        category=args.category,
        slot=args.slot,
        voice=args.voice,
        use_ai=args.use_ai,
        upload=args.upload,
        handle=args.handle,
        bio_link_cta=args.bio_link_cta,
        output_dir=args.output_dir,
        fps=args.fps,
        record_history=not args.no_history,
    )


if __name__ == "__main__":
    main()
