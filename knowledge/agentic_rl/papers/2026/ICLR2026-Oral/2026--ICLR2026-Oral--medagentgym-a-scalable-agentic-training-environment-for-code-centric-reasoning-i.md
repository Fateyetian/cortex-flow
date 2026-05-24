---
id: "2368b0819eaba001"
title: "MedAgentGym: A Scalable Agentic Training Environment for Code-Centric Reasoning in Biomedical Data Science"
authors: "Ran Xu, Yuchen Zhuang, Yishan Zhong, Yue Yu, Zifeng Wang"
arxiv_id: ""
url: ""
published: "2026"
domain: "agentic_rl"
source: "iclr2026_oral"
tags: ['RLHF', 'PPO', '奖励建模', '多步推理', '工具使用', 'ICLR2026', 'Oral']
quality_score: 8.5
ingested_at: "2026-05-24"
---

# MedAgentGym: A Scalable Agentic Training Environment for Code-Centric Reasoning in Biomedical Data Science

> **来源**: 手动投递
> **核心贡献**: 构建可扩展的agent训练环境，提升LLM生物医学代码推理能力

## 问题

现有LLM在生物医学数据科学中的代码推理能力不足，缺乏可扩展的训练环境。

## 方法

构建包含72k任务实例的沙盒环境，支持多线程轨迹采样，结合离线与在线强化学习（如PPO）训练agent。

## 结果

Med-Copilot通过离线RL提升43.02%，在线RL提升45.28%，性能接近gpt-4o。

## 与研究方向的关系

提供了可扩展的RL训练平台，验证了PPO等算法在agent训练中的有效性。

---

## 深度分析

### 方法详解

MedAgentGym 构建了包含72,413个任务实例的沙盒环境，覆盖12个真实生物医学场景，每个任务包含详细规范、交互反馈和可验证标注。通过多线程和多轮轨迹采样，支持离线与在线强化学习训练，其中Med-Copilot采用PPO算法进行在线学习，利用环境反馈优化代码生成策略。

### 关键实验

对29个LLM进行基准测试，发现商业模型与开源模型在生物医学数据科学任务上性能差距显著。Med-Copilot通过离线强化学习提升43.02%，在线强化学习提升45.28%，性能接近gpt-4o。

### 局限性

环境依赖预定义任务模板，可能限制泛化性；强化学习训练的计算成本较高，且未探索多智能体协作场景。

### 研究启发

将强化学习与代码执行环境结合，通过可扩展的轨迹采样和反馈机制，有效提升了LLM在专业领域的自主推理能力，为构建领域专用智能体提供了可复现的范式。

## 关联知识

Reinforcement Learning from Human Feedback (RLHF)、Proximal Policy Optimization (PPO)、Tool-Use Agents
