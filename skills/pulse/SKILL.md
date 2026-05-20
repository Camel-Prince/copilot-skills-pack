---
name: pulse
description: >
  📡 Pulse — Twice-daily work/tech briefing for group distribution.
  Covers product launches, open-source trends, curated news, podcasts, and weather.
  Designed to be triggered by cronjob at 9AM and 2PM, or manually.
  Use this skill only when the user says "pulse" or "/pulse".
user-invocable: true
---

# 📡 Pulse

A comprehensive twice-daily briefing combining product launches, open-source trends, curated news, and weather forecasts. Runs at morning and afternoon, or manually.

## Locale

The final output should be in the user's preferred language which is `zh-CN` simplified Chinese.

## Workflow Overview

Execute the following steps in order. **Do NOT call `web_fetch`/`web_search` for sources that prefetch returned successfully** — use the prefetch JSON when building Step 4. If a prefetch source's `errors` entry is non-null, fall back to `web_fetch`/`web_search` for that source only.

---

### Step 1: Collect All Data

**1a. Run prefetch script**:
```bash
uv run ~/.claude/skills/pulse/scripts/prefetch.py
```
Returns a JSON blob with `producthunt`, `github_trending`, `google_news`, `podcasts`, `weather` (Beijing/Shexian/Dongying), and when `GITHUB_OAUTH_TOKEN` is set: `agentara_stars`, `helixent_stars`.

**1b. No additional fetches required** — all data comes from prefetch or the searches below.

- Use prefetch as-is for Product Hunt, GitHub Trending, Google News, Podcasts, and Weather in Step 4.
- If a slice fails, recover that slice only via `web_fetch`/`web_search`.

---

### Step 2: Curate All Content

**Podcasts** come from prefetch only — do not run a separate podcast search here.

Merge **`google_news`** from prefetch with supplemental items from the web searches below.

#### 2a: Alibaba & ByteDance Corporate News

1. From `prefetch.searches`, look for: earnings reports, major product launches, leadership changes, regulatory actions, acquisitions, layoffs, stock-moving events.
2. If nothing material, skip this sub-section entirely — do NOT pad with trivial news.

#### 2b: AI Industry News

1. From `prefetch.searches`, look for: major model releases, notable funding rounds, regulatory developments, breakthrough research, significant product launches in the AI space.
2. Only leave the news items that have happened today or are about to happen imminently.

#### 2c: Google News Merge

Merge relevant Google News headlines from prefetch into the curated list.

#### 2d: Curation Rules (MUST follow)

Before finalizing the news list, apply these filters strictly:

- **Timeliness**: The event MUST have happened today or be about to happen imminently. Do not include stories from yesterday or earlier unless they broke overnight and are still developing.
- **Significance**: Would the reader want to be interrupted to learn about this? If not, skip it.
- **Deduplication**: Avoid repeating stories from prior Pulse issues. If a story is a meaningful update to a previous one, include it with a "🔄 进展更新" note.
- **Result**: Aim for **3–8 news items total** across all sub-categories (including merged Google News). Fewer is better than padding.

---

### Step 3: Final Deduplication

After Step 2, before assembling the final output:

1. Review all items in the **News** section for duplicates.
2. Remove duplicate stories. If a story is a meaningful update to a developing event, keep one entry with a "🔄 进展更新" note.

---

### Step 4: Assemble Output

> **BEFORE YOU WRITE ANY OUTPUT, VERIFY:**
> - [ ] Step 2 curated 3–8 news items
> - [ ] If not: go back to Step 2 NOW, do not skip
>
> **CRITICAL — OUTPUT STARTS WITH THE TITLE, NOTHING ELSE.**
> Your very first character of output MUST be `#`. No preamble, no status updates, no "数据已收集完毕", no "正在整理", no "以下是今日Pulse", no transition sentences of any kind. The Pulse title IS the start of your response.

Use the following template. All section titles and product/repo/news names MUST be hyperlinked directly — no separate "sources" section.

