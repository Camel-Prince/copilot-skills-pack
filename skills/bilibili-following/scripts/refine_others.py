#!/usr/bin/env python3
"""
Iteratively reclassify users in the 其他 category until none remain.
Each iteration runs classify.py on only the "其他" users with BATCH_SIZE=1
for maximum accuracy, then merges results back into following.json.

Usage:
    python3 refine_others.py [following.json] [--sync]

Set env vars to control classify.py behaviour:
    BILIBILI_CLASSIFY_BATCH_SIZE (default 1)
    DEEPSEEK_RETRY_COUNT (default 2)
    DEEPSEEK_TIMEOUT_SECONDS (default 60)
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path

FOLLOWING_PATH = Path(
    sys.argv[1]
    if len(sys.argv) > 1 and sys.argv[1] != "--sync"
    else "/Users/prince/.agentara/workspace/outputs/bilibili/following.json"
)
SYNC_SCRIPT = Path(
    "/Users/prince/.agentara/.agents/skills/bilibili-following/scripts/sync_groups.py"
)
CLASSIFY_SCRIPT = Path(
    "/Users/prince/.agentara/.agents/skills/bilibili-following/scripts/classify.py"
)
PYTHON = "/Users/prince/miniconda3/envs/DownFromHF/bin/python"
TMP_RAW = Path("/tmp/bilibili_refine_raw.json")
TMP_CLASSIFIED = Path("/tmp/bilibili_refine_classified.json")
DO_SYNC = "--sync" in sys.argv

ENV = {
    **os.environ,
    "BILIBILI_CLASSIFY_BATCH_SIZE": os.environ.get("BILIBILI_CLASSIFY_BATCH_SIZE", "1"),
    "DEEPSEEK_RETRY_COUNT": os.environ.get("DEEPSEEK_RETRY_COUNT", "2"),
    "DEEPSEEK_TIMEOUT_SECONDS": os.environ.get("DEEPSEEK_TIMEOUT_SECONDS", "60"),
    "BILIBILI_CLASSIFY_PAUSE_SECONDS": "0",
}

VALID_CATEGORIES = {
    "科技数码", "知识教育", "游戏", "生活日常", "动画番剧",
    "音乐", "美食", "影视娱乐", "时尚美妆", "运动健身",
    "汽车", "舞蹈", "鬼畜",
}


def load_following() -> list[dict]:
    return json.loads(FOLLOWING_PATH.read_text())


def save_following(data: list[dict]) -> None:
    FOLLOWING_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2))


def extract_others(data: list[dict]) -> list[dict]:
    return [u for u in data if u["category"] == "其他"]


def classify_batch(users: list[dict]) -> dict[int, dict]:
    """Call classify.py on a subset of raw users, return mid→classified map."""
    raw = [
        {
            k: u[k]
            for k in ["mid", "uname", "sign", "official_verify_type",
                       "official_verify_desc", "face"]
            if k in u
        }
        for u in users
    ]
    TMP_RAW.write_text(json.dumps(raw, ensure_ascii=False, indent=2))

    result = subprocess.run(
        [PYTHON, str(CLASSIFY_SCRIPT), str(TMP_RAW), str(TMP_CLASSIFIED)],
        env=ENV,
        capture_output=True,
        text=True,
        timeout=600,
    )
    stderr = result.stderr.strip()
    if result.returncode != 0:
        print(f"[refine] classify.py failed rc={result.returncode}", file=sys.stderr)
        if stderr:
            print(stderr, file=sys.stderr)
        return {}

    if stderr:
        for line in stderr.splitlines():
            # Only print non-batch lines (skip the per-user batch noise)
            if line.startswith("  ") or line.startswith("TOTAL"):
                print(f"[refine] {line}", file=sys.stderr)

    classified = json.loads(TMP_CLASSIFIED.read_text())
    return {int(item["mid"]): item for item in classified}


def merge_results(data: list[dict], classified: dict[int, dict]) -> tuple[int, int, int]:
    """Merge classification results back. Returns (before, after, changed)."""
    before = sum(1 for u in data if u["category"] == "其他")
    moved = 0
    for u in data:
        if u["category"] != "其他":
            continue
        new = classified.get(int(u["mid"]))
        if not new:
            continue
        new_cat = (new.get("category") or "").strip()
        if new_cat not in VALID_CATEGORIES:
            continue
        u["category"] = new_cat
        u["confidence"] = str(new.get("confidence", "low")).strip().lower()
        u["reason"] = str(new.get("reason", "")).strip() or "DeepSeek 再分类"
        moved += 1
    after = sum(1 for u in data if u["category"] == "其他")
    return before, after, moved


def sync_groups():
    """Sync following.json back to Bilibili groups."""
    result = subprocess.run(
        [PYTHON, str(SYNC_SCRIPT), str(FOLLOWING_PATH)],
        capture_output=True,
        text=True,
        timeout=600,
    )
    print(result.stdout.strip(), file=sys.stderr)
    if result.returncode != 0:
        print(f"[refine] sync failed: {result.stderr}", file=sys.stderr)


def main():
    data = load_following()
    iteration = 0
    total_moved = 0

    while True:
        others = extract_others(data)
        if not others:
            print("[refine] ✅ 其他 is empty — DONE")
            break

        iteration += 1
        print(
            f"\n[refine] === Iteration {iteration}: {len(others)} in 其他 "
            f"(total {len(data)}) ===",
            file=sys.stderr,
        )

        classified = classify_batch(others)
        if not classified:
            print("[refine] ⚠️ classify returned empty, stopping loop", file=sys.stderr)
            break

        before, after, moved = merge_results(data, classified)
        total_moved += moved
        print(
            f"[refine] merged: 其他 {before}→{after}, moved={moved}, "
            f"total_moved={total_moved}",
            file=sys.stderr,
        )

        save_following(data)

        if after == before:
            print("[refine] ⚠️ no progress this iteration, stopping loop", file=sys.stderr)
            break

    # Final stats
    final = load_following()
    counts = Counter(u["category"] for u in final)
    print("\n[refine] Final distribution:", file=sys.stderr)
    for cat, n in counts.most_common():
        print(f"  {cat}: {n}", file=sys.stderr)
    print(f"  TOTAL: {len(final)}", file=sys.stderr)
    print(f"  Iterations: {iteration}, Total moved: {total_moved}", file=sys.stderr)

    if DO_SYNC and total_moved > 0:
        print("\n[refine] Syncing to Bilibili groups...", file=sys.stderr)
        sync_groups()
        print("[refine] Sync complete.", file=sys.stderr)


if __name__ == "__main__":
    main()
