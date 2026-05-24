---
id: "151b748f1384"
title: "Orak: A Foundational Benchmark for Training and Evaluating LLM Agents on Diverse Video Games"
authors: "Dongmin Park, Minkyu Kim, Beongjun Choi, Junhyuck Kim, Keon Lee, Jonghyun Lee, Inkyu Park, Byeong-Uk Lee, Jaeyoung Hwang, Jaewoo Ahn, Ameya S. Mahabaleshwarkar, Bilal Kartal, Pritam Biswas, Yoshi Suhara, Kangwook Lee, Jaewoong Cho"
arxiv_id: "2506.03610"
url: "https://arxiv.org/abs/2506.03610"
published: "2025-06-04"
domain: "strategy_game"
source: "conference:iclr:2026"
tags: ["LLM-agent", "game-benchmark", "video-games", "MCP", "fine-tuning", "agentic-modules", "leaderboard", "arena"]
quality_score: 9.0
ingested_at: "2026-05-24"
venue: "ICLR 2026 (Poster)"
---

# Orak: A Foundational Benchmark for Training and Evaluating LLM Agents on Diverse Video Games

> Source: [arxiv.org/abs/2506.03610](https://arxiv.org/abs/2506.03610)
> Code: [github.com/krafton-ai/Orak](https://github.com/krafton-ai/Orak) | Data: [huggingface.co/datasets/KRAFTON/Orak](https://huggingface.co/datasets/KRAFTON/Orak)
> Venue: ICLR 2026

**机构**：KRAFTON × NVIDIA × UW-Madison × Seoul National University × Ludo Robotics
**16 位作者**，核心贡献 11 人

---

## 📌 快速卡片

### 问题
现有游戏 Benchmark 的三大不足：
1. **游戏太简单**：多为文字游戏或 2D 网格，缺少真实复杂视频游戏
2. **缺少 Agent 模块评测**：未系统研究自我反思、记忆、规划等对游戏表现的影响
3. **缺少微调数据**：没有把预训练 LLM 对齐为游戏 Agent 的数据集

### 方法
**Orak** — 覆盖 **12 款主流视频游戏 × 6 大类型**的评测与训练基准：
- 基于 **MCP（Model Context Protocol）** 的即插即用接口
- 游戏环境和 Agent 模块各自作为独立 MCP Server，LLM 通过工具调用交互
- 发布由 GPT-4o/o3-mini 生成的专家游戏轨迹微调数据集（~11K 样本）
- 三种评测维度：**游戏排行榜、LLM 对战竞技场、Ablation 研究**

### 12 款游戏列表

| 游戏 | 类型 | 发行年份 |
|------|------|----------|
| Street Fighter III | 动作（格斗） | 1997 |
| Super Mario | 动作（平台跳跃） | 2018（模拟器版） |
| Ace Attorney | 冒险（法庭推理） | 2001 |
| Her Story | 冒险（叙事探案） | 2015 |
| Pokémon Red | RPG | 1996 |
| Darkest Dungeon | RPG（地牢探险） | 2016 |
| Minecraft | 沙盒 | 2011 |
| Stardew Valley | 模拟经营 | 2016 |
| StarCraft II | RTS | 2010 |
| Slay the Spire | 策略（卡牌Roguelike） | 2017 |
| Baba Is You | 解谜 | 2019 |
| 2048 | 解谜（数字滑动） | 2014 |

### 关键结果
- **闭源 > 开源**：Gemini-2.5-pro 排名第一（avg rank 3.5），GPT-5/4o 第二（3.6），开源 8B 以下几乎零分
- **Agent 模块效果分化**：GPT-4o 随着增加反思/规划模块持续改进，而小模型 LLaMA-3B 反而退化
- **竞技场颠覆**：Street Fighter III 中 Minitron-8B 击败所有 LLM（含 GPT-4o），说明对抗场景改变游戏动态
- **视觉输入未充分利用**：仅用图像输入大幅掉分，图文混合输入效果不稳定
- **微调泛化**：游戏微调可迁移到非游戏任务（WebShop-E 从 0% 提升至 8.4%，Math500 从 29.6→36.1）

---

## 🔬 深度分析

### 方法详解

**1. MCP 接口设计**
每个游戏环境和每个 Agent 模块（反思、规划、动作推理）都封装为独立的 MCP Server。LLM 在每个游戏步中：
- 从游戏环境 MCP Server 获取观察（游戏状态）
- 通过 Agent 模块 MCP Server 执行推理链（如 Reflection→Planning→Action）
- 将动作发送回游戏环境
这种设计保证了**跨游戏的一致性**和**模块化可替换性**，新 LLM 或新 Agent 策略可以直接接入。

**2. LLM 能力需求图谱**
作者系统性地定义了 7 种 LLM 能力维度，用 1-3 分量化每款游戏的需求：
- 规则遵循（RF）、逻辑推理（LR）、空间推理（SR）
- 长文本理解（LTU）、长期规划（LP）、错误处理（EH）、随机性处理（OH）
例如：Ace Attorney 强依赖长文本理解（3分）和逻辑推理（3分），而 Street Fighter III 强依赖空间推理（3分）和规则遵循（3分）。

**3. 微调策略**
- 从专家 LLM（GPT-4o, o3-mini）收集超过 1000 个推理序列（τ），按游戏分数排序取 Top 300
- 数据格式固定为「反思→规划→动作」三阶段序列
- 使用 GPT-4o 对 Prompt 做 10 倍数据增强（paraphrasing）
- 纯 SFT，未做 RL fine-tuning

### 关键实验数据

**15 款 LLM 横向对比**（Table 3）：
- Gemini-2.5-pro 在 12 款游戏中拿了 5 个第一
- GPT-4o 在 StarCraft II 取得 100% 胜率（暂停模式）
- 开源 LLaMA-3.2-1B 在 8/12 游戏中零分
- 人类新手在某些游戏（StarCraft II, Slay the Spire）也被 LLM 超越

**实时游戏测试**（Table 8b）：
- StarCraft II 从暂停→实时模式：所有模型掉到 0 分
- 降为简单难度后仅 GPT-4o 保持 100% 胜率
- 平均推理延迟：GPT-4o-mini 19.6s，GPT-4o 27.2s，Gemini-2.5-pro 99.2s

### 局限性
1. **暂停模式的妥协**：大部分评测强制暂停游戏（wait for LLM inference），实时性不足
2. **视觉信息利用不充分**：VLM 在图文混合输入下表现不稳定
3. **微调局限**：当前仅 SFT，缺乏 RL-based 的训练循环（论文明确留作未来工作）
4. **游戏覆盖**：12 款仍偏少，缺乏 FPS、MOBA 等重要类型

### 研究启发
**最有价值的洞察**：Orak 是目前**最全面的游戏 Agent 评测基准**，其核心贡献不在于某个算法创新，而在于：
1. **标准化了游戏 Agent 评测范式**（MCP 接口 + 多维度能力标注）
2. **发现了闭源/开源 LLM 在游戏场景的鸿沟**（8B 以下开源模型在复杂游戏中几乎完全失败）
3. **揭示了对抗场景的独特性**：Street Fighter III 竞技场中 Minitron-8B 击败 GPT-4o，说明 Agent 评测不能只看单机分数
4. **微调跨域泛化的潜力**：游戏微调居然能提升 WebShop 表现，暗示游戏可能是 AGI 训练的优质环境

### 关联知识
- [策略游戏 Agent 评测概览](../strategy_game/_overview.md)
- MCP (Model Context Protocol)
- Agentic RL 多轮训练范式
- Self-Reflection / ReAct / Plan-Act 等 Agent 推理模式
- Minecraft Agent (Voyager, JARVIS-1 等)
- StarCraft II AI（AlphaStar, DI-star 等）
