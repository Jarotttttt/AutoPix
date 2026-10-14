"""
Cloudflare Turnstile Solver for PixVerse
Uses a minimal single-instance native Chrome via nodriver,
extracts the token within seconds, and immediately kills the browser.
"""

import os
import subprocess
import time

class TurnstileSolver:
    WORKER_SCRIPT = os.path.join(os.path.dirname(__file__), "solve_worker.py")

    @classmethod
    def get_token(cls, timeout: int = 25) -> str:
        """Runs the worker in an isolated process and captures the solved token."""
        cmd = ["uv", "run", "--with", "nodriver", "python", cls.WORKER_SCRIPT]
        
        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout
            )
            stdout = proc.stdout
            for line in stdout.splitlines():
                if line.startswith("TOKEN_RESULT:"):
                    token = line.replace("TOKEN_RESULT:", "").strip()
                    return token
        except subprocess.TimeoutExpired:
            print("[-] Turnstile worker timed out.")
        except Exception as e:
            print(f"[-] Turnstile worker error: {e}")
        finally:
            try:
                subprocess.run(
                    ["cmd.exe", "/c", "taskkill /F /IM chrome.exe /T"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL
                )
            except Exception:
                pass
        return None


if __name__ == "__main__":
    t0 = time.time()
    tok = TurnstileSolver.get_token()
    elapsed = time.time() - t0
    if tok:
        print(f"[+] Successfully captured Turnstile token in {elapsed:.2f}s!")
        print(f"    Token: {tok[:45]}...")
    else:
        print("[-] Failed to capture Turnstile token.")
