# /// script
# requires-python = ">=3.10"
# dependencies = ["aiohttp", "feedparser"]
# ///
"""
Basketball news fetcher — ESPN NBA + NCAA RSS feeds.
Replaces the DDGS-based basketball search which is blocked in CN network.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

if __name__ == "__main__" and __package__ is None:
    _scripts = Path(__file__).resolve().parent.parent
    if str(_scripts) not in sys.path:
        sys.path.insert(0, str(_scripts))

import aiohttp
import feedparser

from prefetch_sources.common import TIMEOUT, UA

# Keywords for filtering China-related content
_CHINA_KEYWORDS = [
    "china", "chinese", "beijing", "shanghai", "guangdong",
    "liaoning", "zhejiang", "xinjiang", "CBA", "FIBA",
    "yao ming", "yi jianlian", "wang zhelin", "zhou qi",
    "guo ailun", "zhao jiwei", "cui yongxi",
]
_INTERNATIONAL_KEYWORDS = [
    "international", "overseas", "euroleague", "europe",
    "australia", "NBL", "fiba", "global",
]


def _extract_entry(entry) -> dict:
    """Normalize a feedparser entry to a dict."""
    return {
        "title": entry.get("title", ""),
        "url": entry.get("link", ""),
        "content": entry.get("summary", entry.get("description", "")),
        "published": entry.get("published", ""),
    }


def _remove_html(text: str) -> str:
    """Strip HTML tags from text."""
    return re.sub(r"<[^>]+>", "", text)


def _matches_keywords(entry: dict, keywords: list[str]) -> bool:
    """Check if entry title or content contains any of the keywords."""
    text = (entry.get("title", "") + " " + entry.get("content", "")).lower()
    return any(kw.lower() in text for kw in keywords)


async def fetch_espn_nba(
    session: aiohttp.ClientSession,
) -> list[dict]:
    """Fetch ESPN NBA RSS feed."""
    url = "https://www.espn.com/espn/rss/nba/news"
    try:
        async with session.get(url, headers={"User-Agent": UA}) as resp:
            text = await resp.text()
        feed = feedparser.parse(text)
        entries = []
        for entry in feed.entries[:15]:
            e = _extract_entry(entry)
            e["content"] = _remove_html(e["content"])[:300]
            entries.append(e)
        return entries
    except Exception:
        return []


async def fetch_espn_ncaa(
    session: aiohttp.ClientSession,
) -> list[dict]:
    """Fetch ESPN NCAA RSS feed (for young/overseas players)."""
    url = "https://www.espn.com/espn/rss/ncb/news"
    try:
        async with session.get(url, headers={"User-Agent": UA}) as resp:
            text = await resp.text()
        feed = feedparser.parse(text)
        entries = []
        for entry in feed.entries[:15]:
            e = _extract_entry(entry)
            e["content"] = _remove_html(e["content"])[:300]
            entries.append(e)
        return entries
    except Exception:
        return []


async def fetch_basketball_news(
    session: aiohttp.ClientSession,
) -> dict[str, list[dict]]:
    """
    Fetch basketball news for all 5 Pulse categories.
    Returns a dict keyed by category label.
    """
    nba_raw = await fetch_espn_nba(session)
    ncaa_raw = await fetch_espn_ncaa(session)

    # NBA Today: all NBA entries
    nba_entries = nba_raw[:10]

    # CBA Today: NBA entries mentioning China/CBA
    cba_entries = [e for e in nba_raw if _matches_keywords(e, _CHINA_KEYWORDS)]

    # 中国男篮 Today: NBA entries about Chinese national team players
    china_men_keywords = [
        "china", "chinese national", "team china", "fiba asia",
        "cui yongxi", "zhou qi", "wang zhelin", "guo ailun",
        "zhao jiwei", "zhang zhenlin", "zeng fanbo",
    ]
    men_entries = [e for e in nba_raw if _matches_keywords(e, china_men_keywords)]

    # 中国女篮 Today: NBA/NCAA entries about Chinese women's basketball
    women_keywords = [
        "china women", "chinese women", "wnba china",
        "li yueru", "han xu", "li meng", "yang liwei",
        "wang sijing",
    ]
    women_entries = [e for e in nba_raw + ncaa_raw if _matches_keywords(e, women_keywords)]

    # 海外青年球员 Today: NCAA entries + NBA entries about international young players
    young_keywords = [
        "international", "overseas", "euro", "fiba",
        "rookie", "prospect", "draft", "recruit",
        "freshman", "sophomore", "college",
        "australia", "europe", "france", "spain",
        "serbia", "greece", "turkey", "lithuania",
        "canada", "germany", "italy",
    ]
    young_raw = [
        e for e in nba_raw + ncaa_raw
        if _matches_keywords(e, young_keywords)
    ]
    # Deduplicate: prefer NCAA over NBA for young players
    seen_titles = set()
    young_entries = []
    for e in ncaa_raw + nba_raw:
        t = e.get("title", "")
        if _matches_keywords(e, young_keywords) and t not in seen_titles:
            seen_titles.add(t)
            young_entries.append(e)

    return {
        "NBA Today": nba_entries,
        "CBA Today": cba_entries,
        "中国男篮 Today": men_entries,
        "中国女篮 Today": women_entries,
        "海外青年球员 Today": young_entries[:10],
    }


async def _cli() -> None:
    async with aiohttp.ClientSession(timeout=TIMEOUT) as session:
        result = await fetch_basketball_news(session)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    import asyncio

    asyncio.run(_cli())
