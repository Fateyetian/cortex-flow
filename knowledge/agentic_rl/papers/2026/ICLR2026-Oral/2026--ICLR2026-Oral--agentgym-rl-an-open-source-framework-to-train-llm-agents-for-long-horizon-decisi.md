---
id: "2f698245313b4744"
title: "AgentGym-RL: An Open-Source Framework to Train LLM Agents for Long-Horizon Decision Making via Multi-Turn RL"
authors: "Zhiheng Xi, Jixuan Huang, Chenyang Liao, Baodai Huang, Jiaqi Liu"
arxiv_id: ""
url: ""
published: "2026"
domain: "agentic_rl"
source: "iclr2026_oral"
tags: ['RLHF', 'PPO', '多步推理', '工具使用', '开源框架', 'ICLR2026', 'Oral']
quality_score: 9.0
ingested_at: "2026-05-24"
---

# AgentGym-RL: An Open-Source Framework to Train LLM Agents for Long-Horizon Decision Making via Multi-Turn RL

> **来源**: 手动投递
> **核心贡献**: 首个统一开源RL框架训练LLM智能体多轮决策

## 问题

缺乏统一开源框架训练LLM智能体在多样真实环境中进行多轮决策。

## 方法

提出AgentGym-RL模块化框架，支持主流RL算法；提出ScalingInter-RL分阶段训练方法，从短程交互逐步扩展到长程交互。

## 结果

在27个任务上达到或超越OpenAI o3和Gemini-2.5-Pro性能。

## 与研究方向的关系

提供可直接使用的开源框架和训练方法，推动RL训练LLM智能体在长程决策任务中的实际应用。

---

## 深度分析

### 方法详解

AgentGym-RL是一个模块化、解耦的框架，支持多种强化学习算法（如PPO、GRPO）和多样化环境。核心创新是ScalingInter-RL，一种分阶段训练方法：先通过短程交互建立基础策略，再逐步扩展交互长度以实现稳定长程强化学习训练。该方法避免了直接长程训练的不稳定性，鼓励智能体进行更深层的环境探索。

### 关键实验

在27个跨环境任务上评估，包括WebShop、ALFWorld等。训练后的智能体性能与OpenAI o3和Gemini-2.5-Pro相当甚至更优。

### 局限性

未明确讨论ScalingInter-RL在不同环境下的超参数敏感性，以及长程训练的计算成本。

### 研究启发

分阶段扩展交互长度（从短到长）是稳定训练长程决策智能体的有效策略，而非依赖内部推理增强。

## 关联知识

Reinforcement Learning from Human Feedback (RLHF)、Group Relative Policy Optimization (GRPO)、Multi-turn Decision Making