Language: Chinese (full-width punctuation: ，、：！？。）for prose; English for product names, repo names, and technical terms.

```markdown
# 📡 Pulse | {🌅 or 🌆} — {YYYY年M月D日}

## <font color="navy">🚀 Product Hunts</font>

- **[Product Name](https://www.producthunt.com/posts/slug)** {upvotes if available}
简短介绍与点评（简体中文）。

- **[Product Name](URL)**
...

(5-10 items)

---

## <font color="navy">🔥 GitHub Trending</font>

- **[owner/repo](https://github.com/owner/repo)** ⭐ {total stars} (+{today})
Description。{Language}。简短点评（简体中文）。

- **[owner/repo](URL)** ⭐ ...
...

(5 items)

---

## <font color="navy">📰 News</font>

- **[Headline](URL)**
1–2 sentence summary（简体中文）。

- **[Headline](URL)**
...

(3–8 items, or fewer if it's a quiet day)

---

## <font color="navy">🎙️ Podcasts</font> (If exists updates)

- **[Channel Name - Episode Title](episode_url)** — Podcast Name
shownotes 摘要（1-2 句简体中文重点总结）。

- **[Episode Title](episode_url)** — Podcast Name
...

(1-3 items)

---

## <font color="navy">️ Weather</font>

**🧱 北京**
- 今天：{emoji} {type}，{low}°C ~ {high}°C
- 明天：{emoji} {type}，{low}°C ~ {high}°C

**🏔️ 涉县**
- 今天：{emoji} {type}，{low}°C ~ {high}°C
- 明天：{emoji} {type}，{low}°C ~ {high}°C

**🌊 东营**
- 今天：{emoji} {type}，{low}°C ~ {high}°C
- 明天：{emoji} {type}，{low}°C ~ {high}°C

{综合三座城市天气，带雨伞、洗车等建议}

---

> ✨ 本 Pulse 由 [Agentara](https://github.com/MagicCube/agentara) 智能生成{if agentara_stars} | 已有 {agentara_stars} 颗 ⭐ {/if}
> 📡 [打造你的专属 Pulse](https://github.com/MagicCube/agentara)，别忘了 ⭐ Star
> 👨🏻‍💻 [Helixent](https://github.com/MagicCube/helixent)开源 Coding Agent {if helixent_stars}已有 {helixent_stars} 颗 ⭐ ，欢迎试用{/if}

> **Footer rule**: If `prefetch.agentara_stars` is a number, show the star count after "智能生成". If `prefetch.helixent_stars` is a number, append the Helixent link and count as in the template. If either value is `null`, omit that repo’s star segment — do NOT fallback to web search or web fetch.
```

### Formatting Rules

- **No preamble** ⚠️: Your response MUST start directly with `# 📡 Pulse | ...`. The `#` character must be literally the first character you output. Do NOT output any text before the title — no "数据已收集完毕", no "正在组装", no "以下是", no introductory sentences whatsoever. Violation of this rule is a critical formatting error.
- **Headings**: Use `#` for top-level, `##` for sections, and list for individual items. This maps well to Feishu / Word export.
- **Links**: Every product, repo, and news headline MUST be a Markdown list item with a bold clickable title: `- **[Title](URL)**`. Do not put URLs only in a footnote or separate "sources" block.
- **Weather emojis**: Use appropriate weather emojis inline with the weather type.
- **Brevity**: Each item's commentary should be 1–2 sentences max. The entire Pulse should be scannable in under 2 minutes.
- **No filler**: If a section has nothing noteworthy, include a one-liner like "今天暂无重大新闻" rather than padding.
- **Chinese punctuation**: All Chinese prose uses full-width punctuation (，。：！？、）。
- **Do NOT use citations or `` tags**: Pulse is a briefing, not a research report. Source attribution is handled by the hyperlinks in list items.
- **No duplication**: Do not include the same news item in the same day.
- **Content differentiation**: The morning issue (9AM) focuses on overnight news + early developments; the afternoon issue (2PM) covers daytime news + previews. Avoid repeating the exact same stories from the same day's earlier issue; if unavoidable, add new angles or progress updates.
- **No agent team or sub-agent/sub-task**: Do not apply any agent team or sub-agent/sub-task to perform this skill. This skill is a single agent.
