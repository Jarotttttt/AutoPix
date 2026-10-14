# 🚀 AutoPix v4.0 (Headless API Edition)

<p align="center">
  <img src="https://img.shields.io/badge/version-4.0-7C3AED?style=flat-square" alt="Version 4.0"/>
  <img src="https://img.shields.io/badge/python-3.10%2B-2563EB?style=flat-square" alt="Python 3.10+"/>
  <img src="https://img.shields.io/badge/architecture-Headless%20API-10B981?style=flat-square" alt="Headless API"/>
  <img src="https://img.shields.io/badge/bypass-TLS%20JA3%20%2B%20Turnstile-FF5722?style=flat-square" alt="Anti-Bot Bypass"/>
  <img src="https://img.shields.io/badge/license-MIT-F59E0B?style=flat-square" alt="License MIT"/>
</p>

<p align="center">
  <b>Generasi baru otomatisasi platform PixVerse berbasis Reverse-Engineered Internal REST API</b> — <br/>
  Pembuatan akun otomatis berulang, bypass Cloudflare Turnstile hemat memori, dan unduhan video master asli <b>100% bebas watermark</b> langsung dari CDN.
</p>

---

## ⚡ Apa yang Baru di v4.0?

Versi 4.0 merupakan perombakan arsitektur dari versi sebelumnya (v3.0 berbasis SeleniumBase):
- **Level 1 Pure HTTP Engine (`curl_cffi`)**: Meniru TLS Fingerprint (JA3/JA4) dan HTTP/2 Chrome 120, menembus Cloudflare edge WAF tanpa overhead browser.
- **Resource & Thermal Guard**: Solver captcha Turnstile berjalan di sub-proses terisolasi dengan auto-kill process (`0 zombie Chrome`, hemat CPU & RAM di laptop tipis).
- **Zero-Watermark Native CDN Routing**: Mengarahkan unduhan otomatis ke master render `/media/web/ori/` pada CDN PixVerse, menghasilkan video asli resolusi penuh tanpa watermark tanpa memerlukan cropping.
- **Temp-Mail.io REST Ingestion**: Pembuatan email dan polling kode OTP 8-karakter otomatis via REST API dengan domain terverifikasi `@olipii.com`.

---

## 📂 Struktur Modul

```text
├── temp_mail.py          # Klien REST API temp-mail.io (@olipii.com)
├── solve_worker.py       # Isolated Cloudflare Turnstile solver
├── turnstile_solver.py   # Process controller & RAM guard
├── pixverse_client.py    # HTTP client PixVerse API (Register, Credits, T2V)
├── register_account.py   # Pipeline pembuatan akun baru otomatis
├── generate_video.py     # CLI generator video & auto-downloader unwatermarked
├── accounts.example.json # Contoh format database akun lokal
├── requirements.txt      # Dependensi pustaka Python
└── outputs/              # Direktori penyimpanan file video MP4
```

---

## 🛠️ Instalasi & Persiapan

### 1. Pasang Dependensi
```bash
pip install -r requirements.txt
```
*(Atau jalankan instan via `uv run` tanpa instalasi manual).*

---

## 🚀 Penggunaan

### 1. Buat Akun Baru Otomatis
```bash
python register_account.py
```
*(Otomatis membuat email `@olipii.com`, menyelesaikan captcha Turnstile, mendaftarkan akun, dan menyimpan token JWT ke `accounts.json` dengan jatah 60 credits package + 3x kuota High Quality).*

### 2. Generate Video
```bash
python generate_video.py --prompt "A cute cat running happily in a flower field" --aspect 16:9 --duration 5
```
*(Otomatis menggunakan akun terbaru dari `accounts.json`, memanggil API PixVerse v4.5, dan langsung mengunduh video master tanpa watermark ke folder `outputs/`).*

---

## 📝 Lisensi & Disclaimer
Proyek ini dilisensikan di bawah lisensi MIT.
Dibuat untuk tujuan edukasi, riset arsitektur jaringan, dan pengujian otomasi.
