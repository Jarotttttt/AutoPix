"""
PixVerse Automated Account Creator Pipeline
Full automated registration with temp-mail.io (@olipii.com) and Turnstile solver.
"""

import json
import os
import random
import string
import time
from temp_mail import TempMailIO
from turnstile_solver import TurnstileSolver
from pixverse_client import PixverseClient

ACCOUNTS_FILE = os.path.join(os.path.dirname(__file__), "accounts.json")

def generate_credentials():
    rand_suffix = "".join(random.choices(string.ascii_lowercase + string.digits, k=5))
    username = f"user_{rand_suffix}"
    # Password requiring upper, lower, digit, special char
    password = f"Pix{rand_suffix.capitalize()}#2026!"
    return username, password

def save_account(account_data):
    accounts = []
    if os.path.exists(ACCOUNTS_FILE):
        try:
            with open(ACCOUNTS_FILE, "r", encoding="utf-8") as f:
                accounts = json.load(f)
        except Exception:
            accounts = []
    accounts.append(account_data)
    with open(ACCOUNTS_FILE, "w", encoding="utf-8") as f:
        json.dump(accounts, f, indent=2)
    print(f"[+] Account saved to {ACCOUNTS_FILE}")

def run_pipeline():
    print("=" * 60)
    print(">>> STARTING PIXVERSE AUTOMATED REGISTRATION PIPELINE")
    print("=" * 60)

    # 1. Create Temporary Email
    print("\n[Step 1] Creating temporary email on temp-mail.io (domain: olipii.com)...")
    mail = TempMailIO()
    mail_data = mail.create_email(domain="olipii.com")
    email = mail_data["email"]
    mail_token = mail_data["token"]
    username, password = generate_credentials()
    print(f"    Email:    {email}")
    print(f"    Username: {username}")
    print(f"    Password: {password}")

    # 2. Solve Cloudflare Turnstile for OTP Request
    print("\n[Step 2] Obtaining Turnstile token for verification code...")
    t0 = time.time()
    turnstile_tok1 = TurnstileSolver.get_token()
    if not turnstile_tok1:
        print("[-] Failed to solve Turnstile for OTP request.")
        mail.delete_email(email, mail_token)
        return None
    print(f"[+] Solved in {time.time() - t0:.2f}s!")

    # 3. Request OTP from Pixverse
    print(f"\n[Step 3] Requesting verification OTP for {email}...")
    pix = PixverseClient()
    otp_resp = pix.request_verification_code(username, email, password, turnstile_tok1)
    print("    API Response:", otp_resp)

    if otp_resp.get("ErrCode") != 0:
        print(f"[-] Failed to request OTP: {otp_resp.get('ErrMsg')}")
        mail.delete_email(email, mail_token)
        return None

    # 4. Wait for OTP from temp-mail.io
    print("\n[Step 4] Listening for incoming OTP email...")
    otp = mail.wait_for_otp(email, timeout=75, poll_interval=3)
    if not otp:
        print("[-] Verification OTP not received within timeout.")
        mail.delete_email(email, mail_token)
        return None
    print(f"[+] Received OTP: {otp}")

    # 5. Solve Turnstile for Register Submit
    print("\n[Step 5] Obtaining Turnstile token for registration submit...")
    t0 = time.time()
    turnstile_tok2 = TurnstileSolver.get_token()
    if not turnstile_tok2:
        print("[-] Failed to solve Turnstile for registration submit.")
        mail.delete_email(email, mail_token)
        return None
    print(f"[+] Solved in {time.time() - t0:.2f}s!")

    # 6. Submit Registration
    print("\n[Step 6] Submitting registration to Pixverse...")
    reg_resp = pix.register(username, email, password, otp, turnstile_tok2)
    print("    Register Response:", reg_resp)

    if reg_resp.get("ErrCode") not in (0, None):
        print(f"[-] Registration failed: {reg_resp.get('ErrMsg')}")
        mail.delete_email(email, mail_token)
        return None

    # 7. Login / Verify Session
    print("\n[Step 7] Logging in & inspecting account details...")
    if not pix.token:
        login_resp = pix.login(email, password)
        print("    Login Response:", login_resp)

    # 8. Fetch User Info & Credits
    try:
        user_info = pix.get_user_info()
        print("    User Profile:", user_info)
    except Exception as e:
        user_info = {"error": str(e)}

    try:
        credits_info = pix.get_credits()
        print("    Credit Balance:", credits_info)
    except Exception as e:
        credits_info = {"error": str(e)}

    # 9. Save Account Info
    account_record = {
        "email": email,
        "username": username,
        "password": password,
        "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "token": pix.token,
        "user_info": user_info,
        "credits": credits_info,
        "temp_mail_token": mail_token
    }
    save_account(account_record)

    print("\n" + "=" * 60)
    print("[SUCCESS] PIXVERSE ACCOUNT CREATED SUCCESSFULLY!")
    print(f"Email:    {email}")
    print(f"Password: {password}")
    print(f"Token:    {pix.token[:30] if pix.token else 'N/A'}...")
    print(f"Credits:  {credits_info}")
    print("=" * 60)

    return account_record

if __name__ == "__main__":
    run_pipeline()
