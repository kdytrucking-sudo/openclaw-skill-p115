#!/usr/bin/env python3
"""p115_qr_login.py

Generate a 115.com QR code login via p115client and save cookies to a file.
- Creates a QR PNG at /tmp/115-login-qr.png
- Polls scan status until success/expire
- Writes cookies to ~/115-cookies.txt (or --out)

Security: cookies are secrets.
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(Path("~/115-cookies.txt").expanduser()))
    ap.add_argument("--qr", default="/tmp/115-login-qr.png")
    ap.add_argument("--app", default="web")
    ap.add_argument("--timeout", type=int, default=240)
    args = ap.parse_args()

    from p115client.client import P115Client

    # 1) Get token + qrcode url
    resp = P115Client.login_qrcode_token(app=args.app)
    token = resp["data"]
    uid = token["uid"]
    qrcode = token.get("qrcode") or f"https://115.com/scan/dg-{uid}"

    # 2) Write QR png (requires pillow)
    from qrcode import QRCode  # type: ignore

    qr = QRCode(border=2)
    qr.add_data(qrcode)
    img = qr.make_image(fill_color="black", back_color="white")
    img.save(args.qr)

    print(f"QR_PNG={args.qr}")
    print(f"UID={uid}")

    # 3) Poll status
    deadline = time.time() + args.timeout
    status = None
    while time.time() < deadline:
        s = P115Client.login_qrcode_scan_status(token)
        status = (s.get("data") or {}).get("status")
        if status == 2:
            break
        time.sleep(2)

    if status != 2:
        raise SystemExit(f"Login not completed (status={status}). Try again.")

    # 4) Fetch cookies
    r = P115Client.login_qrcode_scan_result(uid, app=args.app)

    # Save raw response for debugging (local file; contains secrets)
    raw_path = Path("/tmp/115-scan-result-raw.json")
    raw_path.write_text(__import__("json").dumps(r, ensure_ascii=False), encoding="utf-8")
    print(f"RAW_RESPONSE={raw_path}")

    data = r.get("data") or {}

    cookies = None
    if isinstance(data, str):
        cookies = data.strip()
    elif isinstance(data, dict):
        v = data.get("cookie") or data.get("cookies") or data.get("Cookie")
        if isinstance(v, dict):
            parts = []
            for kk in ("UID", "CID", "SEID", "KID"):
                if v.get(kk):
                    parts.append(f"{kk}={v[kk]}")
            if parts:
                cookies = "; ".join(parts)
        elif isinstance(v, str) and v.strip():
            cookies = v.strip()

        if not cookies:
            parts = []
            for kk in ("UID", "CID", "SEID", "KID"):
                vv = data.get(kk) or data.get(kk.lower())
                if vv:
                    parts.append(f"{kk}={vv}")
            if parts:
                cookies = "; ".join(parts)

    if not cookies:
        raise SystemExit("Could not extract cookies string (see RAW_RESPONSE file).")

    out_path = Path(args.out).expanduser()
    out_path.write_text(cookies.strip() + "\n", encoding="utf-8")
    print(f"COOKIES_WRITTEN={out_path}")


if __name__ == "__main__":
    main()
