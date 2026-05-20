# 🎬 Bilibili Following — AI 关注分组助手

> 一键拉取你的 B 站关注列表，用 **DeepSeek V4 Pro** 按内容方向语义分类，并**真实同步**回 B 站网页分组。

[![Python](https://img.shields.io/badge/python-3.10+-blue)](https://www.python.org/)
[![DeepSeek](https://img.shields.io/badge/AI-DeepSeek%20V4%20Pro-purple)](https://deepseek.com/)

---

## ✨ 功能

- 📥 **全量拉取** — 通过 B 站 API 拉取你关注的所有 UP 主（含昵称、签名、认证信息）
- 🧠 **AI 语义分类** — DeepSeek V4 Pro 根据内容方向将 UP 主归入 14 个类别
- 🔄 **网页同步** — 将分类结果真实地重建到你的 B 站关注分组中
- 🗑️ **自动清理** — 已注销的账号自动取消关注
- 🔁 **迭代精炼** — 对"其他"组反复重新分类，直到无法再细分
- 📹 **视频元数据** — 抓取 UP 主最近投稿，用标题辅助判断模糊账号
- 🆕 **动态扩展** — 如果某 UP 主风格不在已有分类中，可创建新分组

---

## 📂 分类维度

| 分类 | 典型内容 |
|------|---------|
| 知识教育 | 科普、学术、课程、历史、法律、时政、经济 |
| 科技数码 | 数码评测、编程、AI、开源、硬件、软件 |
| 音乐 | 翻唱、原创音乐、乐器演奏、说唱、合唱 |
| 游戏 | 游戏实况、电竞、攻略、主机/手游 |
| 影视娱乐 | 影视解说、综艺、追剧、影评、脱口秀 |
| 生活日常 | vlog、日常、旅行、宠物、家居、摄影 |
| 运动健身 | 健身、跑步、球类、户外、体育赛事 |
| 美食 | 探店、烹饪、烘焙、美食测评 |
| 动画番剧 | 动漫、二次元、MAD、漫评、COS |
| 汽车 | 汽车评测、改装、机车、赛车 |
| 舞蹈 | 编舞、翻跳、宅舞、街舞 |
| 时尚美妆 | 美妆教程、穿搭、护肤、发型 |
| 鬼畜 | 鬼畜调教、人力VOCALOID |
| 其他 | 无法明确归类的，等待手动处理 |

---

## 🚀 快速开始

### 1. 准备 Cookie

在 `~/.agentara/bilibili_cookie` 中存放你的 B 站 Cookie：

```
SESSDATA=xxx; bili_jct=xxx; DedeUserID=xxx
```

> 获取方式：浏览器登录 bilibili.com → F12 → Application → Cookies → 复制对应值

### 2. 拉取关注列表

```bash
cd scripts
python3 fetch_following.py > /tmp/following_raw.json
```

输出为 JSON 数组，每项含 `mid`、`uname`、`sign`、认证信息。

### 3. AI 分类

```bash
BILIBILI_CLASSIFY_BATCH_SIZE=10 python3 classify.py /tmp/following_raw.json /tmp/following.json
```

> 需要本地 DeepSeek 代理运行在 `localhost:8765`。

### 4. 同步到 B 站分组

```bash
python3 sync_groups.py /tmp/following.json
```

这一步骤**会真实修改你的 B 站网页分组**，包括：
- 备份当前分组结构
- 删除旧自定义分组
- 按分类结果创建新分组
- 将所有关注移入对应分组
- 校验最终计数

### 5. 迭代精炼"其他"

```bash
python3 auto_refine.py /tmp/following.json
```

反复对"其他"组重新分类，每轮移走到有明确类别的账号，直到无法再细分。

### 6. 视频元数据增强（可选）

```bash
python3 enrich_others.py /tmp/following.json --sync
```

抓取"其他"组 UP 主的最近 5 个视频标题，喂给 DeepSeek 做更精准的分类。

---

## 🧩 脚本说明

| 脚本 | 功能 |
|------|------|
| `fetch_following.py` | 从 B 站 API 拉取全部关注列表 |
| `classify.py` | 批量 DeepSeek 分类（支持递归拆批、重试、本地兜底） |
| `sync_groups.py` | 将 `following.json` 同步到 B 站网页分组 |
| `auto_refine.py` | 迭代分类"其他"组直到无进展 |
| `enrich_others.py` | 抓取视频元数据辅助分类（支持新创分区） |
| `refine_others.py` | 早期精炼脚本（已被 `auto_refine.py` 替代） |

---

## ⚙️ 环境变量

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `DEEPSEEK_PROXY_URL` | `http://localhost:8765/api/chat` | DeepSeek 代理地址 |
| `DEEPSEEK_MODEL` | `deepseek-v4-pro` | 模型名称 |
| `BILIBILI_CLASSIFY_BATCH_SIZE` | `20` | 每批发送的用户数 |
| `DEEPSEEK_TIMEOUT_SECONDS` | `120` | 单次请求超时（秒） |
| `DEEPSEEK_RETRY_COUNT` | `2` | 失败重试次数 |

---

## 🎯 设计理念

### 从硬匹配到语义理解

初版用关键词硬匹配分类，效果很差——"篮球训练师"被分到"其他"而不是"运动健身"。改了方案：把昵称、签名、认证信息打包发给 DeepSeek V4 Pro，让模型像人一样理解——

> "JR不做史密斯"、"控球后卫FMr" → 哪怕签名里没写"篮球"，语义上都是运动健身

### 批量 × 递归 × 稳态

全量 900+ 分类需要稳定的工程支撑：

- **批量请求**：一次发 10-20 个用户，减少 API 调用开销
- **递归拆批**：遇到超时或坏 JSON 时自动切半重试，不丢数据
- **原子写入**：分类结果先写 `.tmp` 再 `os.replace`，避免中途崩溃损坏
- **本地兜底**：只有代理完全不可用时才退回关键词规则

### 迭代精炼

第一次全量分类后，"其他"里还有大量「信息太少但并非完全无法判断」的账号。迭代脚本反复对"其他"组重新分类——换个上下文，同一个 UP 主可能就能被归入某个类别。

### 视频元数据增强

对实在无法判断的账号，抓取最近投稿的标题和描述。一个只有奇怪昵称的 UP 主，看到他发的视频标题是"欧冠决赛复盘"或"Vue3 源码逐行解析"，就能确定是运动健身还是科技数码。

### 网页分组真实同步

不只是生成 JSON——`sync_groups.py` 会：

1. 备份当前所有 B 站分组（完整 snapshot）
2. 删除旧自定义分组（成员自动回到默认组）
3. 按 `following.json` 的 `category` 创建新分组
4. 将每个 UP 主移到对应分组
5. 校验最终计数是否匹配

---

## 📄 输出格式

```json
{
  "mid": 51418192,
  "uname": "刘书程AS",
  "sign": "篮球技术教练",
  "url": "https://space.bilibili.com/51418192",
  "category": "运动健身",
  "confidence": "high",
  "reason": "篮球技术教练，视频标题均为篮球技术教学"
}
```

---

## 📊 实测效果

在作者账号上（923 关注）实测结果：

| 分类 | 数量 |
|------|------|
| 知识教育 | 296 |
| 生活日常 | 129 |
| 音乐 | 93 |
| 影视娱乐 | 80 |
| 科技数码 | 66 |
| 运动健身 | 66 |
| 游戏 | 61 |
| 其他 | 49 |
| 美食 | 31 |
| 动画番剧 | 24 |
| 鬼畜 | 9 |
| 时尚美妆 | 7 |
| 汽车 | 6 |
| 舞蹈 | 6 |

> "其他"从最初的 239 降至 49，通过多轮迭代精炼移走了 190 个模糊账号。

---

## 📝 License

MIT
