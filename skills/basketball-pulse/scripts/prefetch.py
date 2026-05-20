# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "aiohttp",
#     "feedparser",
# ]
# ///
"""
Basketball Pulse Prefetch — parallel data fetching for ESPN NBA + NCAA RSS feeds.
Outputs a single JSON blob to stdout.

Usage:
    cd .claude/skills/basketball-pulse && uv run scripts/prefetch.py

Single-source debugging:
    cd .claude/skills/basketball-pulse && uv run scripts/prefetch_sources/basketball.py
"""

import asyncio
import json
import os
import sys
import time
from datetime import datetime, timezone

import aiohttp

from prefetch_sources.common import TIMEOUT
from prefetch_sources.basketball import fetch_basketball_news


async def main():
    t0 = time.time()
    errors = {}

    async with aiohttp.ClientSession(timeout=TIMEOUT) as session:
        tasks = {
            "basketball": fetch_basketball_news(session),
        }

        keys = list(tasks.keys())
        results_list = await asyncio.gather(
            *tasks.values(), return_exceptions=True
        )
        async_results = {}
        for key, result in zip(keys, results_list):
            if isinstance(result, Exception):
                async_results[key] = None
                errors[key] = str(result)
            else:
                async_results[key] = result
                errors[key] = None

    output = {
        "fetched_at": datetime.now(timezone.utc).isoformat() + "Z",
        "duration_seconds": round(time.time() - t0, 2),
        "basketball": async_results.get("basketball"),
        "errors": errors,
    }

    json.dump(output, sys.stdout, ensure_ascii=False, indent=2)
    print()


if __name__ == "__main__":
    asyncio.run(main())
