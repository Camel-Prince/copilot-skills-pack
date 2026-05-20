#!/usr/bin/env python3
"""
Enrich "其他" users with recent video tags/partitions, then DeepSeek classify.
New categories allowed if an UP has distinct style not fitting existing ones.

Usage:
    python3 enrich_others.py [following.json] [--sync]
"""
from __future__ import annotations

import json, os, sys, time, subprocess
from collections import Counter
from pathlib import Path
from typing import Any

import requests

FOLLOWING = Path(sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] != "--sync"
                 else "/Users/prince/.agentara/workspace/outputs/bilibili/following.json")
DO_SYNC = "--sync" in sys.argv
COOKIE_FILE = Path.home() / ".agentara" / "bilibili_cookie"
RAW_OUT = Path("/tmp/bilibili_enriched_raw.json")
CLS_OUT = Path("/tmp/bilibili_enriched_classified.json")
CLASSIFY = Path("/Users/prince/.agentara/.agents/skills/bilibili-following/scripts/classify.py")
SYNC = Path("/Users/prince/.agentara/.agents/skills/bilibili-following/scripts/sync_groups.py")
PYTHON = "/Users/prince/miniconda3/envs/DownFromHF/bin/python"

EXISTING_CATEGORIES = [
    "知识教育","科技数码","音乐","游戏","影视娱乐","生活日常",
    "运动健身","美食","动画番剧","汽车","舞蹈","时尚美妆","鬼畜","其他",
]

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
SESSION = requests.Session()
SESSION.headers.update({"User-Agent": UA, "Referer": "https://space.bilibili.com/"})
COOKIE = COOKIE_FILE.read_text().strip()


def fetch_user_videos(mid: int) -> list[dict[str, Any]]:
    """Get recent 5 videos with titles & descriptions (no auth needed for basic info)."""
    try:
        resp = SESSION.get(
            "https://api.bilibili.com/x/space/arc/search",
            params={"mid": mid, "ps": 5, "pn": 1, "order": "pubdate"},
            headers={"Cookie": COOKIE},
            timeout=15,
        )
        data = resp.json()
        if data.get("code") != 0:
            return []
        vlist = data.get("data", {}).get("list", {}).get("vlist") or []
        return [
            {
                "title": v.get("title", ""),
                "description": (v.get("description", "") or "")[:200],
                "partition": "",
                "tags": "",
            }
            for v in vlist
        ]
    except Exception:
        return []


def build_enriched_raw(others: list[dict]) -> list[dict]:
    """Enrich each other user with recent video titles & descriptions."""
    enriched = []
    for i, u in enumerate(others):
        mid = int(u["mid"])
        videos = fetch_user_videos(mid)
        titles = [v["title"] for v in videos if v["title"]]
        descs = [v["description"] for v in videos if v["description"] and v["description"] != "-"]

        item = {
            "mid": u["mid"],
            "uname": u.get("uname", ""),
            "sign": u.get("sign", ""),
            "official_verify_type": u.get("official_verify_type", -1),
            "official_verify_desc": u.get("official_verify_desc", ""),
            "face": u.get("face", ""),
            "video_titles": titles[:5],
            "video_descriptions": descs[:3],
        }
        enriched.append(item)
        if (i + 1) % 20 == 0:
            print(f"[enrich] {i+1}/{len(others)} done", file=sys.stderr)
        time.sleep(0.15)
    return enriched


def _deepseek_chat(messages: list[dict]) -> str | None:
    """Call DeepSeek proxy directly for classification (fast, thinking=disabled)."""
    try:
        resp = requests.post(
            "http://localhost:8765/api/chat",
            json={
                "model": "deepseek-v4-pro",
                "messages": messages,
                "stream": False,
                "options": {"temperature": 0.3},
            },
            timeout=120,
        )
        data = resp.json()
        return (data.get("message") or {}).get("content", "")
    except Exception as e:
        print(f"[deepseek] request failed: {e}", file=sys.stderr)
        return None


