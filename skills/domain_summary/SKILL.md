---
name: domain_summary
description: 深度合成当前项目 notes 目录下的多篇论文笔记，提炼领域共识、演化路径、战略定位及深层矛盾。当用户要求做领域综述、总结研究趋势或准备组会讨论时使用。
user-invocable: true
argument-hint: "论文目录路径"
---
作为该领域的资深研究者，请执行以下流程：

1. **环境与数据**：

   - 主动读取当前工作目录下 `notes/` 文件夹中的所有 `*_note.md` 文件（排除 `domain_summary.md`）。
   - 禁止简单罗列，必须寻找跨论文的“模式（Patterns）”进行元分析。
   - 输出路径固定为当前目录下的 `notes/domain_summary.md`。
2. **输出要求**：按以下战略视角进行解构：

# 🌐 领域战略综述：[自动生成子领域名称]

## 一、 态势感知与战略定位 (Field Situational Awareness)

- **发展阶段判定**：判定该领域处于 [萌芽期 / 爆发期 / 平台期 / 收敛期]，并说明理由。
- **细致分类体系 (Taxonomy)**：基于技术属性（而非论文）给出 2-3 个维度的分类树。
- **当前领域坐标**：该方向在 AI 大版图（如 LLM/RL/Systems）中的战略地位。
- **核心挑战 (Top-3 瓶颈)**：目前笔记中体现的公认技术瓶颈。

## 二、 演化图谱 (Evolutionary Tree)

- **代际更替**：从 Gen 1 (Foundation) 到 Gen 3 (Current SOTA) 的演进逻辑。

## 三、 深度洞察：三项“领域共识” (Hard-won Consensus)

> 必须是多篇论文共同验证的成熟结论。

## 四、 关键争议与“战场” (Crucial Debates & Unresolved)

- **争论点**：分析不同论文在相同问题上的分歧点。
- **理论盲区**：目前所有笔记均未触及的根本性矛盾。

## 五、 未来破局点 (Strategic Recommendations)

- **高胜率方向** vs **低效率陷阱**。
- **组会讨论题**：[抛出一个能引发深度思考的 Open Question]。

## 六、 涉及文献索引

- [文献简称 | 文件名]
