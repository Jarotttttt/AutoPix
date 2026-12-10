# 🚀 AutoPix v4.0 (Headless API Edition)

<p align="center">
  <img src="https://img.shields.io/badge/version-4.0-7C3AED?style=flat-square" alt="Version 4.0"/>
  <img src="https://img.shields.io/badge/python-3.10%2B-2563EB?style=flat-square" alt="Python 3.10+"/>
  <img src="https://img.shields.io/badge/architecture-Headless%20API-10B981?style=flat-square" alt="Headless API"/>
  <img src="https://img.shields.io/badge/bypass-TLS%20JA3%20%2B%20Turnstile-FF5722?style=flat-square" alt="Anti-Bot Bypass"/>
  <img src="https://img.shields.io/badge/license-MIT-F59E0B?style=flat-square" alt="License MIT"/>
</p>

<p align="center">
  <b>Headless PixVerse automation pipeline powered by internal REST API integration</b> — <br/>
  Automated account registration, low-memory Cloudflare Turnstile solver isolation, and direct unwatermarked master video downloads from CDN.
</p>

---

## ⚡ What's New in v4.0

Version 4.0 is a full architectural rewrite replacing the earlier SeleniumBase browser workflow with a headless HTTP pipeline:

- **Pure HTTP Client (`curl_cffi`):** Emulates Chrome 120 TLS (JA3/JA4) and HTTP/2 fingerprints without full-browser overhead.
- **Resource & Thermal Guard:** Runs Turnstile verification in an isolated worker subprocess with automatic process cleanup (`turnstile_solver.py`, `solve_worker.py`).
- **Unwatermarked CDN Routing:** Downloads original full-resolution master renders directly from PixVerse `/media/web/ori/` CDN paths.
- **Temp-Mail.io REST Integration:** Automated inbox creation and 8-character OTP polling via `temp_mail.py`.

---

## 📂 Module Structure

```text
├── temp_mail.py          # Temp-Mail.io REST API client
├── solve_worker.py       # Isolated Cloudflare Turnstile solver worker
├── turnstile_solver.py   # Subprocess controller & memory guard
├── pixverse_client.py    # PixVerse API client (registration, credits, text-to-video)
├── register_account.py   # Automated account registration pipeline
├── generate_video.py     # Video generation CLI & unwatermarked CDN downloader
├── batch_runner.py       # Automated 10-video batch orchestrator with manifest checkpointing
├── accounts.example.json # Example local accounts JSON format
├── requirements.txt      # Python dependencies
└── outputs/              # Downloaded MP4 output directory
```

---

## 🛠️ Installation & Setup

### 1. Clone Repository
```bash
git clone https://github.com/Jarotttttt/AutoPix.git
cd AutoPix
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

---

## 🚀 Usage

### 1. Register an Account
```bash
python register_account.py
```

### 2. Generate Video
```bash
python generate_video.py --prompt "A cute cat running happily in a flower field" --aspect 16:9 --duration 5
```

Generated videos are saved directly to `outputs/`.

---

## 📝 License & Disclaimer

This project is licensed under the [MIT License](LICENSE). Built for educational research and network automation testing.
