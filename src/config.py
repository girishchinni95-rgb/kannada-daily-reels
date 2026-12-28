"""Configuration, theme palettes, fonts, and category settings."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
OUTPUT_DIR = ROOT_DIR / "output"
STORIES_PATH = DATA_DIR / "stories.json"
HISTORY_PATH = DATA_DIR / "history.json"

# Instagram Reels optimal vertical spec (9:16)
VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
VIDEO_FPS = 30

# Candidate Kannada fonts installed via `fonts-noto-core` on Ubuntu/Debian
FONT_BOLD_CANDIDATES = [
    "/usr/share/fonts/truetype/noto/NotoSansKannada-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSerifKannada-Bold.ttf",
    "/usr/share/fonts/truetype/lohit-kannada/Lohit-Kannada.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSerifBold.ttf",
]
FONT_REGULAR_CANDIDATES = [
    "/usr/share/fonts/truetype/noto/NotoSansKannada-Regular.ttf",
    "/usr/share/fonts/truetype/noto/NotoSerifKannada-Regular.ttf",
    "/usr/share/fonts/truetype/lohit-kannada/Lohit-Kannada.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSerif.ttf",
]
FONT_SERIF_BOLD_CANDIDATES = [
    "/usr/share/fonts/truetype/noto/NotoSerifKannada-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansKannada-Bold.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSerifBold.ttf",
]
FONT_LATIN_BOLD_CANDIDATES = [
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
]
FONT_LATIN_REGULAR_CANDIDATES = [
    "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
]


def find_font(candidates: List[str]) -> str:
    """Return the first existing font path from candidates."""
    for path in candidates:
        if os.path.isfile(path):
            return path
    raise FileNotFoundError(
        "No Kannada font found! Install fonts-noto-core (Ubuntu/Debian): "
        "sudo apt-get install -y fonts-noto-core"
    )


@dataclass(frozen=True)
class CategoryTheme:
    key: str
    label_kn: str
    label_en: str
    voice: str
    bg_top: tuple[int, int, int]
    bg_bottom: tuple[int, int, int]
    glow_primary: tuple[int, int, int]
    glow_secondary: tuple[int, int, int]
    accent: tuple[int, int, int]
    accent_soft: tuple[int, int, int]
    motif: str
    chord_freqs: tuple[float, ...]
    hashtags: List[str]


CATEGORY_ORDER = ["inspire", "business", "love", "friends", "life"]

THEMES: Dict[str, CategoryTheme] = {
    "inspire": CategoryTheme(
        key="inspire",
        label_kn="ಸ್ಫೂರ್ತಿದಾಯಕ ಕಥೆ",
        label_en="Inspirational Story",
        voice="kn-IN-GaganNeural",
        bg_top=(14, 16, 48),
        bg_bottom=(46, 20, 62),
        glow_primary=(255, 168, 52),
        glow_secondary=(255, 94, 126),
        accent=(255, 205, 86),
        accent_soft=(255, 234, 179),
        motif="sunrise",
        chord_freqs=(220.0, 277.18, 329.63, 440.0),  # A major warm uplift
        hashtags=[
            "#KannadaMotivation",
            "#KannadaQuotes",
            "#KannadaStories",
            "#InspireKannada",
            "#KannadaReels",
            "#Karnataka",
            "#DailyMotivation",
            "#Sfurtidayaka",
        ],
    ),
    "business": CategoryTheme(
        key="business",
        label_kn="ವ್ಯವಹಾರ ಮತ್ತು ಯಶಸ್ಸು",
        label_en="Business & Success",
        voice="kn-IN-GaganNeural",
        bg_top=(8, 22, 34),
        bg_bottom=(12, 48, 52),
        glow_primary=(24, 210, 178),
        glow_secondary=(52, 132, 255),
        accent=(46, 235, 196),
        accent_soft=(191, 250, 238),
        motif="growth",
        chord_freqs=(196.0, 246.94, 293.66, 392.0),  # G major confident
        hashtags=[
            "#KannadaBusiness",
            "#KannadaEntrepreneur",
            "#BusinessKannada",
            "#SuccessMindset",
            "#KannadaReels",
            "#StartupKarnataka",
            "#FinancialFreedom",
            "#KannadaMotivation",
        ],
    ),
    "love": CategoryTheme(
        key="love",
        label_kn="ಪ್ರೀತಿ ಮತ್ತು ಸಂಬಂಧಗಳು",
        label_en="Love & Relationships",
        voice="kn-IN-SapnaNeural",
        bg_top=(42, 12, 38),
        bg_bottom=(84, 18, 52),
        glow_primary=(255, 92, 152),
        glow_secondary=(255, 166, 130),
        accent=(255, 138, 184),
        accent_soft=(255, 214, 232),
        motif="hearts",
        chord_freqs=(261.63, 329.63, 392.0, 493.88),  # Cmaj7 tender
        hashtags=[
            "#KannadaLove",
            "#KannadaLoveQuotes",
            "#Preethi",
            "#KannadaFeelings",
            "#KannadaReels",
            "#RelationshipGoals",
            "#KannadaStatus",
            "#LoveStoryKannada",
        ],
    ),
    "friends": CategoryTheme(
        key="friends",
        label_kn="ಸ್ನೇಹ ಬಂಧ",
        label_en="Friendship",
        voice="kn-IN-SapnaNeural",
        bg_top=(10, 26, 56),
        bg_bottom=(18, 52, 82),
        glow_primary=(72, 198, 255),
        glow_secondary=(255, 184, 82),
        accent=(112, 218, 255),
        accent_soft=(204, 242, 255),
        motif="constellation",
        chord_freqs=(293.66, 369.99, 440.0, 587.33),  # D major bright
        hashtags=[
            "#KannadaFriendship",
            "#Sneha",
            "#FriendsForever",
            "#KannadaFriends",
            "#KannadaReels",
            "#TrueFriendship",
            "#BestFriends",
            "#KannadaStatus",
        ],
    ),
    "life": CategoryTheme(
        key="life",
        label_kn="ಜೀವನ ಪಾಠಗಳು",
        label_en="Life Lessons",
        voice="kn-IN-GaganNeural",
        bg_top=(12, 30, 28),
        bg_bottom=(28, 42, 34),
        glow_primary=(245, 194, 78),
        glow_secondary=(96, 200, 152),
        accent=(245, 206, 108),
        accent_soft=(248, 234, 192),
        motif="lantern",
        chord_freqs=(174.61, 220.0, 261.63, 329.63),  # Fmaj7 calm reflective
        hashtags=[
            "#KannadaLifeLessons",
            "#JeevanaPata",
            "#KannadaWisdom",
            "#KannadaThoughts",
            "#KannadaReels",
            "#PositiveVibes",
            "#KannadaQuotes",
            "#Karnataka",
        ],
    ),
}
