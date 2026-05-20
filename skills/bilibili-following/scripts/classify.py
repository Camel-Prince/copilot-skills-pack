# /// script
# requires-python = ">=3.10"
# dependencies = ["requests"]
# ///
"""
Classify Bilibili followings with DeepSeek V4 Pro.

Primary path: batch classification through the local DeepSeek proxy.
Fallback path: local heuristics only when the model response cannot be parsed
or the proxy is unavailable.
"""
from __future__ import annotations

from collections import Counter
import json
import os
import sys
import time
from typing import Any

import requests

DEEPSEEK_ENDPOINT = os.environ.get(
    "DEEPSEEK_PROXY_URL", "http://localhost:8765/api/chat"
)
DEEPSEEK_MODEL = os.environ.get("DEEPSEEK_MODEL", "deepseek-v4-pro")
BATCH_SIZE = int(os.environ.get("BILIBILI_CLASSIFY_BATCH_SIZE", "20"))
REQUEST_TIMEOUT_SECONDS = float(os.environ.get("DEEPSEEK_TIMEOUT_SECONDS", "120"))
RETRY_COUNT = int(os.environ.get("DEEPSEEK_RETRY_COUNT", "2"))
RETRY_BACKOFF_SECONDS = float(
    os.environ.get("DEEPSEEK_RETRY_BACKOFF_SECONDS", "2")
)
REQUEST_PAUSE_SECONDS = float(
    os.environ.get("BILIBILI_CLASSIFY_PAUSE_SECONDS", "0.1")
)
CATEGORIES = [
    "科技数码",
    "知识教育",
    "游戏",
    "生活日常",
    "动画番剧",
    "音乐",
    "美食",
    "影视娱乐",
    "时尚美妆",
    "运动健身",
    "汽车",
    "舞蹈",
    "鬼畜",
    "其他",
]
CONFIDENCE_LEVELS = {"high", "medium", "low"}

SYSTEM_PROMPT = """
你是 Bilibili 关注分组助手。请根据 uname、sign、official_verify_desc 判断 UP 主长期内容方向。
可选 category 只能是：科技数码、知识教育、游戏、生活日常、动画番剧、音乐、美食、影视娱乐、时尚美妆、运动健身、汽车、舞蹈、鬼畜、其他。
规则：看长期内容方向，不要被单个词误导；影视娱乐含影评侃剧综艺电影；运动健身含体育赛事球员训练健身球鞋；知识教育含科普学术历史法律时政新闻；生活日常含 vlog 旅行宠物家庭；只有信息明显不足时才用其他。
只输出 JSON 数组，不要 Markdown，不要解释。每项必须包含 mid、category、confidence、reason；confidence 只能是 high、medium、low。
""".strip()

# Local fallback rules: only used when DeepSeek is unavailable or its batch
# response cannot be parsed.
CATEGORY_RULES: list[tuple[str, list[str]]] = [
    ("汽车", ["机车", "摩托车", "汽车", "赛车", "骑行", "改车", "车评", "摩托", "车圈"]),
    ("运动健身", ["健身", "跑步", "篮球", "足球", "运动", "马拉松", "瑜伽", "户外", "登山", "骑行", "滑雪", "游泳", "格斗", "拳击", "nba", "NBA", "东契奇", "doncic", "詹姆斯", "库里", "哈登", "梅西", "c罗", "ronaldo", "messi", "赛车", "f1", "F1", "球员", "球员发展", "教练", "技术教练", "特训", "训练营", "训练", "球鞋", "看球", "后卫", "cba", "CBA", "gym", "GYM"]),
    ("舞蹈", ["舞蹈", "编舞", "翻跳", "宅舞", "舞者", "跳舞", "芭蕾", "街舞", "现代舞"]),
    ("鬼畜", ["鬼畜", "调教", "人力", "VOCALOID", "音MAD"]),
    ("音乐", ["歌手", "音乐", "作曲", "编曲", "乐器", "钢琴", "吉他", "小提琴", "演唱", "翻唱", "合唱", "乐队", "rapper", "说唱", "hip-hop", "hiphop", "beat", "交响", "乐团", "演奏", "原创音乐", "唱作", "作词", "声乐"]),
    ("游戏", ["游戏", "电竞", "攻略", "实况", "steam", "主机", "手游", "网游", "LOL", "英雄联盟", "王者荣耀", "原神", "崩坏", "星穹铁道", "minecraft", "我的世界", "吃鸡", "和平精英", "魔兽", "星际", "dota", "CS", "valorant", "瓦罗兰特", "apex", "游戏解说", "游戏测评"]),
    ("美食", ["美食", "探店", "烹饪", "做饭", "烘焙", "食谱", "料理", "厨房", "吃货", "甜点", "家常菜", "烧烤", "火锅", "电子榨菜", "吃饭", "下饭"]),
    ("时尚美妆", ["美妆", "穿搭", "护肤", "化妆", "发型", "时尚", "美容", "口红", "眼影", "粉底", "香水"]),
    ("动画番剧", ["动漫", "二次元", "MAD", "手书", "漫评", "声优", "番剧", "动画", "cos", "cosplay"]),
    ("科技数码", [
        "科技", "数码", "AI", "人工智能", "编程", "程序员", "代码", "开源", "算法",
        "python", "java", "golang", "rust", "typescript", "javascript",
        "机器学习", "深度学习", "大模型", "LLM", "agent",
        "芯片", "硬件", "软件", "开发", "前端", "后端", "全栈",
        "极客", "数码评测", "手机评测", "电脑", "笔记本",
        "机器人", "自动驾驶", "航天", "火箭", "卫星",
    ]),
    ("知识教育", [
        "科普", "学术", "教授", "博士", "博士后", "研究员", "博士在读", "硕士",
        "哲学", "历史", "法律", "经济", "金融", "数学", "物理", "化学", "生物",
        "医学", "心理", "教育", "考研", "高考", "学习",
        "知识", "科学", "讲书", "读书",
        "时政", "新闻", "军事", "国防", "解放军",
        "官方账号", "官方", "官号", "法院", "共青团", "人民",
        "记者", "编辑", "评论员", "分析师",
        "律师", "医生", "建筑师",
        "访谈", "访谈录", "小说", "作家", "作者", "诗", "文学",
        "纪录片", "纪实",
    ]),
    ("影视娱乐", [
        "影视", "电影", "综艺", "追剧", "电视剧", "解说", "剪辑",
        "演员", "导演", "编剧", "制片",
        "娱乐", "八卦", "明星", "偶像", "男团", "女团",
        "影剧", "侃剧", "剧评", "影评", "片场", "脱口秀", "主持人", "电影解说",
    ]),
    ("生活日常", [
        "vlog", "Vlog", "日常", "生活", "家居", "亲子", "宠物", "猫", "狗",
        "旅行", "旅游", "留学", "海外",
        "情感", "成长", "记录",
        "爷爷", "奶奶", "爸爸", "妈妈", "外婆", "外公",
        "摄影", "拍照", "相机", "摄影师", "手机摄影",
        "老人", "老年", "养老",
    ]),
]


