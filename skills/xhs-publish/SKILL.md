---
name: xhs-publish
description: "Use when: 用户要把 PDF 笔记发布到小红书 / 一键发帖 / 触发词 'xhs publish' / '发到小红书' / '发布到小红书' / 'publish to xiaohongshu'。把指定 PDF 拆页转图作为图文配图，自动生成学术风文案，调用 xpzouying/xiaohongshu-mcp 的 publish_content 一键发布；强制人工预览确认；支持 --dry-run。"
argument-hint: "PDF 绝对路径；可选 --dry-run；可选 --tags '#自定义1 #自定义2'"
user-invocable: true
---

# 📕 小红书 PDF 笔记一键发帖指令

<prerequisites>
**调用前必须确认 / 自检**：

1. `xpzouying/xiaohongshu-mcp` 已启动并通过 `claude mcp add --transport http xiaohongshu-mcp http://localhost:18060/mcp` 挂载到 MCP 客户端；可用工具至少包含 `check_login_status`、`publish_content`。
2. Python 包 `pymupdf` 可用（`python -c "import pymupdf"` 不报错）。缺失时主动 `pip install pymupdf`。
3. **首步必须先调 `check_login_status`**；未登录直接中止并提示用户运行 `xiaohongshu-login-*` 工具，**禁止** 在 skill 内自行触发二维码扫码流程。
4. 不得使用任何形式的"批量发帖"或"自动回评"——本 skill 一次只处理一个 PDF、一次只发一篇。
</prerequisites>

<instructions>
1. **参数解析**（从用户消息里抽取）：
   - `$PDF_PATH$`：PDF 绝对路径（必需）；
   - `$DRY_RUN$`：是否仅生成产物不真发，默认 `false`；
   - `$EXTRA_TAGS$`：用户额外指定的 tag 列表，默认空。

2. **路径与产物目录**：
   - `$STEM$ = basename($PDF_PATH$, .pdf)`；
   - 默认 `$WORK_DIR$ = dirname($PDF_PATH$)/xhs_post/$STEM$/`；
   - 若 `$WORK_DIR$` 含非 ASCII 字符（中文等），自动迁移到 `~/.cache/xhs-publish/$STEM$/`，避免 xiaohongshu-mcp 已知的中文路径上传失败问题；
   - `mkdir -p $WORK_DIR$`。

3. **拆页转图（强制 PyMuPDF）**：
   - **禁止** 用 `pdftoppm` / `sips` / `pdf2image`（依赖系统包，易踩坑）；
   - 写一个临时脚本 `$WORK_DIR$/_split.py`，用 `pymupdf.open(pdf).load_page(i).get_pixmap(dpi=200)` 导出 `page_001.png … page_NNN.png`；
   - 小红书图文上限 **18 张**：超过则只取前 18 页，并在文案末尾追注「完整版见原文 PDF」；
   - 复制 `page_001.png` 为 `$WORK_DIR$/cover.png` 作为首图。

4. **PDF 文本提取（强制系统能力）**：
   - **禁止** 直接跑未经验证的本地 python 脚本提取文本；
   - **必须** 优先调用系统已安装的 `/pdf` 或 `document-skills` 插件读 `$PDF_PATH$`；
   - 长文档（>30 页）分段读：先读前 15 页拿核心方法，再按需读其它段落。

5. **文案生成（写入 `$WORK_DIR$/post.json`）**：

   按 **§ 模板** 生成 JSON，字段约束：
   - `title`：≤ **20 全角字符**，格式 `【方法/关键词】+ 一句钩子`，例 `【OPD】学生自采+教师密度KL`；超长必须重写，**不得截断英文单词**。
   - `content`：≤ **1000 字符**（按 Python `len(str)`），分四段，段间空一行：
     1. **一句话定位**（≤ 50 字）：`[问题] + [核心创新] + [对比 SOTA 的本质增量]`；
     2. **核心机制**（200~400 字）：把关键公式翻译成中文直觉描述，**不要写 KaTeX/$ 符号**（小红书不渲染）；
     3. **Trade-off / 易错点**（100~200 字）：批判性，挖原文没说透的取舍；
     4. **固定 ending**（见 § Ending 模板，**逐字照搬**，仅替换 `$TOPIC$`）。
   - `tags`：底池 `#论文笔记 #机器学习 #深度学习 #AI #科研日常` + 论文专属 1~3 个（如 `#蒸馏 #强化学习`）+ `$EXTRA_TAGS$`，去重后合计 ≤ **8** 个。
   - `images`：`[<page_001.png 绝对路径>, <page_002.png>, …]`，顺序与 PDF 页一致；
   - `cover`：`<cover.png 绝对路径>`。

