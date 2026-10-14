"""
PixVerse Client API (Level 1 - Pure HTTP via curl_cffi)
Handles verification code request, registration, login, credits, and video generation.
"""

import uuid
from typing import Dict, Any, Optional
from curl_cffi import requests

class PixverseClient:
    BASE_API = "https://app-api.pixverse.ai/creative_platform"

    def __init__(self, token: Optional[str] = None, device_id: Optional[str] = None):
        self.device_id = device_id or str(uuid.uuid4())
        self.token = token
        self.session = requests.Session(impersonate="chrome120")
        self._update_headers()

    def _update_headers(self):
        headers = {
            "Accept-Language": "en-US,en;q=0.9",
            "Content-Type": "application/json",
            "Origin": "https://app.pixverse.ai",
            "Referer": "https://app.pixverse.ai/",
            "X-Platform": "Web",
            "X-Device-ID": self.device_id,
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
        if self.token:
            headers["Token"] = self.token
            headers["ai-token"] = self.token
        self.session.headers.update(headers)

    def set_token(self, token: str):
        self.token = token
        self._update_headers()

    @staticmethod
    def _extract_token(data: Dict[str, Any]) -> Optional[str]:
        """Extract JWT token from nested PixVerse response."""
        resp_data = data.get("Resp") or data.get("data") or {}
        result_obj = resp_data.get("Result") or {}
        return (
            result_obj.get("Token") or
            resp_data.get("Token") or
            resp_data.get("token") or
            data.get("token")
        )

    def request_verification_code(
        self,
        username: str,
        email: str,
        password: str,
        validate_token: str
    ) -> Dict[str, Any]:
        """
        Request 6-digit OTP from PixVerse to the specified email.
        Requires Username, Mail, Password, and Cloudflare Turnstile token as Validate.
        """
        url = f"{self.BASE_API}/account/getVerificationCode"
        payload = {
            "Username": username,
            "Mail": email,
            "Password": password,
            "Validate": validate_token
        }
        resp = self.session.post(url, json=payload, timeout=15)
        try:
            return resp.json()
        except Exception:
            return {"status_code": resp.status_code, "text": resp.text}

    def register(
        self,
        username: str,
        email: str,
        password: str,
        code: str,
        validate_token: str
    ) -> Dict[str, Any]:
        """
        Register a new account.
        """
        url = f"{self.BASE_API}/account/register"
        payload = {
            "Username": username,
            "Mail": email,
            "Password": password,
            "Code": code,
            "Validate": validate_token
        }
        resp = self.session.post(url, json=payload, timeout=15)
        try:
            data = resp.json()
        except Exception:
            return {"status_code": resp.status_code, "text": resp.text}

        if data.get("ErrCode") == 0:
            token = self._extract_token(data)
            if token:
                self.set_token(token)
        return data

    def login(self, email: str, password: str) -> Dict[str, Any]:
        """
        Login with email and password.
        """
        url = f"{self.BASE_API}/login"
        payload = {
            "email": email,
            "password": password
        }
        resp = self.session.post(url, json=payload, timeout=15)
        try:
            data = resp.json()
        except Exception:
            return {"status_code": resp.status_code, "text": resp.text}

        token = self._extract_token(data)
        if token:
            self.set_token(token)
        return data

    def get_user_info(self) -> Dict[str, Any]:
        """Fetch user profile and account details."""
        url = f"{self.BASE_API}/getUserInfo"
        resp = self.session.get(url, timeout=15)
        resp.raise_for_status()
        return resp.json()

    def get_credits(self) -> Dict[str, Any]:
        """Fetch remaining credits / free generation balance."""
        url = f"{self.BASE_API}/user/credits"
        resp = self.session.get(url, timeout=15)
        resp.raise_for_status()
        return resp.json()

    def generate_video_t2v(
        self,
        prompt: str,
        aspect_ratio: str = "16:9",
        duration: int = 5,
        model: str = "v4.5",
        quality: str = "540p",
        watermark: int = 1
    ) -> Dict[str, Any]:
        """
        Trigger Text-to-Video generation.
        Default model: v4.5, quality: 540p.
        """
        url = f"{self.BASE_API}/video/t2v"
        payload = {
            "prompt": prompt,
            "aspect_ratio": aspect_ratio,
            "duration": duration,
            "model": model,
            "quality": quality,
            "watermark": watermark
        }
        resp = self.session.post(url, json=payload, timeout=25)
        try:
            return resp.json()
        except Exception:
            return {"status_code": resp.status_code, "text": resp.text}

    def get_tasks(self, page: int = 1, page_size: int = 10) -> Dict[str, Any]:
        """Get recent video generation tasks."""
        url = f"{self.BASE_API}/task/list"
        params = {"page": page, "page_size": page_size}
        resp = self.session.get(url, params=params, timeout=15)
        resp.raise_for_status()
        return resp.json()