def normalize_category(category: str) -> str:
    category = (category or "").strip()
    aliases = {
        "影视": "影视娱乐",
        "娱乐": "影视娱乐",
        "体育": "运动健身",
        "健身运动": "运动健身",
        "数码": "科技数码",
        "科教": "知识教育",
    }
    if category in CATEGORIES:
        return category
    return aliases.get(category, "其他")


def fallback_classify_user(
    uname: str, sign: str, official_verify_desc: str, official_verify_type: int
) -> tuple[str, str, str]:
    text = f"{official_verify_desc} {sign} {uname}".lower()

    if official_verify_type in (0, 1) and official_verify_desc:
        official_lower = official_verify_desc.lower()
        for cat, keywords in CATEGORY_RULES:
            for kw in keywords:
                if kw.lower() in official_lower:
                    return (cat, "high", f"官方认证：{official_verify_desc}")

    for cat, keywords in CATEGORY_RULES:
        for kw in keywords:
            if kw.lower() in sign.lower():
                return (cat, "medium", f"简介含关键词「{kw}」")

    for cat, keywords in CATEGORY_RULES:
        for kw in keywords:
            if kw.lower() in uname.lower():
                return (cat, "low", f"昵称含关键词「{kw}」")

    if any(w in text for w in ["科普", "科学", "知识", "讲", "解", "学", "读"]):
        return ("知识教育", "low", "模型不可用，文本含泛知识词")
    if any(w in text for w in ["游戏", "玩", "实况"]):
        return ("游戏", "low", "模型不可用，文本含泛游戏词")
    if any(w in text for w in ["音乐", "歌", "唱"]):
        return ("音乐", "low", "模型不可用，文本含泛音乐词")

    return ("其他", "low", "模型不可用且本地规则无法明确归类")


def build_batch_prompt(users: list[dict[str, Any]]) -> str:
    payload = []
    for user in users:
        payload.append(
            {
                "mid": user["mid"],
                "uname": user.get("uname", ""),
                "sign": user.get("sign", ""),
                "official_verify_desc": user.get("official_verify_desc", ""),
                "official_verify_type": user.get("official_verify_type", -1),
            }
        )
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))


def parse_model_output(content: str) -> list[dict[str, Any]]:
    text = content.strip()
    if "```" in text:
        parts = text.split("```")
        candidates = [part for part in parts if "[" in part and "]" in part]
        if candidates:
            text = candidates[0]
            if text.lstrip().startswith("json"):
                text = text.split("\n", 1)[1]
    start = text.find("[")
    end = text.rfind("]")
    if start == -1 or end == -1 or end < start:
        raise ValueError("Model output does not contain a JSON array")
    parsed = json.loads(text[start : end + 1])
    if not isinstance(parsed, list):
        raise ValueError("Model output is not a list")
    return parsed


