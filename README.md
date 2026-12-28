# Kannada Daily Animated Instagram Reels Automation (100% FREE)

Automatically creates **animated vertical 1080×1920 Kannada Instagram Reels** every single day — with **natural Kannada voiceover**, **copyright-free background music**, **animated themed backgrounds**, and **automatic Instagram publishing** via **GitHub Actions (₹0 / $0 cost)**.

## Categories Rotated Daily
| Day Rotation | Category | Kannada Title | Default Voice | Animated Theme |
|---|---|---|---|---|
| 1 | `inspire` | ಸ್ಫೂರ್ತಿದಾಯಕ ಕಥೆ | `kn-IN-GaganNeural` (Male) | Golden Sunrise + Mountain Rays |
| 2 | `business` | ವ್ಯವಹಾರ ಮತ್ತು ಯಶಸ್ಸು | `kn-IN-GaganNeural` (Male) | Emerald Growth Chart + Grid |
| 3 | `love` | ಪ್ರೀತಿ ಮತ್ತು ಸಂಬಂಧಗಳು | `kn-IN-SapnaNeural` (Female) | Floating Glowing Hearts & Ripples |
| 4 | `friends` | ಸ್ನೇಹ ಬಂಧ | `kn-IN-SapnaNeural` (Female) | Luminous Friendship Constellation |
| 5 | `life` | ಜೀವನ ಪಾಠಗಳು | `kn-IN-GaganNeural` (Male) | Warm Swaying Lantern & Glow |

---

## Why This Costs ₹0 (100% Free Stack)
- **Scheduler & Compute**: **GitHub Actions** (free daily cron on public repos — runs even when your phone/PC is off!)
- **Kannada Stories**: Built-in curated library of 25 original Kannada stories (`data/stories.json`) with no-repeat tracking (`data/history.json`), PLUS optional **free Gemini API tier** (`gemini-2.5-flash`) for unlimited brand-new daily stories!
- **Kannada Voiceover**: **`edge-tts`** (free neural voices `kn-IN-GaganNeural` & `kn-IN-SapnaNeural`, no API key required!) with free `gTTS` fallback
- **Music**: Built-in royalty-free ambient pad synthesized via `numpy` (zero copyright strikes!)
- **Video Rendering**: Python + Pillow (with HarfBuzz/`libraqm` Kannada shaping + Noto Sans/Serif Kannada) + FFmpeg (1080×1920 H.264/AAC MP4)
- **Video Hosting for Meta**: Rolling public **GitHub Release** asset (`reel-latest`) — free, no S3/paid cloud needed! (Cloudinary free tier also supported)
- **Instagram Publishing**: Official **FREE Meta Instagram Graph API**

---

## Quick Local Run (Test Right Now)
```bash
sudo apt-get install -y ffmpeg fonts-noto-core libraqm-dev
pip install -r requirements.txt

# Generate an animated Kannada Reel locally (rotates automatically)
python -m src.main --category inspire --handle "@your_kannada_page"

# Try any category: inspire | business | love | friends | life | rotate
python -m src.main --category love --voice kn-IN-SapnaNeural
python -m src.main --category business --use-ai   # if GEMINI_API_KEY is set
```
Generated files are saved inside `output/<timestamp>_<category>_<id>/`:
- `kannada_reel_*.mp4` — Ready-to-upload 1080×1920 Instagram Reel
- `cover.jpg` — Thumbnail cover image
- `caption.txt` — Kannada caption + moral + hashtags
- `metadata.json` — Run summary

---

## Free Daily Auto-Upload Setup (GitHub Actions + Instagram)

### Step 1: Push this folder to a **public** GitHub repository
(Public repos get unlimited free GitHub Actions minutes and public Release asset URLs for Meta to fetch the Reel.)
```bash
cd kannada-insta-reels-automation
git init
git add .
git commit -m "feat: daily free Kannada animated Instagram Reels automation"
git branch -M main
git remote add origin https://github.com/<YOUR_USERNAME>/<YOUR_REPO>.git
git push -u origin main
```

### Step 2: Switch Instagram to a **Creator or Business** account (Free)
In the Instagram app: **Settings → Account type and tools → Switch to professional account** (pick Creator or Business).

### Step 3: Get Free Instagram Graph API Credentials
1. Create a free app at [Meta for Developers](https://developers.facebook.com/).
2. Add **Instagram Graph API** (or **Instagram API with Instagram Login**):
   - **Facebook Login mode** (`IG_API_MODE=facebook_login`, default): Link your Instagram Professional account to a Facebook Page, generate a long-lived Page/User Access Token with `instagram_basic`, `instagram_content_publish`, and `pages_read_engagement`, and copy your `IG_USER_ID`.
   - **Instagram Login mode** (`IG_API_MODE=instagram_login`): Use `graph.instagram.com` with `instagram_business_basic` and `instagram_business_content_publish`.
3. *(Optional, for unlimited brand-new AI stories daily)*: Grab a free API key at [Google AI Studio](https://aistudio.google.com/apikey) (`GEMINI_API_KEY`).

### Step 4: Add Secrets in GitHub
Go to your GitHub Repo → **Settings → Secrets and variables → Actions → New repository secret**:
- `IG_USER_ID` — your Instagram Professional Account ID
- `IG_ACCESS_TOKEN` — your long-lived Instagram access token
- `INSTAGRAM_HANDLE` — e.g. `@your_kannada_page` (optional watermark)
- `IG_API_MODE` — `facebook_login` or `instagram_login` (optional)
- `GEMINI_API_KEY` — free Gemini key (optional; without it, the built-in 25-story Kannada library is used automatically!)
- `KANNADA_VOICE` — `auto`, `kn-IN-GaganNeural`, or `kn-IN-SapnaNeural` (optional)

### Step 5: Test & Enjoy!
1. Open the **Actions** tab → **Daily Kannada Animated Reel** → **Run workflow**.
2. Once enabled, GitHub automatically creates and shares a brand-new Kannada animated Reel every day at **7:00 AM IST** (`30 1 * * *` UTC).
   - To change the posting time, edit `cron: "30 1 * * *"` in `.github/workflows/daily_kannada_reel.yml` (UTC = IST minus 5h30m).
   - Even if you haven't connected Instagram tokens yet, the workflow still builds your daily Reel and saves it under **Actions → Artifacts** so you can download and post manually in seconds!

---

## ಕನ್ನಡ ಸಾರಾಂಶ
ಈ ಆಟೊಮೇಷನ್ ಪ್ರತಿದಿನ **ಉಚಿತವಾಗಿ** ಸ್ಫೂರ್ತಿದಾಯಕ ಕಥೆಗಳು, ವ್ಯವಹಾರ, ಪ್ರೀತಿ, ಸ್ನೇಹ ಮತ್ತು ಜೀವನ ಪಾಠಗಳ **ಅನಿಮೇಟೆಡ್ ಕನ್ನಡ ಇನ್‌ಸ್ಟಾಗ್ರಾಮ್ ರೀಲ್ಸ್ (1080×1920)** ತಯಾರಿಸಿ, ನೈಸರ್ಗಿಕ ಕನ್ನಡ ಧ್ವನಿ (`kn-IN-GaganNeural` / `kn-IN-SapnaNeural`) ಮತ್ತು ಕಾಪಿರೈಟ್-ಮುಕ್ತ ಸಂಗೀತದೊಂದಿಗೆ ನೇರವಾಗಿ Instagram ಗೆ ಅಪ್‌ಲೋಡ್ ಮಾಡುತ್ತದೆ!
