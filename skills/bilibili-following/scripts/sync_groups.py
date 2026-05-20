# /// script
# requires-python = ">=3.10"
# dependencies = ["requests"]
# ///
"""
Bilibili group sync — rebuilds Bilibili following groups from following.json.

Workflow:
1. Backup current Bilibili group structure and memberships.
2. Delete all custom groups (tagid > 0). Members return to default group.
3. Create target groups from category names in following.json.
4. Move every followed user into the matching Bilibili group.
5. Verify final group counts and save a sync report.

Usage:
    python3 scripts/sync_groups.py /Users/prince/.agentara/workspace/outputs/bilibili/following.json
"""

from __future__ import annotations

import json
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

import requests

COOKIE_FILE = Path.home() / ".agentara" / "bilibili_cookie"
OUTPUT_DIR = Path("/Users/prince/.agentara/workspace/outputs/bilibili")
UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36"
)
TARGET_CATEGORY_ORDER = [
    "知识教育",
    "科技数码",
    "音乐",
    "游戏",
    "影视娱乐",
    "生活日常",
    "运动健身",
    "美食",
    "动画番剧",
    "汽车",
    "舞蹈",
    "时尚美妆",
    "其他",
]

SESSION = requests.Session()
SESSION.headers.update(
    {
        "User-Agent": UA,
        "Referer": "https://space.bilibili.com/",
    }
)


def load_cookie_parts() -> dict[str, str]:
    if not COOKIE_FILE.exists():
        raise FileNotFoundError(f"Cookie file not found: {COOKIE_FILE}")
    text = COOKIE_FILE.read_text().strip()
    parts: dict[str, str] = {}
    for item in text.split("; "):
        if "=" not in item:
            continue
        key, value = item.split("=", 1)
        parts[key] = value
    return parts


COOKIE_PARTS = load_cookie_parts()
COOKIE = "; ".join(f"{key}={value}" for key, value in COOKIE_PARTS.items())
CSRF = COOKIE_PARTS.get("bili_jct", "")


