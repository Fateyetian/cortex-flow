---
id: "2c6d9692ce8f5746"
title: "GEPA: Reflective Prompt Evolution Can Outperform Reinforcement Learning"
authors: "Lakshya A Agrawal, Shangyin Tan, Dilara Soylu, Noah Ziems, Rishi Khare"
arxiv_id: ""
url: ""
published: "2026"
domain: "agentic_rl"
source: "iclr2026_oral"
tags: ['提示优化', '自然语言反思', '强化学习替代', 'ICLR2026', 'Oral']
quality_score: 8.0
ingested_at: "2026-05-24"
---

# GEPA: Reflective Prompt Evolution Can Outperform Reinforcement Learning

> **来源**: 手动投递
> **核心贡献**: 提出基于自然语言反思的提示进化方法，优于GRPO

## 问题

强化学习训练LLM需要大量rollout，效率低且可解释性差。

## 方法

提出GEPA，通过自然语言反思从轨迹中学习规则，迭代优化提示，结合Pareto前沿合并经验。

## 结果

在6个任务上平均超越GRPO 6个百分点，最高19pp，且rollout减少35倍。

## 与研究方向的关系

展示了自然语言反思可替代RL策略梯度，为LLM自主决策提供高效可解释的新范式。

---

## 深度分析

### 方法详解

GEPA 是一种基于遗传算法和帕累托最优的提示优化器，通过自然语言反思从试错中学习高层规则。它采样 LLM 的轨迹（如推理、工具调用和输出），用自然语言反思诊断问题、提出并测试提示更新，然后从自身尝试的帕累托前沿中合并互补的教训。该方法将少量轨迹转化为显著的质量提升，无需大量 rollout。

### 关键实验

在六个任务上，GEPA 平均比 GRPO 高 6 个百分点（最高 19pp），同时使用最多 35 倍更少的 rollout。在 AIME-2025 上，GEPA 比领先的提示优化器 MIPROv2 高 12 个百分点。

### 局限性

未讨论 GEPA 在需要大量探索的复杂任务上的扩展性，以及自然语言反思可能引入的偏差或计算开销。

### 研究启发

自然语言反思作为学习信号，比稀疏标量奖励的梯度更丰富，能够用更少的样本实现更好的性能，挑战了 RL 在 LLM 微调中的主导地位。

## 关联知识

提示优化、遗传算法、帕累托最优、自然语言反思、强化学习
