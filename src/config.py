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
    cta_action: str  # Displayed in closing card pill
    comment_prompt_kn: str
    hashtags: List[str]


CATEGORY_ORDER = [
    "inspire",
    "business",
    "money",
    "life",
    "love",
    "friends",
    "family",
    "selfrespect",
]
MORNING_CATEGORIES = ["inspire", "business", "money", "life"]
EVENING_CATEGORIES = ["love", "friends", "family", "selfrespect"]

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
        chord_freqs=(220.0, 277.18, 329.63, 440.0),
        cta_action="SAVE  •  SHARE  •  FOLLOW",
        comment_prompt_kn="ನಿಮಗೆ ಸ್ಫೂರ್ತಿ ನೀಡಿದ್ದರೆ 'YES' ಅಥವಾ 🔥 ಕಾಮೆಂಟ್ ಮಾಡಿ!",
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
        chord_freqs=(196.0, 246.94, 293.66, 392.0),
        cta_action="SAVE  •  SHARE  •  FOLLOW",
        comment_prompt_kn="ನೀವೂ ಉದ್ಯಮ ಆರಂಭಿಸುವ ಕನಸು ಕಾಣುತ್ತಿದ್ದರೆ 'BOSS' ಕಾಮೆಂಟ್ ಮಾಡಿ!",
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
    "money": CategoryTheme(
        key="money",
        label_kn="ಹಣ ಮತ್ತು ಗಳಿಕೆ",
        label_en="Money & Side Hustle",
        voice="kn-IN-GaganNeural",
        bg_top=(14, 20, 14),
        bg_bottom=(24, 44, 28),
        glow_primary=(255, 198, 62),
        glow_secondary=(42, 205, 128),
        accent=(255, 215, 92),
        accent_soft=(255, 242, 190),
        motif="coins",
        chord_freqs=(246.94, 311.13, 369.99, 493.88),
        cta_action="SAVE  •  FOLLOW  •  SHARE",
        comment_prompt_kn="ಹಣಕಾಸಿನ ಟಿಪ್ಸ್ ಬೇಕಾದರೆ 'MONEY' ಕಾಮೆಂಟ್ ಮಾಡಿ! 💰",
        hashtags=[
            "#KannadaFinance",
            "#MoneyTipsKannada",
            "#EarnOnlineKannada",
            "#SideHustleIndia",
            "#FinancialFreedomKannada",
            "#KannadaReels",
            "#Karnataka",
            "#WealthMindset",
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
        chord_freqs=(261.63, 329.63, 392.0, 493.88),
        cta_action="SHARE  •  LIKE  •  FOLLOW",
        comment_prompt_kn="ಈ ಮಾತು ಸತ್ಯ ಅನಿಸಿದರೆ ❤️ ಕಾಮೆಂಟ್ ಮಾಡಿ & ಪ್ರೀತಿಪಾತ್ರರಿಗೆ ಕಳುಹಿಸಿ!",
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
        chord_freqs=(293.66, 369.99, 440.0, 587.33),
        cta_action="TAG FRIEND  •  SHARE",
        comment_prompt_kn="ನಿಮ್ಮ ಆ ಬೆಸ್ಟ್ ಫ್ರೆಂಡ್‌ನನ್ನು ಇಲ್ಲಿ Tag ಮಾಡಿ! 🤝",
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
    "family": CategoryTheme(
        key="family",
        label_kn="ಅಮ್ಮ ಮತ್ತು ಕುಟುಂಬ",
        label_en="Mother & Family",
        voice="kn-IN-SapnaNeural",
        bg_top=(40, 20, 14),
        bg_bottom=(72, 34, 20),
        glow_primary=(255, 158, 72),
        glow_secondary=(255, 112, 128),
        accent=(255, 196, 112),
        accent_soft=(255, 232, 196),
        motif="halo",
        chord_freqs=(220.0, 261.63, 329.63, 392.0),
        cta_action="SHARE  •  SAVE  •  FOLLOW",
        comment_prompt_kn="ಅಮ್ಮ-ಅಪ್ಪನಿಗಾಗಿ ಒಂದು 🙏 ಅಥವಾ ❤️ ಕಾಮೆಂಟ್ ಮಾಡಿ!",
        hashtags=[
            "#AmmaKannada",
            "#KannadaFamily",
            "#ParentsLove",
            "#KannadaEmotional",
            "#KannadaReels",
            "#KannadaStatus",
            "#Karnataka",
            "#KannadaThoughts",
        ],
    ),
    "selfrespect": CategoryTheme(
        key="selfrespect",
        label_kn="ಸ್ವಾಭಿಮಾನ",
        label_en="Self-Respect & Attitude",
        voice="kn-IN-GaganNeural",
        bg_top=(28, 10, 18),
        bg_bottom=(56, 14, 28),
        glow_primary=(255, 86, 86),
        glow_secondary=(255, 188, 74),
        accent=(255, 186, 82),
        accent_soft=(255, 228, 178),
        motif="crown",
        chord_freqs=(185.0, 220.0, 277.18, 369.99),
        cta_action="SAVE  •  SHARE  •  FOLLOW",
        comment_prompt_kn="ಸ್ವಾಭಿಮಾನ ಮುಖ್ಯ ಅನಿಸಿದರೆ 💯 ಕಾಮೆಂಟ್ ಮಾಡಿ!",
        hashtags=[
            "#KannadaAttitude",
            "#Swabhimana",
            "#SelfRespectKannada",
            "#KannadaStatus",
            "#KannadaReels",
            "#KannadaQuotes",
            "#MindsetKannada",
            "#Karnataka",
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
        chord_freqs=(174.61, 220.0, 261.63, 329.63),
        cta_action="SAVE  •  SHARE  •  FOLLOW",
        comment_prompt_kn="ಈ ಪಾಠ ಇಷ್ಟವಾದರೆ 'TRUE' ಕಾಮೆಂಟ್ ಮಾಡಿ!",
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
