# /// script
# requires-python = ">=3.10"
# dependencies = ["requests"]
# ///
"""
Bilibili Following Fetcher — fetches ALL followed UP 主 for a given user.

Usage:
    python3 scripts/fetch_following.py
    python3 scripts/fetch_following.py --max 50   # limit for testing

Output: JSON array to stdout, one object per UP 主:
    {mid, uname, sign, official_verify_type, official_verify_desc, face}
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any

import requests

COOKIE_FILE = Path.home() / ".agentara" / "bilibili_cookie"
UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36"
)
BASE_SESSION = requests.Session()
BASE_SESSION.headers.update({
    "User-Agent": UA,
    "Referer": "https://www.bilibili.com",
})


def load_cookie() -> str:
    if not COOKIE_FILE.exists():
        print(
            json.dumps({"error": f"Cookie file not found: {COOKIE_FILE}"}),
            file=sys.stderr,
        )
        sys.exit(1)
    return COOKIE_FILE.read_text().strip()


def get_my_mid(cookie: str) -> int:
    """Get the authenticated user's mid from /x/space/myinfo."""
    resp = BASE_SESSION.get(
        "https://api.bilibili.com/x/space/myinfo",
        headers={"Cookie": cookie},
        timeout=15,
    )
    data = resp.json()
    if data.get("code") != 0:
        raise RuntimeError(f"myinfo failed: code={data.get('code')} msg={data.get('message')}")
    return int(data["data"]["mid"])


def fetch_followings(cookie: str, vmid: int, max_items: int | None = None) -> list[dict[str, Any]]:
    """
    Paginate through /x/relation/followings to get all followed UP 主.
    Returns list of {mid, uname, sign, official_verify_type, official_verify_desc, face}.
    """
    all_users: list[dict[str, Any]] = []
    page = 1
    ps = 50  # max page size
    total = None

    while True:
        url = f"https://api.bilibili.com/x/relation/followings?vmid={vmid}&pn={page}&ps={ps}&order=desc"
        resp = BASE_SESSION.get(url, headers={"Cookie": cookie}, timeout=15)
        data = resp.json()

        if data.get("code") != 0:
            # Sometimes the last page returns -401 or empty
            if page > 1:
                break
            raise RuntimeError(f"followings page {page} failed: code={data.get('code')} msg={data.get('message')}")

        page_data = data.get("data", {})
        if total is None:
            total = page_data.get("total", 0)
            print(f"[fetch] total followings: {total}", file=sys.stderr)

        users = page_data.get("list") or []
        if not users:
            break

        for u in users:
            all_users.append({
                "mid": u["mid"],
                "uname": u["uname"],
                "sign": u.get("sign", ""),
                "official_verify_type": u.get("official_verify", {}).get("type", -1),
                "official_verify_desc": u.get("official_verify", {}).get("desc", ""),
                "face": u.get("face", ""),
            })

        fetched = len(all_users)
        progress = f"{fetched}/{total}" if total else str(fetched)
        print(f"[fetch] page {page}: {progress} fetched", file=sys.stderr)

        if max_items and fetched >= max_items:
            print(f"[fetch] hit max_items={max_items}, stopping", file=sys.stderr)
            break

        page += 1
        time.sleep(0.3)  # polite rate limiting

    return all_users


def main():
    cookie = load_cookie()
    max_items = None

    if len(sys.argv) > 2 and sys.argv[1] == "--max":
        max_items = int(sys.argv[2])

    try:
        mid = get_my_mid(cookie)
        print(f"[fetch] my mid: {mid}", file=sys.stderr)
    except Exception as e:
        print(json.dumps({"error": f"Auth check failed: {e}"}), file=sys.stderr)
        sys.exit(1)

    try:
        users = fetch_followings(cookie, mid, max_items=max_items)
    except Exception as e:
        print(json.dumps({"error": f"Fetch failed: {e}"}), file=sys.stderr)
        sys.exit(1)

    if not users:
        print(json.dumps({"error": "No followings found"}, ensure_ascii=False))
        sys.exit(1)

    print(f"[fetch] done: {len(users)} UP 主 fetched", file=sys.stderr)
    json.dump(users, sys.stdout, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
