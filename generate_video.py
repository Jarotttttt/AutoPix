"""
PixVerse Video Generation Script
Generates video using the latest registered account or specific token.
"""

import argparse
import json
import os
import sys
from typing import Optional
from pixverse_client import PixverseClient

ACCOUNTS_FILE = os.path.join(os.path.dirname(__file__), "accounts.json")

def load_latest_account():
    if not os.path.exists(ACCOUNTS_FILE):
        raise FileNotFoundError(f"Accounts file not found at {ACCOUNTS_FILE}. Run register_account.py first.")
    with open(ACCOUNTS_FILE, "r", encoding="utf-8") as f:
        accounts = json.load(f)
    if not accounts:
        raise ValueError("No accounts available in accounts.json")
    return accounts[-1]

def get_clean_video_url(raw_url: str) -> str:
    """
    Transforms watermarked web preview URL into original lossless raw CDN URL.
    PixVerse stores clean unwatermarked renders under /media/web/ori/.
    """
    if "/media/web/ori/" in raw_url or "%2Fmedia%2Fweb%2Fori%2F" in raw_url:
        return raw_url
    url = raw_url.replace("/media/web/", "/media/web/ori/")
    url = url.replace("%2Fmedia%2Fweb%2F", "%2Fmedia%2Fweb%2Fori%2F")
    return url

def download_video(video_url: str, output_path: str) -> Optional[str]:
    from curl_cffi import requests
    clean_url = get_clean_video_url(video_url)
    print(f"[*] Downloading clean unwatermarked video from: {clean_url}")
    r = requests.get(clean_url, impersonate="chrome120")
    if r.status_code == 200:
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, "wb") as f:
            f.write(r.content)
        print(f"[+] Clean video saved ({len(r.content)} bytes) to: {output_path}")
        return output_path
    else:
        print(f"[-] Failed to download from clean URL (status {r.status_code}), falling back to raw URL...")
        r = requests.get(video_url, impersonate="chrome120")
        if r.status_code == 200:
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            with open(output_path, "wb") as f:
                f.write(r.content)
            return output_path
        return None

def generate(prompt: str, aspect_ratio: str = "16:9", duration: int = 5, quality: str = "540p", model: str = "v4.5"):
    account = load_latest_account()
    print(f"[*] Using account: {account['email']}")
    
    pix = PixverseClient(token=account["token"])
    
    # Check credits before
    c_before = pix.get_credits().get("Resp", {})
    print(f"[*] Credit balance before: {c_before.get('credit_package')} credits, {c_before.get('high_quality_times')} HQ times")
    
    print(f"[*] Submitting T2V request: \"{prompt}\" (aspect: {aspect_ratio}, duration: {duration}s, model: {model})...")
    data = pix.generate_video_t2v(
        prompt=prompt,
        aspect_ratio=aspect_ratio,
        duration=duration,
        model=model,
        quality=quality
    )
    print("API Response:", data)
    
    if data.get("ErrCode") == 0:
        v_info = data.get("Resp", {})
        vid_id = v_info.get("video_id")
        cost = v_info.get("cost_credits")
        print(f"[+] SUCCESS! Video Generation Task Queued.")
        print(f"    Video ID: {vid_id}")
        print(f"    Cost:     {cost} credits")
        
        # Check credits after
        c_after = pix.get_credits().get("Resp", {})
        print(f"[*] Credit balance after: {c_after.get('credit_package')} credits remaining")
        return v_info
    else:
        print(f"[-] Generation failed: {data.get('ErrMsg')}")
        return None

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate video using PixVerse API")
    parser.add_argument("--prompt", type=str, default="A cute stickman running happily in a minimalist black and white world", help="Video prompt")
    parser.add_argument("--aspect", type=str, default="16:9", help="Aspect ratio (16:9 or 9:16)")
    parser.add_argument("--duration", type=int, default=5, help="Duration in seconds (5)")
    args = parser.parse_args()
    
    generate(prompt=args.prompt, aspect_ratio=args.aspect, duration=args.duration)
