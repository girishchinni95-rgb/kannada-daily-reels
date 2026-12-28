"""FREE Official Instagram Graph API Reels uploader + public HTTPS video hosting helpers."""

from __future__ import annotations

import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import requests


def upload_to_github_release(video_path: Path) -> Optional[str]:
    """Upload MP4 as a public GitHub Release asset (100% FREE hosting inside GitHub Actions)."""
    token = os.getenv("GITHUB_TOKEN", "").strip()
    repo = os.getenv("GITHUB_REPOSITORY", "").strip()
    if not token or not repo:
        raise RuntimeError(
            "VIDEO_HOST=github_release requires GITHUB_TOKEN and GITHUB_REPOSITORY "
            "(provided automatically inside GitHub Actions on a public repo)."
        )

    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    tag = "reel-latest"
    api_base = f"https://api.github.com/repos/{repo}"

    # Reuse or recreate a single rolling release tag so repo stays clean & tiny
    rel_resp = requests.get(f"{api_base}/releases/tags/{tag}", headers=headers, timeout=30)
    if rel_resp.status_code == 200:
        release = rel_resp.json()
        # Delete previous assets so storage doesn't grow
        for asset in release.get("assets", []):
            requests.delete(f"{api_base}/releases/assets/{asset['id']}", headers=headers, timeout=30)
    else:
        create_resp = requests.post(
            f"{api_base}/releases",
            headers=headers,
            json={
                "tag_name": tag,
                "name": "Latest Daily Kannada Reel (Auto)",
                "body": "Temporary public asset URL for Instagram Graph API Reels ingestion.",
                "draft": False,
                "prerelease": False,
            },
            timeout=30,
        )
        create_resp.raise_for_status()
        release = create_resp.json()

    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    asset_name = f"kannada_reel_{stamp}.mp4"
    upload_url = release["upload_url"].split("{")[0]
    with video_path.open("rb") as fh:
        up_resp = requests.post(
            upload_url,
            params={"name": asset_name},
            headers={**headers, "Content-Type": "video/mp4"},
            data=fh,
            timeout=180,
        )
    up_resp.raise_for_status()
    download_url = up_resp.json()["browser_download_url"]
    print(f"[host] Uploaded public Reel asset to GitHub Releases: {download_url}")
    return download_url


def upload_to_cloudinary(video_path: Path) -> str:
    """Upload MP4 via Cloudinary unsigned upload preset (free tier: 25GB/month)."""
    cloud = os.getenv("CLOUDINARY_CLOUD_NAME", "").strip()
    preset = os.getenv("CLOUDINARY_UPLOAD_PRESET", "").strip()
    if not cloud or not preset:
        raise RuntimeError(
            "VIDEO_HOST=cloudinary requires CLOUDINARY_CLOUD_NAME and CLOUDINARY_UPLOAD_PRESET."
        )
    url = f"https://api.cloudinary.com/v1_1/{cloud}/video/upload"
    with video_path.open("rb") as fh:
        resp = requests.post(
            url,
            data={"upload_preset": preset},
            files={"file": (video_path.name, fh, "video/mp4")},
            timeout=180,
        )
    resp.raise_for_status()
    secure_url = resp.json()["secure_url"]
    print(f"[host] Uploaded Reel to Cloudinary: {secure_url}")
    return secure_url


def host_video_publicly(video_path: Path) -> str:
    """Return a public HTTPS URL reachable by Meta's Instagram servers."""
    host_mode = os.getenv("VIDEO_HOST", "github_release").strip().lower()
    if host_mode == "github_release":
        url = upload_to_github_release(video_path)
        assert url is not None
        return url
    if host_mode == "cloudinary":
        return upload_to_cloudinary(video_path)
    if host_mode == "custom_url":
        base = os.getenv("CUSTOM_VIDEO_BASE_URL", "").strip().rstrip("/")
        if not base:
            raise RuntimeError("VIDEO_HOST=custom_url requires CUSTOM_VIDEO_BASE_URL.")
        return f"{base}/{video_path.name}"
    raise ValueError(f"Unsupported VIDEO_HOST='{host_mode}'. Use github_release, cloudinary, or custom_url.")


def publish_instagram_reel(
    video_url: str,
    caption: str,
    cover_url: Optional[str] = None,
    poll_timeout_sec: int = 240,
) -> dict:
    """Publish a Reel via the official FREE Instagram Graph API.

    Supports both:
    - IG_API_MODE=facebook_login  -> https://graph.facebook.com/{ver}
    - IG_API_MODE=instagram_login -> https://graph.instagram.com/{ver}
    """
    ig_user_id = os.getenv("IG_USER_ID", "").strip()
    access_token = os.getenv("IG_ACCESS_TOKEN", "").strip()
    version = os.getenv("IG_GRAPH_VERSION", "v21.0").strip() or "v21.0"
    api_mode = os.getenv("IG_API_MODE", "facebook_login").strip().lower()

    if not ig_user_id or not access_token:
        raise RuntimeError(
            "Missing IG_USER_ID or IG_ACCESS_TOKEN. "
            "Configure them in .env or GitHub Actions Secrets to enable auto-publishing."
        )

    graph_host = "graph.instagram.com" if api_mode == "instagram_login" else "graph.facebook.com"
    base = f"https://{graph_host}/{version}"

    # Step 1: Create Reels media container
    payload = {
        "media_type": "REELS",
        "video_url": video_url,
        "caption": caption,
        "share_to_feed": "true",
        "access_token": access_token,
    }
    if cover_url:
        payload["cover_url"] = cover_url

    create_resp = requests.post(f"{base}/{ig_user_id}/media", data=payload, timeout=60)
    if create_resp.status_code >= 400:
        raise RuntimeError(f"IG create container failed ({create_resp.status_code}): {create_resp.text}")
    creation_id = create_resp.json()["id"]
    print(f"[instagram] Created Reel container: {creation_id}. Waiting for processing...")

    # Step 2: Poll container status until FINISHED
    deadline = time.time() + poll_timeout_sec
    while time.time() < deadline:
        status_resp = requests.get(
            f"{base}/{creation_id}",
            params={"fields": "status_code,status", "access_token": access_token},
            timeout=30,
        )
        status_resp.raise_for_status()
        status_data = status_resp.json()
        code = status_data.get("status_code", "")
        print(f"[instagram] Container status: {code}")
        if code == "FINISHED":
            break
        if code in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"IG video processing failed: {status_data}")
        time.sleep(8)
    else:
        raise TimeoutError(f"Timed out waiting for IG container {creation_id} to finish.")

    # Step 3: Publish Reel live!
    pub_resp = requests.post(
        f"{base}/{ig_user_id}/media_publish",
        data={"creation_id": creation_id, "access_token": access_token},
        timeout=60,
    )
    if pub_resp.status_code >= 400:
        raise RuntimeError(f"IG publish failed ({pub_resp.status_code}): {pub_resp.text}")
    result = pub_resp.json()
    print(f"[instagram] Reel published successfully! Media ID: {result.get('id')}")
    return result
