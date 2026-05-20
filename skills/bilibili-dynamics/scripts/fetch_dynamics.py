# /// script
# requires-python = ">=3.10"
# dependencies = ["requests"]
# ///
"""
Bilibili Dynamics Fetcher — fetches latest dynamics (videos, posts, forwards)
for a given list of UP 主.

Usage:
    python3 scripts/fetch_dynamics.py <following.json>

Input:  following.json (from bilibili-following skill, filtered to top-10)
Output: JSON array to stdout — latest dynamics per UP 主 within the last 24h.
"""

from __future__ import annotations

import json
import sys
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any

import requests

COOKIE_FILE = Path.home() / ".agentara" / "bilibili_cookie"
UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36"
)
SESSION = requests.Session()
SESSION.headers.update({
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


def load_top_users(json_path: str) -> list[dict]:
    """Load users from following.json. If 'top10' field exists, use those; otherwise use first 10."""
    with open(json_path, "r") as f:
        data = json.load(f)

    if isinstance(data, dict):
        data = data.get("users", data.get("list", []))

    # Filter to top10-marked users, or fallback to first 10
    top = [u for u in data if u.get("top10")]
    if top:
        return top[:10]
    return data[:10]


def fetch_user_dynamics(cookie: str, mid: int) -> list[dict[str, Any]]:
    """
    Fetch latest dynamics for a single UP 主.
    Returns list of dynamic items from the last 24h.
    """
    url = (
        f"https://api.bilibili.com/x/polymer/web-dynamic/v1/feed/space"
        f"?host_mid={mid}&offset=0"
    )
    resp = SESSION.get(url, headers={"Cookie": cookie}, timeout=15)
    data = resp.json()

    if data.get("code") != 0:
        return []

    items = data.get("data", {}).get("items") or []
    cutoff = datetime.now(timezone.utc) - timedelta(hours=24)
    recent = []

    for item in items:
        # Parse timestamp — Bilibili uses second-level unix timestamps
        pub_ts = item.get("modules", {}).get("module_author", {}).get("pub_ts", 0)
        if not pub_ts:
            pub_ts_str = item.get("modules", {}).get("module_author", {}).get("pub_time", "")
            if pub_ts_str:
                try:
                    pub_ts = int(datetime.fromisoformat(pub_ts_str).timestamp())
                except (ValueError, TypeError):
                    continue

        pub_time = datetime.fromtimestamp(pub_ts, tz=timezone.utc)
        if pub_time < cutoff:
            break  # items are sorted by time desc

        mod_dynamic = item.get("modules", {}).get("module_dynamic", {})
        major = mod_dynamic.get("major", {})
        desc = mod_dynamic.get("desc", {})
        stat = mod_dynamic.get("stat", {})

        # Determine dynamic type
        dyn_type = "text"
        if major and major.get("type") == "MAJOR_TYPE_ARCHIVE":
            dyn_type = "video"
        elif major and major.get("type") == "MAJOR_TYPE_OPUS":
            dyn_type = "image_post"
        elif major and major.get("type") == "MAJOR_TYPE_ARTICLE":
            dyn_type = "article"
        elif "forward" in str(item.get("type", "")):
            dyn_type = "forward"

        dynamic_id = item.get("id_str") or str(item.get("id", ""))
        recent.append({
            "dynamic_id": dynamic_id,
            "type": dyn_type,
            "text": desc.get("text", ""),
            "timestamp": pub_time.isoformat(),
            "ts_unix": pub_ts,
            "url": f"https://t.bilibili.com/{dynamic_id}",
            "view_count": stat.get("view", {}).get("count", 0),
            "like_count": stat.get("like", {}).get("count", 0),
            "comment_count": stat.get("comment", {}).get("count", 0),
            "forward_count": stat.get("forward", {}).get("count", 0),
        })

    return recent


def main():
    cookie = load_cookie()

    if len(sys.argv) < 2:
        print("Usage: python3 fetch_dynamics.py <following.json>", file=sys.stderr)
        sys.exit(1)

    json_path = sys.argv[1]
    try:
        users = load_top_users(json_path)
    except FileNotFoundError:
        print(json.dumps({"error": f"File not found: {json_path}"}))
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(json.dumps({"error": f"Invalid JSON: {e}"}))
        sys.exit(1)

    if not users:
        print(json.dumps({"error": "No users found in input file"}))
        sys.exit(1)

    print(f"[dynamics] tracking {len(users)} UP 主", file=sys.stderr)

    results = []
    for u in users:
        mid = u["mid"]
        uname = u.get("uname", str(mid))
        print(f"[dynamics] fetching {uname} (mid={mid})...", file=sys.stderr)
        try:
            dynamics = fetch_user_dynamics(cookie, mid)
        except Exception as e:
            print(f"[dynamics] error for {uname}: {e}", file=sys.stderr)
            dynamics = []

        results.append({
            "mid": mid,
            "uname": uname,
            "category": u.get("category", "其他"),
            "face": u.get("face", ""),
            "url": f"https://space.bilibili.com/{mid}",
            "dynamics": dynamics,
            "new_count": len(dynamics),
        })
        time.sleep(0.4)  # rate limit

    total_new = sum(r["new_count"] for r in results)
    print(f"[dynamics] done: {total_new} new dynamics across {len(results)} UP 主", file=sys.stderr)

    json.dump(results, sys.stdout, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
