"""Story selection (offline curated library) & optional FREE Gemini AI story generator."""

from __future__ import annotations

import json
import os
import random
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

import requests

from .config import CATEGORY_ORDER, HISTORY_PATH, STORIES_PATH, THEMES


@dataclass
class Story:
    id: str
    category: str
    title_kn: str
    hook_en: str
    lines: List[str]
    moral_kn: str
    caption_kn: str

    def full_caption(self, handle: str = "") -> str:
        theme = THEMES[self.category]
        tags = " ".join(theme.hashtags)
        parts = [f"✨ {self.title_kn}", "", self.caption_kn]
        if self.moral_kn:
            parts.extend(["", f"💡 {self.moral_kn}"])
        if handle:
            parts.extend(["", f"👉 Follow {handle} for daily Kannada Reels!"])
        parts.extend(["", tags])
        return "\n".join(parts)


def _load_history() -> dict:
    if HISTORY_PATH.is_file():
        try:
            return json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    return {"used_ids": [], "last_category_index": -1}


def _save_history(history: dict) -> None:
    HISTORY_PATH.parent.mkdir(parents=True, exist_ok=True)
    HISTORY_PATH.write_text(
        json.dumps(history, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def resolve_category(requested: str, record_rotation: bool = False) -> str:
    """Resolve 'rotate' into the next category in daily cycle."""
    req = (requested or "rotate").strip().lower()
    if req in THEMES:
        return req
    history = _load_history()
    next_idx = (history.get("last_category_index", -1) + 1) % len(CATEGORY_ORDER)
    if record_rotation:
        history["last_category_index"] = next_idx
        _save_history(history)
    return CATEGORY_ORDER[next_idx]


def load_stories() -> List[Story]:
    raw = json.loads(STORIES_PATH.read_text(encoding="utf-8"))
    return [Story(**item) for item in raw]


def generate_story_with_gemini(category: str, api_key: str, model: str = "gemini-2.5-flash") -> Optional[Story]:
    """Optional: Generate a brand-new original Kannada story via Gemini's FREE tier API."""
    theme = THEMES[category]
    prompt = f"""Write one original, heartfelt, engaging short Kannada story/lesson for a 25-35 second Instagram Reel.
Category: {theme.label_en} ({theme.label_kn}).
Rules:
- Use natural, simple, emotional, grammatically correct Kannada script (ಕನ್ನಡ).
- Strictly NO profanity, NO politics, NO copyright quotes.
- Return ONLY valid JSON (no markdown fences) matching this exact schema:
{{
  "title_kn": "short catchy title in Kannada (max 5 words)",
  "hook_en": "short 3-5 word English subtitle",
  "lines": [
    "sentence 1 in Kannada (short & crisp, 8-14 words)",
    "sentence 2 in Kannada",
    "sentence 3 in Kannada",
    "sentence 4 in Kannada",
    "sentence 5 in Kannada"
  ],
  "moral_kn": "one powerful takeaway line in Kannada",
  "caption_kn": "engaging 1-2 sentence Instagram caption in Kannada with 1-2 emojis"
}}"""

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    try:
        resp = requests.post(
            url,
            params={"key": api_key},
            json={
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {
                    "temperature": 0.9,
                    "responseMimeType": "application/json",
                },
            },
            timeout=30,
        )
        resp.raise_for_status()
        text = resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
        # Strip accidental markdown fences
        if text.startswith("```"):
            text = text.strip("`").lstrip("json").strip()
        data = json.loads(text)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        return Story(
            id=f"ai_{category}_{stamp}",
            category=category,
            title_kn=data["title_kn"].strip(),
            hook_en=data.get("hook_en", theme.label_en).strip(),
            lines=[str(line).strip() for line in data["lines"] if str(line).strip()][:6],
            moral_kn=data["moral_kn"].strip(),
            caption_kn=data["caption_kn"].strip(),
        )
    except Exception as exc:
        print(f"[story] Gemini generation unavailable ({exc}); falling back to built-in Kannada library.")
        return None


def pick_story(
    category: str = "rotate",
    use_ai: bool = False,
    record_history: bool = True,
) -> Story:
    """Pick the next Kannada story (Gemini free tier if enabled & key present, else curated library)."""
    resolved = resolve_category(category, record_rotation=record_history)
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash"

    if use_ai and api_key:
        ai_story = generate_story_with_gemini(resolved, api_key, model=model)
        if ai_story is not None:
            print(f"[story] Generated fresh AI Kannada story: {ai_story.id} ({ai_story.title_kn})")
            return ai_story

    all_stories = [s for s in load_stories() if s.category == resolved]
    if not all_stories:
        raise ValueError(f"No stories found for category '{resolved}'")

    history = _load_history()
    used_ids = set(history.get("used_ids", []))
    remaining = [s for s in all_stories if s.id not in used_ids]

    if not remaining:
        # Cycle reset for this category only
        cat_ids = {s.id for s in all_stories}
        used_ids -= cat_ids
        remaining = all_stories

    chosen = remaining[0] if len(remaining) == len(all_stories) else random.choice(remaining)

    if record_history:
        used_ids.add(chosen.id)
        history["used_ids"] = sorted(used_ids)
        history["last_run_utc"] = datetime.now(timezone.utc).isoformat()
        history["last_story_id"] = chosen.id
        history["last_category"] = resolved
        _save_history(history)

    print(f"[story] Selected curated Kannada story: {chosen.id} | {chosen.title_kn}")
    return chosen
