---
id: "a406c78d1535620b"
title: "In-the-Flow Agentic System Optimization for Effective Planning and Tool Use"
authors: "Zhuofeng Li, Haoxiang Zhang, Seungju Han, Sheng Liu, Jianwen Xie"
arxiv_id: ""
url: ""
published: "2026"
domain: "agentic_rl"
source: "iclr2026_oral"
tags: ['agentic系统', '在线强化学习', 'GRPO', '工具使用', '多步推理', 'ICLR2026', 'Oral']
quality_score: 9.0
ingested_at: "2026-05-24"
---

# In-the-Flow Agentic System Optimization for Effective Planning and Tool Use

> **来源**: 手动投递
> **核心贡献**: 提出在线优化多模块agentic系统的新范式

## 问题

现有工具增强LLM方法在长程任务和多样化工具场景下扩展性差，且agentic系统缺乏在线训练。

## 方法

提出AgentFlow框架，包含规划器、执行器、验证器、生成器四个模块，通过演化记忆协调；提出Flow-GRPO算法，将多轮优化转化为单步策略更新，利用轨迹级奖励进行信用分配。

## 结果

在10个基准上，7B模型平均准确率提升14.9%（搜索）、14.0%（agentic）、14.5%（数学）、4.1%（科学），超越GPT-4o。

## 与研究方向的关系

为agentic RL提供了在线优化多模块系统的有效方法，推动了LLM自主决策的实用化。

---

## 深度分析

### 方法详解

AgentFlow提出了一种可训练的在线优化智能体框架，包含规划器、执行器、验证器和生成器四个模块，通过演化记忆协调。核心创新是Flow-GRPO算法，将长程稀疏奖励的多轮信用分配转化为一系列单轮策略更新，通过广播轨迹级结果对齐局部决策与全局成功，并使用组归一化优势稳定学习。

### 关键实验

在10个基准上评估，使用7B规模骨干网络，AgentFlow在搜索、智能体、数学和科学任务上分别平均提升14.9%、14.0%、14.5%和4.1%，甚至超越GPT-4o等更大模型。

### 局限性

论文未讨论在更复杂或开放域环境中的泛化能力，且在线优化可能面临环境交互成本高的问题。

### 研究启发

将多轮优化分解为单轮更新并广播轨迹级奖励，有效解决了长程稀疏奖励下的信用分配问题，为智能体系统在线训练提供了新范式。

## 关联知识

在线策略优化、信用分配、模块化智能体