6. **预览门控（强制人工确认）**：
   - 把 `title / content / tags / images 张数 / 封面文件名` 用 markdown 代码块完整展示给用户；
   - **必须显式等待用户回复 "确认 / ok / 发布"** 才能进入第 7 步；任何模糊回复（"看看再说"等）都视为 **不发**；
   - 用户要求改文案 → 改 `post.json` 后再次完整展示，直到 confirm。

7. **发布流程**：
   - 若 `$DRY_RUN$=true`：到此停止，告知用户产物落盘位置即可；
   - 否则：
     1. 调 MCP 工具 `check_login_status`，未登录 → 中止并提示运行登录工具；
     2. 调 `publish_content`，参数：
        - `title`、`content`、`tags`：直接取 `post.json`；
        - `images`：用 `post.json.images` 的 **绝对路径列表**（推荐本地路径，不要 HTTP 链）；
     3. 把返回结果写到 `$WORK_DIR$/publish_result.json`；
     4. 失败时：仅在错误信息含 `timeout/网络/connection` 类关键字时自动重试 1 次，其它（风控、违禁词、登录失效、cookie 过期）**直接抛回给用户，不要重试**。

8. **完成后输出**：
   - 摘要：「已发布 / 已落盘到 `$WORK_DIR$`」；
   - 列出 `post.json` 与 `publish_result.json` 的可点击路径；
   - 不写任何描述性总结性套话。
</instructions>

---

## 📐 文案模板（严格执行）

`post.json` 结构示例：

```json
{
  "title": "【OPD】学生自采+教师密度KL",
  "content": "一句话定位：……\n\n核心机制：……\n\nTrade-off：……\n\n以上是我对【On-Policy Distillation】的笔记拆解，欢迎评论区一起 challenge：\n• 哪些 trade-off 我没说透？\n• 你的 setting 下复现得怎么样？\n• 有没有更新的 follow-up 可以串起来？\n如有事实错误或理解偏差，恳请指正 🙏 一起把这条赛道嚼透～",
  "tags": ["#论文笔记", "#机器学习", "#深度学习", "#AI", "#科研日常", "#蒸馏", "#强化学习"],
  "images": ["/abs/path/page_001.png", "/abs/path/page_002.png"],
  "cover": "/abs/path/cover.png"
}
```

## 📌 Ending 模板（逐字照搬、仅替换 `$TOPIC$`）

```
以上是我对【$TOPIC$】的笔记拆解，欢迎评论区一起 challenge：
• 哪些 trade-off 我没说透？
• 你的 setting 下复现得怎么样？
• 有没有更新的 follow-up 可以串起来？
如有事实错误或理解偏差，恳请指正 🙏 一起把这条赛道嚼透～
```

> 该 ending 大约占 130 字，留给前三段约 850 字预算。

---

## 🛠 拆页脚本范本（写到 `$WORK_DIR$/_split.py` 后执行）

```python
import sys, shutil, pathlib, pymupdf

pdf_path = pathlib.Path(sys.argv[1])
out_dir  = pathlib.Path(sys.argv[2])
max_pages = 18
dpi = 200

out_dir.mkdir(parents=True, exist_ok=True)
doc = pymupdf.open(pdf_path)
n = min(len(doc), max_pages)
for i in range(n):
    pix = doc.load_page(i).get_pixmap(dpi=dpi)
    pix.save(out_dir / f"page_{i+1:03d}.png")
doc.close()

shutil.copyfile(out_dir / "page_001.png", out_dir / "cover.png")
print(f"OK pages={n} truncated={len(doc) > max_pages}")
```

调用方式：
```bash
python "$WORK_DIR$/_split.py" "$PDF_PATH$" "$WORK_DIR$"
```

---

## ⚠️ 风险与边界

- 标题超长 / 正文超长 → **不发**，先回到第 5 步重写。
- 含小红书违禁词（引流 / 微信号 / 联系方式 / 绝对化广告语等）→ 主动告警，不擅自删改用户原意，请用户确认。
- 路径含中文 → 自动复制到 `~/.cache/xhs-publish/<stem>/` 再发。
- 同一账号不要在多端同时登录，避免被踢下线。
- 本 skill 不处理：视频笔记 / 定时发布 / 多账号 / 自动回评 / 批量发帖 —— 这些场景请单独提需求。