def classify_batch_with_deepseek(users: list[dict[str, Any]]) -> list[dict[str, Any]]:
    last_error: Exception | None = None
    for attempt in range(RETRY_COUNT + 1):
        try:
            response = requests.post(
                DEEPSEEK_ENDPOINT,
                headers={"Content-Type": "application/json"},
                json={
                    "model": DEEPSEEK_MODEL,
                    "stream": False,
                    "messages": [
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {
                            "role": "user",
                            "content": (
                                "请分类下面这些 Bilibili UP 主。\n"
                                "只输出 JSON 数组，每项包含 mid, category, confidence, reason。\n\n"
                                + build_batch_prompt(users)
                            ),
                        },
                    ],
                    "temperature": 0.1,
                },
                timeout=REQUEST_TIMEOUT_SECONDS,
            )
            response.raise_for_status()
            data = response.json()
            if isinstance(data.get("message"), dict):
                content = data["message"].get("content", "")
            else:
                content = data["choices"][0]["message"].get("content", "")
            return parse_model_output(content)
        except (
            requests.RequestException,
            ValueError,
            KeyError,
            json.JSONDecodeError,
        ) as exc:
            last_error = exc
            if attempt >= RETRY_COUNT:
                break
            print(
                f"[classify] retry {attempt + 1}/{RETRY_COUNT} after DeepSeek batch error: {exc}",
                file=sys.stderr,
            )
            time.sleep(RETRY_BACKOFF_SECONDS * (attempt + 1))

    if last_error is None:
        raise RuntimeError("DeepSeek batch failed without an exception")
    raise last_error


def classify_batch_adaptive(
    users: list[dict[str, Any]],
    fallback_counter: dict[str, int],
) -> dict[int, dict[str, Any]]:
    try:
        raw_items = classify_batch_with_deepseek(users)
        return {
            int(item["mid"]): item
            for item in raw_items
            if isinstance(item, dict) and str(item.get("mid", "")).isdigit()
        }
    except Exception as exc:
        if len(users) == 1:
            fallback_counter["count"] += 1
            print(
                f"[classify] DeepSeek single-user batch failed, fallback to local rules: {exc}",
                file=sys.stderr,
            )
            return {}

        midpoint = len(users) // 2
        left = users[:midpoint]
        right = users[midpoint:]
        print(
            f"[classify] split batch of {len(users)} after DeepSeek error: {exc}",
            file=sys.stderr,
        )
        merged = classify_batch_adaptive(left, fallback_counter)
        merged.update(classify_batch_adaptive(right, fallback_counter))
        return merged


def classify_users(users: list[dict[str, Any]]) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    fallback_counter = {"count": 0}
    total_batches = (len(users) + BATCH_SIZE - 1) // BATCH_SIZE

    for index in range(0, len(users), BATCH_SIZE):
        batch = users[index : index + BATCH_SIZE]
        batch_no = index // BATCH_SIZE + 1
        print(
            f"[classify] batch {batch_no}/{total_batches} ({len(batch)} users)",
            file=sys.stderr,
        )

        by_mid = classify_batch_adaptive(batch, fallback_counter)

        for user in batch:
            model_item = by_mid.get(int(user["mid"]))
            if model_item:
                category = normalize_category(str(model_item.get("category", "")))
                confidence = str(model_item.get("confidence", "low")).strip().lower()
                if confidence not in CONFIDENCE_LEVELS:
                    confidence = "low"
                reason = str(model_item.get("reason", "")).strip() or "DeepSeek 分类"
            else:
                category, confidence, reason = fallback_classify_user(
                    user.get("uname", ""),
                    user.get("sign", ""),
                    user.get("official_verify_desc", ""),
                    user.get("official_verify_type", -1),
                )

            results.append(
                {
                    "mid": user["mid"],
                    "uname": user.get("uname", ""),
                    "sign": user.get("sign", ""),
                    "url": f"https://space.bilibili.com/{user['mid']}",
                    "face": user.get("face", ""),
                    "official_verify_type": user.get("official_verify_type", -1),
                    "official_verify_desc": user.get("official_verify_desc", ""),
                    "category": category,
                    "confidence": confidence,
                    "reason": reason,
                }
            )

        time.sleep(REQUEST_PAUSE_SECONDS)

    if fallback_counter["count"]:
        print(f"[classify] fallback_count: {fallback_counter['count']}", file=sys.stderr)
    return results


def main() -> None:
    input_path = sys.argv[1] if len(sys.argv) > 1 else None
    output_path = sys.argv[2] if len(sys.argv) > 2 else None
    if not input_path:
        print(
            "Usage: python3 classify.py <following_raw.json> [following.json]",
            file=sys.stderr,
        )
        sys.exit(1)

    with open(input_path) as handle:
        users = json.load(handle)

    classified = classify_users(users)

    stats = Counter(c["category"] for c in classified)
    for cat, count in stats.most_common():
        pct = count / len(classified) * 100
        print(f"  {cat}: {count} ({pct:.1f}%)", file=sys.stderr)
    print(f"  TOTAL: {len(classified)}", file=sys.stderr)

    if output_path:
        temp_path = f"{output_path}.tmp"
        with open(temp_path, "w") as handle:
            json.dump(classified, handle, ensure_ascii=False, indent=2)
        os.replace(temp_path, output_path)
    else:
        json.dump(classified, sys.stdout, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