def get_json(url: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    response = SESSION.get(url, params=params, headers={"Cookie": COOKIE}, timeout=20)
    data = response.json()
    if data.get("code") != 0:
        raise RuntimeError(
            f"GET {url} failed: code={data.get('code')} message={data.get('message')}"
        )
    return data


def post_json(url: str, payload: dict[str, Any]) -> dict[str, Any]:
    response = SESSION.post(
        url,
        data=payload,
        headers={
            "Cookie": COOKIE,
            "Content-Type": "application/x-www-form-urlencoded",
        },
        timeout=20,
    )
    data = response.json()
    if data.get("code") != 0:
        raise RuntimeError(
            f"POST {url} failed: code={data.get('code')} message={data.get('message')} payload={payload}"
        )
    return data


def list_tags() -> list[dict[str, Any]]:
    data = get_json("https://api.bilibili.com/x/relation/tags")
    return data.get("data") or []


def list_group_members(tagid: int) -> list[dict[str, Any]]:
    members: list[dict[str, Any]] = []
    page = 1
    page_size = 50

    while True:
        data = get_json(
            "https://api.bilibili.com/x/relation/tag",
            params={"tagid": tagid, "pn": page, "ps": page_size},
        )
        page_members = data.get("data") or []
        if not page_members:
            break
        for member in page_members:
            members.append(
                {
                    "mid": member.get("mid"),
                    "uname": member.get("uname"),
                    "tagid": tagid,
                }
            )
        if len(page_members) < page_size:
            break
        page += 1
        time.sleep(0.15)
    return members


def load_following_json(path: Path) -> list[dict[str, Any]]:
    with path.open() as handle:
        data = json.load(handle)
    if not isinstance(data, list):
        raise RuntimeError(f"Expected list in {path}, got {type(data).__name__}")
    return data


def backup_current_groups() -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    tags = list_tags()
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_path = OUTPUT_DIR / f"group-backup-{timestamp}.json"

    backup = {
        "created_at": datetime.now().isoformat(),
        "tags": tags,
        "memberships": {},
    }

    for tag in tags:
        members = list_group_members(int(tag["tagid"]))
        backup["memberships"][str(tag["tagid"])] = members
        print(
            f"[backup] {tag['name']} ({tag['tagid']}): {len(members)} members",
            file=sys.stderr,
        )

    with backup_path.open("w") as handle:
        json.dump(backup, handle, ensure_ascii=False, indent=2)
    print(f"[backup] saved to {backup_path}", file=sys.stderr)
    return backup_path


def delete_custom_groups(tags: list[dict[str, Any]]) -> None:
    custom_tags = [tag for tag in tags if int(tag["tagid"]) > 0]
    for tag in custom_tags:
        post_json(
            "https://api.bilibili.com/x/relation/tag/del",
            {"tagid": str(tag["tagid"]), "csrf": CSRF},
        )
        print(
            f"[delete] removed group {tag['name']} ({tag['tagid']})",
            file=sys.stderr,
        )
        time.sleep(0.2)


def create_target_groups(categories: list[str]) -> dict[str, int]:
    name_to_tagid: dict[str, int] = {}
    for category in categories:
        data = post_json(
            "https://api.bilibili.com/x/relation/tag/create",
            {"tag": category, "csrf": CSRF},
        )
        tagid = int(data["data"]["tagid"])
        name_to_tagid[category] = tagid
        print(f"[create] {category} -> {tagid}", file=sys.stderr)
        time.sleep(0.2)
    return name_to_tagid


def unfollow_mid(mid: int) -> None:
    post_json(
        "https://api.bilibili.com/x/relation/modify",
        {
            "fid": str(mid),
            "act": "2",
            "re_src": "11",
            "csrf": CSRF,
        },
    )


def move_users_to_group(tagid: int, mids: list[int]) -> tuple[list[int], list[int]]:
    chunk_size = 50
    skipped: list[int] = []
    unfollowed: list[int] = []
    for start in range(0, len(mids), chunk_size):
        chunk = mids[start : start + chunk_size]
        try:
            post_json(
                "https://api.bilibili.com/x/relation/tags/addUsers",
                {
                    "fids": ",".join(str(mid) for mid in chunk),
                    "tagids": str(tagid),
                    "csrf": CSRF,
                },
            )
            print(
                f"[move] tagid={tagid} moved {len(chunk)} users ({start + len(chunk)}/{len(mids)})",
                file=sys.stderr,
            )
        except RuntimeError as error:
            print(
                f"[move] batch failed for tagid={tagid}, falling back to per-user moves: {error}",
                file=sys.stderr,
            )
            for mid in chunk:
                try:
                    post_json(
                        "https://api.bilibili.com/x/relation/tags/addUsers",
                        {
                            "fids": str(mid),
                            "tagids": str(tagid),
                            "csrf": CSRF,
                        },
                    )
                except RuntimeError as single_error:
                    error_text = str(single_error)
                    if "code=22013" in error_text or "账号已注销" in error_text:
                        try:
                            unfollow_mid(mid)
                            unfollowed.append(mid)
                            print(
                                f"[move] unfollowed deactivated mid={mid}",
                                file=sys.stderr,
                            )
                        except RuntimeError as unfollow_error:
                            skipped.append(mid)
                            print(
                                f"[move] failed to unfollow deactivated mid={mid}: {unfollow_error}",
                                file=sys.stderr,
                            )
                    else:
                        skipped.append(mid)
                        print(
                            f"[move] skipped mid={mid} tagid={tagid}: {single_error}",
                            file=sys.stderr,
                        )
                time.sleep(0.08)
        time.sleep(0.25)
    return skipped, unfollowed


def verify_counts(expected_counts: dict[str, int]) -> dict[str, dict[str, int]]:
    actual = {tag["name"]: int(tag["count"]) for tag in list_tags()}
    report: dict[str, dict[str, int]] = {}
    for name, expected in expected_counts.items():
        report[name] = {
            "expected": expected,
            "actual": actual.get(name, -1),
        }
    return report


def main() -> None:
    if not CSRF:
        raise RuntimeError("Missing bili_jct in ~/.agentara/bilibili_cookie")

    following_path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else OUTPUT_DIR / "following.json"
    )
    following = load_following_json(following_path)

    expected_counts = Counter(user["category"] for user in following)
    unknown_categories = [
        name for name in expected_counts.keys() if name not in TARGET_CATEGORY_ORDER
    ]
    ordered_categories = [
        name for name in TARGET_CATEGORY_ORDER if expected_counts.get(name, 0) > 0
    ] + sorted(unknown_categories)

    grouped_mids: dict[str, list[int]] = defaultdict(list)
    for user in following:
        grouped_mids[user["category"]].append(int(user["mid"]))

    backup_path = backup_current_groups()
    current_tags = list_tags()
    delete_custom_groups(current_tags)
    created_groups = create_target_groups(ordered_categories)

    skipped_by_category: dict[str, list[int]] = {}
    unfollowed_by_category: dict[str, list[int]] = {}
    for category in ordered_categories:
        skipped, unfollowed = move_users_to_group(
            created_groups[category], grouped_mids[category]
        )
        if skipped:
            skipped_by_category[category] = skipped
        if unfollowed:
            unfollowed_by_category[category] = unfollowed

    expected_after_skip = {
        name: expected_counts[name]
        - len(skipped_by_category.get(name, []))
        - len(unfollowed_by_category.get(name, []))
        for name in ordered_categories
    }
    verification = verify_counts(expected_after_skip)
    report_path = OUTPUT_DIR / "group-sync-report.json"
    report = {
        "synced_at": datetime.now().isoformat(),
        "backup_path": str(backup_path),
        "created_groups": created_groups,
        "skipped_by_category": skipped_by_category,
        "unfollowed_by_category": unfollowed_by_category,
        "verification": verification,
    }
    with report_path.open("w") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)

    mismatches = {
        name: detail
        for name, detail in verification.items()
        if detail["expected"] != detail["actual"]
    }
    if mismatches:
        print(json.dumps({"status": "mismatch", "mismatches": mismatches}, ensure_ascii=False))
        sys.exit(2)

    print(
        json.dumps(
            {
                "status": "ok",
                "backup_path": str(backup_path),
                "report_path": str(report_path),
                "skipped_by_category": skipped_by_category,
                "unfollowed_by_category": unfollowed_by_category,
                "groups": verification,
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()