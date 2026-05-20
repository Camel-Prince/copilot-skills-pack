# Copilot Skills Pack

> 个人 GitHub Copilot Skills 集合，方便在新机器上一键部署。

## Skills 清单（36 个）

| Skill | 用途 |
|-------|------|
| amap | 高德地图 API（地理编码、路线规划、POI 查询） |
| article-poster | 文章转信息图海报 |
| article-to-html-skill | Markdown 转学术风单页 HTML |
| basketball-pulse | 🏀 篮球简报（NBA/CBA/中国男女篮） |
| bilibili-dynamics | B 站 UP 主动态抓取 |
| bilibili-following | B 站关注列表分类整理 |
| bootstrap | 首次引导对话 |
| claude-usage | Claude 用量查询 |
| consulting-analysis | 咨询级研究报告生成 |
| current-time | 当前时间查询 |
| daily-hunt | 每日科技产品发现（Product Hunt + GitHub Trending） |
| daily-pollen | 花粉过敏指数播报 |
| data-analysis | Excel/CSV 数据分析 |
| deep-research | 多角度深度研究 |
| domain_summary | 论文笔记领域综述 |
| ecom-shot | 电商产品图 AI 生成提示词 |
| find-skills | 技能发现与安装 |
| fix-my-life | 生活复盘对话 |
| frontend-design | 前端 UI 设计生成 |
| git-push | 一键 git commit & push |
| github-deep-research | GitHub 仓库深度分析 |
| glassify-ui | UI 截图转 3D 渲染 prompt |
| heartbeat | 兴趣主动监测推送 |
| image-generation | AI 图像生成 |
| lab-interpreter | 医学检验报告解读 |
| paper_read | 学术论文深度解构 |
| ppt-generation | PPT 幻灯片生成 |
| pulse | 每日工作/科技简报 |
| scheduled-tasks | 定时任务管理 |
| skill-creator | 技能创建与管理 |
| stock | 股票行情查询 |
| technical-writing-skill | 技术文章写作 |
| vercel-deploy-claimable | Vercel 一键部署 |
| weather-report | 天气预报 |
| web-design-guidelines | Web UI 设计规范审查 |
| xhs-publish | 小红书笔记发布 |

## 一键部署

```bash
git clone https://github.com/Camel-Prince/copilot-skills-pack.git
cd copilot-skills-pack
./install.sh
```

安装脚本会将所有 skills 复制到 `~/.claude/skills/` 目录。

## 手动部署

如果只想安装部分 skills，直接复制需要的文件夹：

```bash
cp -r skills/<skill-name> ~/.claude/skills/
```

## 更新

```bash
cd copilot-skills-pack
git pull
./install.sh
```
