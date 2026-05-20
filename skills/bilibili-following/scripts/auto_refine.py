#!/usr/bin/env python3
"""Auto-refine: loop classify+merge until 其他==0, then sync."""
import json, os, subprocess, sys
from collections import Counter
from pathlib import Path

FOLLOWING = Path("/Users/prince/.agentara/workspace/outputs/bilibili/following.json")
RAW = Path("/tmp/bilibili_auto_raw.json")
CLS = Path("/tmp/bilibili_auto_classified.json")
CLASSIFY = Path("/Users/prince/.agentara/.agents/skills/bilibili-following/scripts/classify.py")
SYNC = Path("/Users/prince/.agentara/.agents/skills/bilibili-following/scripts/sync_groups.py")
PYTHON = "/Users/prince/miniconda3/envs/DownFromHF/bin/python"
VALID = {"科技数码","知识教育","游戏","生活日常","动画番剧","音乐","美食","影视娱乐","时尚美妆","运动健身","汽车","舞蹈","鬼畜"}

ENV = {**os.environ,
       "BILIBILI_CLASSIFY_BATCH_SIZE":"1",
       "DEEPSEEK_RETRY_COUNT":"2",
       "DEEPSEEK_TIMEOUT_SECONDS":"60",
       "BILIBILI_CLASSIFY_PAUSE_SECONDS":"0"}

iteration = 0
while True:
    following = json.loads(FOLLOWING.read_text())
    others = [u for u in following if u["category"] == "其他"]
    if not others:
        print("[auto] DONE: 其他 is empty", file=sys.stderr)
        break

    iteration += 1
    print(f"\n[auto] === Iteration {iteration}: {len(others)} in 其他 ===", file=sys.stderr)

    raw = [{k: u[k] for k in ["mid","uname","sign","official_verify_type","official_verify_desc","face"] if k in u} for u in others]
    RAW.write_text(json.dumps(raw, ensure_ascii=False, indent=2))

    r = subprocess.run([PYTHON, str(CLASSIFY), str(RAW), str(CLS)], env=ENV, capture_output=True, text=True, timeout=900)
    if r.returncode != 0:
        print(f"[auto] classify failed rc={r.returncode}", file=sys.stderr)
        print(r.stderr.strip(), file=sys.stderr)
        break

    for line in r.stderr.strip().splitlines():
        if line.startswith("  ") or line.startswith("TOTAL"):
            print(f"[auto] {line}", file=sys.stderr)

    classified = json.loads(CLS.read_text())
    by_mid = {int(i["mid"]): i for i in classified}

    moved = 0
    for u in following:
        if u["category"] != "其他":
            continue
        new = by_mid.get(int(u["mid"]))
        if not new:
            continue
        nc = (new.get("category") or "").strip()
        if nc not in VALID:
            continue
        u["category"] = nc
        u["confidence"] = new.get("confidence","low")
        u["reason"] = new.get("reason","")
        moved += 1

    after = sum(1 for u in following if u["category"] == "其他")
    print(f"[auto] merged: 其他 {len(others)}→{after}, moved={moved}", file=sys.stderr)

    if after == len(others):
        print("[auto] WARNING: no progress, stopping loop", file=sys.stderr)
        break

    FOLLOWING.write_text(json.dumps(following, ensure_ascii=False, indent=2))

# Final stats & sync
following = json.loads(FOLLOWING.read_text())
counts = Counter(u["category"] for u in following)
print("\n[auto] Final:", file=sys.stderr)
for cat, n in counts.most_common():
    print(f"  {cat}: {n}", file=sys.stderr)
print(f"  TOTAL: {len(following)}", file=sys.stderr)

print("\n[auto] Syncing to Bilibili...", file=sys.stderr)
r = subprocess.run([PYTHON, str(SYNC), str(FOLLOWING)], capture_output=True, text=True, timeout=600)
print(r.stdout.strip(), file=sys.stderr)
if r.returncode != 0:
    print(r.stderr.strip(), file=sys.stderr)
    sys.exit(1)
print("[auto] Sync complete.", file=sys.stderr)
