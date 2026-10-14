"""
Isolated Turnstile Solver Worker
Runs nodriver in an isolated process to cleanly terminate all handles.
"""

import asyncio
import sys
import subprocess
import nodriver as uc

SITEKEY = "0x4AAAAAAATSS5Nb9KyiA05l"
TARGET_URL = "https://app.pixverse.ai/register"

def kill_chromes():
    try:
        subprocess.run(
            ["cmd.exe", "/c", "taskkill /F /IM chrome.exe /T"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=5
        )
    except Exception:
        pass

async def solve():
    kill_chromes()
    browser = None
    token = None
    try:
        browser = await uc.start(headless=False)
        page = await browser.get(TARGET_URL)
        await asyncio.sleep(2.5)

        js_code = f"""
        new Promise((resolve) => {{
            const div = document.querySelector('div[class*="[#232323]"]') || document.body;
            
            function onLoaded() {{
                try {{
                    window.turnstile.render(div, {{
                        sitekey: '{SITEKEY}',
                        theme: 'dark',
                        callback: (tok) => resolve({{ token: tok }}),
                        'error-callback': (err) => resolve({{ error: 'ERR_' + err }})
                    }});
                }} catch(e) {{
                    resolve({{ error: e.message }});
                }}
            }}

            if (typeof window.turnstile !== 'undefined') {{
                onLoaded();
            }} else {{
                const s = document.createElement('script');
                s.src = 'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit';
                s.onload = () => setTimeout(onLoaded, 500);
                s.onerror = () => resolve({{ error: 'SCRIPT_LOAD_FAIL' }});
                document.head.appendChild(s);
            }}
        }})
        """
        res = await page.evaluate(js_code, await_promise=True)
        if isinstance(res, dict) and "token" in res:
            token = res["token"]
        elif isinstance(res, list):
            for item in res:
                if isinstance(item, (list, tuple)) and item[0] == "token":
                    val_obj = item[1]
                    if isinstance(val_obj, dict) and "value" in val_obj:
                        token = val_obj["value"]
                    elif isinstance(val_obj, str):
                        token = val_obj
        elif isinstance(res, str) and len(res) > 50:
            token = res

    finally:
        kill_chromes()

    if token:
        print(f"TOKEN_RESULT:{token}")
        sys.exit(0)
    else:
        sys.exit(1)

if __name__ == "__main__":
    uc.loop().run_until_complete(solve())
