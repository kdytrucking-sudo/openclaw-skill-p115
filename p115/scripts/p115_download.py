#!/usr/bin/env python3
"""p115_download.py

Download from 115 using p115client.

Modes:
- By keyword match in a folder:
    p115_download.py --cid 0 --match "keyword" [--out DIR] [--dry-run]
- By pick_code:
    p115_download.py --pick-code <PC> [--out FILE|DIR] [--dry-run]

Cookies are read from ~/115-cookies.txt by default.
"""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cookies", default=str(Path("~/115-cookies.txt").expanduser()))
    ap.add_argument("--cid", type=int, default=0)
    ap.add_argument("--match", default="")
    ap.add_argument("--pick-code", default="")
    ap.add_argument("--out", default="", help="output FILE or DIR; empty=./<filename>")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    cookies_path = Path(args.cookies).expanduser()
    if not cookies_path.exists():
        raise SystemExit(f"找不到 cookies 文件：{cookies_path}")

    from p115client import P115Client, check_response

    client = P115Client(cookies_path, check_for_relogin=True)

    filename = "download.bin"
    pickcode = args.pick_code.strip() if args.pick_code else ""

    if not pickcode:
        if not args.match:
            raise SystemExit("需要 --pick-code 或者 --match")
        data = check_response(client.fs_files({"cid": args.cid, "show_dir": 1}))
        items = data.get("data") or []
        match = args.match.lower()
        picked = None
        for it in items:
            # skip folders
            if it.get("fid") in (None, "") and it.get("cid") not in (None, ""):
                continue
            name = (it.get("n") or it.get("name") or "").strip()
            if match in name.lower():
                picked = it
                break
        if not picked:
            raise SystemExit(f"在 cid={args.cid} 下没找到包含 '{args.match}' 的文件")
        filename = (picked.get("n") or picked.get("name") or filename).strip()
        pickcode = str(picked.get("pc") or picked.get("pick_code") or "").strip()
        if not pickcode:
            raise SystemExit("找到了文件但拿不到 pick_code（pc）")

    url_obj = client.download_url(str(pickcode))
    url = str(url_obj)

    out_arg = Path(args.out).expanduser() if args.out else None
    if out_arg and out_arg.exists() and out_arg.is_dir():
        out_path = out_arg / filename
    elif out_arg and args.out.endswith("/"):
        out_path = out_arg / filename
    elif out_arg:
        out_path = out_arg
    else:
        out_path = Path.cwd() / filename

    print("picked:", json.dumps({"name": filename, "pick_code": pickcode}, ensure_ascii=False))
    print("url:", url)
    print("out:", str(out_path))

    if args.dry_run:
        return

    out_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["curl", "-L", "--fail", "--retry", "3", "--retry-delay", "2", "-o", str(out_path), url]
    subprocess.check_call(cmd)
    print("done")


if __name__ == "__main__":
    main()