def classify_batch_direct(batch: list[dict]) -> list[dict]:
    """Classify a batch of enriched users directly via DeepSeek."""
    cats = "\n".join(f"- {c}" for c in EXISTING_CATEGORIES)
    user_lines = []
    for u in batch:
        lines = [f"mid={u['mid']} uname={u['uname']}"]
        if u.get("official_verify_desc"):
            lines.append(f"  认证: {u['official_verify_desc']}")
        if u.get("sign"):
            lines.append(f"  签名: {u['sign']}")
        if u.get("video_titles"):
            lines.append(f"  最近视频: {' | '.join(u['video_titles'])}")
        user_lines.append("\n".join(lines))

    prompt = f"""你是一个 Bilibili UP 主分类专家。根据UP主昵称、签名、认证信息和最近视频标题判断内容方向。

已有分类:
{cats}

规则:
1. 优先归入已有分类。UP主内容明显属于新领域可创新分类(2-4字，如"历史人文""宠物""手工")。
2. 只有完全无法判断时才归入"其他"。
3. 重点关注视频标题反映的内容。

UP主:
{chr(10).join(user_lines)}

只输出JSON数组，每项含mid、category、confidence、reason。confidence:high/medium/low。"""

    content = _deepseek_chat([{"role": "user", "content": prompt}])
    if not content:
        return []
    try:
        # Extract JSON from response
        content = content.strip()
        if "```" in content:
            content = content.split("```")[1]
            if content.startswith("json"):
                content = content[4:]
        return json.loads(content)
    except json.JSONDecodeError:
        return []


def classify_enriched(users: list[dict]) -> dict[int, dict]:
    """Classify enriched users via direct DeepSeek API calls."""
    BATCH = int(os.environ.get("ENRICH_BATCH_SIZE", "5"))
    all_results: dict[int, dict] = {}
    total = (len(users) + BATCH - 1) // BATCH

    for start in range(0, len(users), BATCH):
        batch = users[start:start + BATCH]
        batch_no = start // BATCH + 1
        print(f"[classify] batch {batch_no}/{total} ({len(batch)} users)", file=sys.stderr)

        items = classify_batch_direct(batch)
        if not items:
            # Fallback: single user
            for u in batch:
                items = classify_batch_direct([u])
                for item in items:
                    all_results[int(item["mid"])] = item
        else:
            for item in items:
                all_results[int(item["mid"])] = item

    return all_results


def main():
    following = json.loads(FOLLOWING.read_text())
    others = [u for u in following if u["category"] == "其他"]
    if not others:
        print("[enrich] No 其他 users, done.", file=sys.stderr)
        return

    print(f"[enrich] {len(others)} users to enrich & classify", file=sys.stderr)

    # Step 1: fetch video metadata
    print("[enrich] Fetching recent videos...", file=sys.stderr)
    enriched = build_enriched_raw(others)
    with_videos = sum(1 for e in enriched if e.get("video_titles"))
    print(f"[enrich] {with_videos}/{len(enriched)} have video data", file=sys.stderr)

    # Step 2: classify with DeepSeek
    print("[enrich] Classifying with DeepSeek...", file=sys.stderr)
    results = classify_enriched(enriched)

    # Step 3: merge
    print("[enrich] Merging results...", file=sys.stderr)
    new_cats: set[str] = set()
    moved = 0
    for u in following:
        if u["category"] != "其他":
            continue
        item = results.get(int(u["mid"]))
        if not item:
            continue
        cat = (item.get("category") or "").strip()
        if not cat or cat == "其他":
            continue
        if cat not in set(EXISTING_CATEGORIES):
            new_cats.add(cat)
        u["category"] = cat
        u["confidence"] = item.get("confidence", "medium")
        u["reason"] = item.get("reason", "")
        moved += 1

    remaining = sum(1 for u in following if u["category"] == "其他")
    print(f"[enrich] moved={moved}, remaining={remaining}", file=sys.stderr)
    if new_cats:
        print(f"[enrich] 🆕 new categories: {', '.join(sorted(new_cats))}", file=sys.stderr)

    FOLLOWING.write_text(json.dumps(following, ensure_ascii=False, indent=2))

    # Final stats
    counts = Counter(u["category"] for u in following)
    print("\n[enrich] Final distribution:", file=sys.stderr)
    for cat, n in counts.most_common():
        print(f"  {cat}: {n}", file=sys.stderr)

    if DO_SYNC:
        print("\n[enrich] Syncing to Bilibili...", file=sys.stderr)
        r = subprocess.run([PYTHON, str(SYNC), str(FOLLOWING)],
                          capture_output=True, text=True, timeout=600)
        print(r.stdout.strip(), file=sys.stderr)


if __name__ == "__main__":
    main()
