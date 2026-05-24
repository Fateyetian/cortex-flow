---
id: "6c0a0e1cc346"
title: "Learning, Fast and Slow: Towards LLMs That Adapt Continually"
authors: "Rishabh Tiwari, Kusha Sareen, Lakshya A Agrawal, Joseph E. Gonzalez, Matei Zaharia, Kurt Keutzer, Inderjit S Dhillon, Rishabh Agarwal, Devvrit Khatri"
arxiv_id: "2605.12484"
url: "https://arxiv.org/abs/2605.12484"
published: "2026-05-12"
domain: "agentic_rl"
source: "wechat"
tags: ["continual-learning", "catastrophic-forgetting", "fast-slow-learning", "prompt-optimization", "RL", "KL-divergence", "plasticity"]
quality_score: 9.0
ingested_at: "2026-05-24"
---

# Learning, Fast and Slow: Towards LLMs That Adapt Continually

> Source: [arxiv.org/abs/2605.12484](https://arxiv.org/abs/2605.12484)
> Blog: [rishabhtiwari.ai/projects/fst](https://rishabhtiwari.ai/projects/fst/)
> Code: [rishabhtiwari.ai/projects/fst/code](https://rishabhtiwari.ai/projects/fst/code/)

**机构**：UC Berkeley, MILA
**提交日期**：2026-05-12 (v2: 2026-05-14)，29页，14图

---

## 📌 快速卡片（方案A）

### 问题
大语言模型（LLM）通过参数更新（如 RL）进行下游任务适配时，会**将任务特定信息吸收进参数中**，导致：
1. **灾难性遗忘（Catastrophic Forgetting）**：在新任务上训练后忘记通用能力
2. **可塑性丧失（Loss of Plasticity）**：参数漂移后难以继续适应新任务
而上下文学习（in-context learning）虽然快速且廉价，但**性能上限不如参数更新**。两者各有优劣，不应非此即彼。

### 方法
提出 **Fast-Slow Training (FST)** 框架，类比人类 System 1/2 的双时间尺度学习：
- **慢学习（Slow）**：模型参数更新（传统 RL/微调），保持接近基座模型
- **快学习（Fast）**：优化上下文/提示词（Prompt Optimization），从文本反馈中快速吸收任务特定信息
- 快"权重"（上下文）吸收任务特定信息，慢权重（参数）保持通用推理能力

### 结果
- **样本效率提升 3 倍**：FST 比纯 RL（慢学习）在推理任务上样本效率高 3 倍
- **更高性能上限**：一致达到更高的性能渐近线
- **KL 散度降低 70%**：FST 训练模型与基座 LLM 的 KL 散度降低最多 70%，显著减少灾难性遗忘
- **保持可塑性**：在一项任务训练后，FST 模型比纯参数训练模型更有效地适应后续任务
- **持续学习场景**：任务域动态变化时，FST 持续习得每个新任务，而纯 RL 停滞

---

## 🔬 深度分析（方案B）

### 方法详解
FST 的核心洞察是**不需要在"上下文学习"和"参数学习"之间做排他选择**。人类学习天然存在多个时间尺度（快思考 vs 慢思考），LLM 也理应如此。FST 将模型参数视为"慢权重"（slow weights），将优化后的上下文（prompt）视为"快权重"（fast weights）：

1. **快权重更新**：通过文本反馈（textual feedback）优化 prompt/上下文，快速捕捉任务特定模式。这类似于 Prompt Optimization 的思路，但在 FST 中被形式化为与参数学习并行的快通道
2. **慢权重更新**：模型参数通过 RL 等方式更新，但由于快权重承担了大量任务特定适配工作，慢权重可以保持更接近基座模型（KL 散度降低 70%），从而保护通用推理能力
3. **协同效应**：快速道承担任务特定适配 → 慢通道压力减小 → 参数漂移降低 → 灾难性遗忘减轻 + 可塑性保持

### 关键实验
- 推理任务（reasoning tasks）上对比纯 RL（仅慢学习）vs FST
- 单任务 → 多任务持续学习场景下的性能对比
- KL 散度追踪：量化 FST 训练模型与基座模型的偏离程度
- 可塑性测试：先训任务 A，再测任务 B 的适应速度

### 局限性
- 快权重（prompt 优化）受上下文窗口长度限制
- 论文主要验证推理任务，其他任务类型（如生成、对话）的泛化性待考察
- 快慢双通道的协调机制（何时更新快 vs 慢）可能需要进一步精细化

### 研究启发
**最有价值的洞察**：将"持续学习"从纯参数视角拓展到"参数+上下文"双通道视角。这与近期"prompt 本身也是一种学习"的思潮高度一致。FST 证明：让 prompt 承担任务特定适配，参数保持通用性，是一个简单而高效的灾难性遗忘应对策略。对 RLVR（基于验证奖励的强化学习）和 agentic RL 的多任务训练有直接启发——也许我们不该把所有东西都塞进参数里。

### 关联知识
- 灾难性遗忘（Catastrophic Forgetting）
- System 1 / System 2 思维
- Prompt Optimization / In-Context Learning
- RLVR（基于验证奖励的强化学习）
- KL 正则化训练
- [Post-Training is About States, Not Tokens](07a82d-post-training-is-about-states-not-tokens-a-state.md) — 同样强调状态分布视角
- [GEPA: Reflective Prompt Evolution](2c6d96-gepa-reflective-prompt-evolution-can-outperform-r.md) — Prompt 优化方向的相关工作
