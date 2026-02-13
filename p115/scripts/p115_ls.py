#!/usr/bin/env python3
"""p115_ls.py
List items in a 115 folder (default root cid=0).
"""

from __future__ import annotations

import argparse
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cookies", default=str(Path("~/115-cookies.txt").expanduser()))
    ap.add_argument("--cid", type=int, default=0)
    ap.add_argument("--limit", type=int, default=50)
    args = ap.parse_args()

    from p115client import P115Client, check_response

    client = P115Client(Path(args.cookies).expanduser(), check_for_relogin=True)
    data = check_response(client.fs_files({"cid": args.cid, "show_dir": 1}))
    items = data.get("data") or []

    rows = []
    for it in items:
        name = (it.get("n") or it.get("name") or "").strip()
        # heuristic: folders typically have cid but no fid
        is_dir = bool(it.get("fid") in (None, "") and it.get("cid") not in (None, ""))
        cid = it.get("cid")
        pc = it.get("pc")
        size = it.get("s") or it.get("size")
        rows.append((is_dir, name, cid, pc, size))

    dirs = [r for r in rows if r[0]]
    files = [r for r in rows if not r[0]]
    merged = dirs + files

    print(f"cid={args.cid} 列表（前{args.limit}项；文件夹在前）")
    for i, (is_dir, name, cid, pc, size) in enumerate(merged[: args.limit], start=1):
        if is_dir:
            print(f"{i}) [DIR] {name} (cid={cid})")
        else:
            sz = f"{size}" if size is not None else ""
            print(f"{i}) [FILE] {name} (size={sz}, pick_code={pc})")


if __name__ == "__main__":
    main()
