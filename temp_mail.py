"""
Temp-Mail.io Client API
Scraped & Reverse Engineered from https://temp-mail.io web app
Target default domain: olipii.com
"""

import random
import string
import time
import re
from typing import Dict, List, Optional
from curl_cffi import requests

class TempMailIO:
    BASE_URL = "https://api.internal.temp-mail.io/api"
    DEFAULT_DOMAIN = "olipii.com"

    def __init__(self, impersonate: str = "chrome120"):
        self.session = requests.Session(impersonate=impersonate)
        self.session.headers.update({
            "Content-Type": "application/json",
            "Application-Name": "web",
            "Application-Version": "2.4.2",
            "X-CORS-Header": "iaWg3pchvFx48fY",
            "Referer": "https://temp-mail.io/",
            "Origin": "https://temp-mail.io",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        })

    def get_domains(self) -> List[str]:
        """Fetch all public domains currently available."""
        url = f"{self.BASE_URL}/v4/domains"
        resp = self.session.get(url, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        return [d["name"] for d in data.get("domains", [])]

    def create_email(self, name: Optional[str] = None, domain: str = DEFAULT_DOMAIN) -> Dict[str, str]:
        """
        Create a new temporary email address.
        Returns:
            {"email": "...", "token": "..."}
        """
        if not name:
            # Generate random 10-char alphanumeric string
            name = "".join(random.choices(string.ascii_lowercase + string.digits, k=10))

        url = f"{self.BASE_URL}/v3/email/new"
        payload = {
            "name": name,
            "domain": domain
        }
        resp = self.session.post(url, json=payload, timeout=10)
        resp.raise_for_status()
        return resp.json()

    def get_messages(self, email: str) -> List[Dict]:
        """Fetch all incoming messages for the given email."""
        url = f"{self.BASE_URL}/v3/email/{email}/messages"
        resp = self.session.get(url, timeout=10)
        resp.raise_for_status()
        return resp.json()

    def wait_for_otp(
        self,
        email: str,
        timeout: int = 90,
        poll_interval: int = 3,
        code_regex: str = r"(?:code is|verification code)[\s:]*\n*\s*([A-Za-z0-9]{6,10})"
    ) -> Optional[str]:
        """
        Polls the inbox until an OTP code matching code_regex is found.
        """
        start_time = time.time()
        print(f"[*] Waiting for OTP on {email} (timeout: {timeout}s)...")

        while time.time() - start_time < timeout:
            try:
                messages = self.get_messages(email)
                if messages:
                    for msg in messages:
                        subject = msg.get("subject", "")
                        body_text = msg.get("body_text", "")
                        body_html = msg.get("body_html", "")
                        full_content = f"{subject}\n{body_text}\n{body_html}"

                        # Try targeted regex first
                        matches = re.findall(code_regex, full_content, re.IGNORECASE)
                        if not matches:
                            # Fallback: look for 8-char uppercase alphanumeric code
                            matches = re.findall(r"\b[A-Z0-9]{8}\b", body_text)

                        if matches:
                            otp = matches[0]
                            print(f"[+] Found OTP: {otp} from message: {subject}")
                            return otp
            except Exception as e:
                print(f"[!] Polling warning: {e}")

            time.sleep(poll_interval)

        print("[-] Timeout reached. No OTP found.")
        return None

    def delete_email(self, email: str, token: str) -> bool:
        """Deletes the email inbox."""
        url = f"{self.BASE_URL}/v3/email/{email}"
        resp = self.session.delete(url, json={"token": token}, timeout=10)
        return resp.status_code == 200


if __name__ == "__main__":
    client = TempMailIO()
    
    print("[1] Checking available domains...")
    domains = client.get_domains()
    print("    Domains:", domains)
    if client.DEFAULT_DOMAIN in domains:
        print(f"    [OK] Target domain '{client.DEFAULT_DOMAIN}' is available.")

    print("\n[2] Creating temp email with domain 'olipii.com'...")
    acc = client.create_email()
    print("    Created:", acc)

    print("\n[3] Checking inbox...")
    inbox = client.get_messages(acc["email"])
    print(f"    Messages count: {len(inbox)}")

    print("\n[4] Cleaning up...")
    del_ok = client.delete_email(acc["email"], acc["token"])
    print(f"    Deleted: {del_ok}")
