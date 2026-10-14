"""
Batch Video Generation Pipeline for PixVerse
Automates 10 videos: Account Creation -> Generation -> Polling -> Unwatermarked Download.
Maintains state in batch_manifest.json for 100% resumability.
"""

import json
import os
import sys
import time
from typing import Dict, List, Any

# Ensure local imports work
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.append(PROJECT_DIR)

from temp_mail import TempMailIO
from turnstile_solver import TurnstileSolver
from pixverse_client import PixverseClient
from register_account import run_pipeline as create_new_account

MANIFEST_FILE = os.path.join(PROJECT_DIR, "batch_manifest.json")
ACCOUNTS_FILE = os.path.join(PROJECT_DIR, "accounts.json")
OUTPUTS_DIR = os.path.join(PROJECT_DIR, "outputs")

PROMPTS = [
    "A fluffy golden retriever puppy running through a field of yellow sunflowers, cinematic golden hour light",
    "Cyberpunk samurai standing on a neon-lit Tokyo rooftop in heavy rain, reflections of hologram signs",
    "A majestic blue hummingbird sipping nectar from an exotic glowing flower, macro slow motion",
    "Futuristic spaceship cruising slowly past massive colorful Saturn rings in deep space, starfield",
    "A curious red panda climbing a bamboo tree in the misty mountains of Nepal, photorealistic",
    "Ancient stone temple hidden deep inside a dense tropical jungle with water cascades, volumetric light rays",
    "A cute cartoon stickman riding a skateboard through a minimalist hand-drawn city with colorful graffiti",
    "Cozy rustic coffee shop on a rainy afternoon, warm ambient lighting, steaming latte on a wooden table",
    "A regal snow owl taking flight over a vast snow-covered pine forest at twilight",
    "Fantasy magical glowing crystal cave with underground turquoise river and luminescent mushrooms"
]

def load_manifest() -> Dict[str, Any]:
    if os.path.exists(MANIFEST_FILE):
        try:
            with open(MANIFEST_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass

    # Initial manifest
    tasks = []
    for i, p in enumerate(PROMPTS, 1):
        filename = f"video_{i:02d}.mp4"
        tasks.append({
            "id": i,
            "prompt": p,
            "status": "pending",  # pending -> queued -> downloaded
            "account_email": None,
            "account_token": None,
            "video_id": None,
            "cdn_url": None,
            "output_file": os.path.join(OUTPUTS_DIR, filename)
        })
    manifest = {"tasks": tasks}
    save_manifest(manifest)
    return manifest

def save_manifest(manifest: Dict[str, Any]):
    os.makedirs(OUTPUTS_DIR, exist_ok=True)
    with open(MANIFEST_FILE, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

def load_accounts() -> List[Dict]:
    if os.path.exists(ACCOUNTS_FILE):
        try:
            with open(ACCOUNTS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return []

def get_account_with_credits(required_credits: int = 30) -> Dict[str, Any]:
    """Finds an existing account with >= 30 credits or creates a fresh one."""
    accounts = load_accounts()
    for acc in reversed(accounts):
        token = acc.get("token")
        if not token:
            continue
        try:
            pix = PixverseClient(token=token)
            c_info = pix.get_credits().get("Resp", {})
            pkg_credits = c_info.get("credit_package", 0)
            if pkg_credits >= required_credits:
                print(f"[+] Found account with {pkg_credits} credits: {acc['email']}")
                return acc
        except Exception as e:
            print(f"[!] Warning checking credits for {acc.get('email')}: {e}")

    print("[*] No existing account has sufficient credits. Creating a new account...")
    new_acc = create_new_account()
    if not new_acc:
        raise RuntimeError("Failed to create new PixVerse account.")
    return new_acc

def submit_task(task: Dict[str, Any]) -> bool:
    """Submits T2V generation for a pending task."""
    acc = get_account_with_credits(30)
    token = acc["token"]
    pix = PixverseClient(token=token)
    
    print(f"\n[*] Submitting Task #{task['id']}: \"{task['prompt'][:50]}...\"")
    data = pix.generate_video_t2v(
        prompt=task["prompt"],
        aspect_ratio="16:9",
        duration=5,
        model="v4.5",
        quality="540p",
        watermark=1
    )
    print("    API Response:", data)
    
    if data.get("ErrCode") == 0:
        v_info = data.get("Resp", {})
        vid_id = v_info.get("video_id")
        task["status"] = "queued"
        task["account_email"] = acc["email"]
        task["account_token"] = token
        task["video_id"] = str(vid_id)
        task["submitted_at"] = time.time()
        print(f"[+] Task #{task['id']} queued! Video ID: {vid_id}")
        return True
    else:
        print(f"[-] Task #{task['id']} submission failed: {data.get('ErrMsg')}")
        return False

def extract_and_download_videos_for_account(token: str, tasks: List[Dict[str, Any]]):
    """
    Opens 1 isolated Chrome window to fetch video URLs for the given account's tasks,
    then downloads clean unwatermarked files via /ori/ using curl_cffi.
    """
    import nodriver as uc
    import asyncio
    import subprocess
    from curl_cffi import requests

    # Pre-flight kill
    subprocess.run(["cmd.exe", "/c", "taskkill /F /IM chrome.exe /T"],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    target_video_ids = [t["video_id"] for t in tasks if t["status"] == "queued" and t["video_id"]]
    if not target_video_ids:
        return

    print(f"\n[*] Launching single browser session to extract URLs for {len(target_video_ids)} video(s)...")

    async def _extract():
        browser = await uc.start(headless=False)
        page = await browser.get("https://app.pixverse.ai")
        await asyncio.sleep(1)

        # Set cookies
        await page.evaluate(f'''(() => {{
            document.cookie = "_ai_token={token}; path=/; domain=.pixverse.ai; max-age=2592000";
            document.cookie = "_ai_share_token={token}; path=/; domain=.pixverse.ai; max-age=2592000";
        }})()''')

        page = await browser.get("https://app.pixverse.ai/creation/video")
        await asyncio.sleep(4)

        results = {}
        for vid_id in target_video_ids:
            # Check card status and click matching card
            info = await page.evaluate(f'''(() => {{
                const els = Array.from(document.querySelectorAll('[data-id]'));
                const el = els.find(e => e.getAttribute('data-id') === '{vid_id}');
                if (!el) return {{ status: 'NOT_FOUND' }};
                const text = el.parentElement ? el.parentElement.innerText : '';
                const isGenerating = text.includes('generating') || text.includes('%');
                if (!isGenerating) {{
                    el.scrollIntoView();
                    el.click();
                }}
                return {{ isGenerating, text }};
            }})()''')

            is_gen = False
            if isinstance(info, list):
                for item in info:
                    if item[0] == 'isGenerating':
                        is_gen = (item[1].get('value') == 'true' or item[1].get('value') is True)

            if is_gen:
                print(f"    Video {vid_id} is still rendering...")
                results[vid_id] = None
            else:
                await asyncio.sleep(2.5)
                # Grab video src excluding background promo
                v_src = await page.evaluate('''(() => {
                    const vs = Array.from(document.querySelectorAll('video')).map(v => v.src || v.currentSrc);
                    const filtered = vs.filter(s => s && s.includes('.mp4') && !s.includes('En-720-Pix'));
                    return filtered[0] || null;
                })()''')
                results[vid_id] = v_src

        browser.stop()
        return results

    extracted_map = {}
    try:
        extracted_map = uc.loop().run_until_complete(_extract())
    except Exception as e:
        print(f"[!] Extraction exception: {e}")
    finally:
        subprocess.run(["cmd.exe", "/c", "taskkill /F /IM chrome.exe /T"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # Now download files using clean /ori/ CDN path
    for t in tasks:
        vid_id = t.get("video_id")
        raw_url = extracted_map.get(vid_id)
        if raw_url and isinstance(raw_url, str):
            clean_url = raw_url.replace("/media/web/", "/media/web/ori/").replace("%2Fmedia%2Fweb%2F", "%2Fmedia%2Fweb%2Fori%2F")
            print(f"[+] Downloading Task #{t['id']} unwatermarked from: {clean_url}")
            r = requests.get(clean_url, impersonate="chrome120")
            if r.status_code == 200:
                with open(t["output_file"], "wb") as f:
                    f.write(r.content)
                t["status"] = "downloaded"
                t["cdn_url"] = clean_url
                t["size_bytes"] = len(r.content)
                print(f"[+] Task #{t['id']} SAVED ({len(r.content)} bytes) -> {t['output_file']}")
            else:
                print(f"[-] Download failed with status {r.status_code}")

def run_batch():
    print("=" * 65)
    print(">>> PIXVERSE 10-VIDEO AUTOMATED BATCH PIPELINE")
    print("=" * 65)

    manifest = load_manifest()
    
    # 1. Submit all pending tasks
    pending_tasks = [t for t in manifest["tasks"] if t["status"] == "pending"]
    if pending_tasks:
        print(f"[*] Found {len(pending_tasks)} pending tasks to submit...")
        for task in pending_tasks:
            submit_task(task)
            save_manifest(manifest)
            time.sleep(2)
    
    # 2. Monitor and download queued tasks
    queued_tasks = [t for t in manifest["tasks"] if t["status"] == "queued"]
    if not queued_tasks:
        print("[*] All tasks are already completed!")
        return

    print(f"\n[*] Waiting for {len(queued_tasks)} queued video(s) to render...")
    # Group queued tasks by account_token
    accounts_map = {}
    for t in queued_tasks:
        tok = t["account_token"]
        if tok not in accounts_map:
            accounts_map[tok] = []
        accounts_map[tok].append(t)

    # Initial wait for rendering
    print("[*] Waiting 75 seconds for GPU cluster to complete render passes...")
    time.sleep(75)

    max_retries = 6
    for attempt in range(1, max_retries + 1):
        remaining_queued = [t for t in manifest["tasks"] if t["status"] == "queued"]
        if not remaining_queued:
            print("\n[SUCCESS] All 10 videos generated and downloaded successfully!")
            break

        print(f"\n--- Checking Download Status (Pass {attempt}/{max_retries}) ---")
        for tok, task_group in accounts_map.items():
            extract_and_download_videos_for_account(tok, task_group)
            save_manifest(manifest)

        remaining_queued = [t for t in manifest["tasks"] if t["status"] == "queued"]
        if remaining_queued and attempt < max_retries:
            print(f"[*] {len(remaining_queued)} video(s) still in progress. Waiting 30s before next check...")
            time.sleep(30)

    print("\n" + "=" * 65)
    print(">>> BATCH GENERATION SUMMARY")
    print("=" * 65)
    for t in manifest["tasks"]:
        status_icon = "✓" if t["status"] == "downloaded" else "✗"
        print(f"[{status_icon}] Task #{t['id']:02d}: {t['status'].upper()} - {os.path.basename(t['output_file'])}")
        if t.get("cdn_url"):
            print(f"     URL: {t['cdn_url']}")

if __name__ == "__main__":
    run_batch()
