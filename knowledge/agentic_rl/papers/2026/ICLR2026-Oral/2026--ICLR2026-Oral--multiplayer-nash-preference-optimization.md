---
id: "3890768f6c294513"
title: "Multiplayer Nash Preference Optimization"
authors: "Fang Wu, Xu Huang, Weihao Xuan, Zhiwei Zhang, Yijia Xiao"
arxiv_id: ""
url: ""
published: "2026"
domain: "agentic_rl"
source: "iclr2026_oral"
tags: ['RLHF', 'Nash博弈', '多人偏好对齐', 'LLM对齐', 'MNPO', 'ICLR2026', 'Oral']
quality_score: 8.0
ingested_at: "2026-05-24"
---

# Multiplayer Nash Preference Optimization

> **来源**: 手动投递
> **核心贡献**: 将NLHF扩展到多人博弈，提升偏好对齐质量

## 问题

现有RLHF方法基于Bradley-Terry假设，无法处理非传递性和异质性偏好；NLHF局限于两人博弈，存在单对手偏差。

## 方法

提出MNPO框架，将对齐建模为n人博弈，每个策略与对手群体竞争并受参考模型正则化，继承两人方法的均衡保证并扩展至多人动态。

## 结果

在指令遵循基准上，MNPO一致优于INPO、ONPO等NLHF基线，在异质标注者和混合策略评估下对齐质量更高。

## 与研究方向的关系

为agentic RL中的偏好建模提供了更通用的博弈论框架，支持多智能体场景下的自主决策对齐。

---

## 深度分析

### 方法详解

MNPO将偏好对齐建模为n人博弈，每个策略与多个对手竞争，同时通过KL散度正则化向参考模型靠拢。它扩展了NLHF的两玩家设定，采用纳什均衡作为解概念，并通过迭代策略更新算法求解。关键设计包括使用混合对手分布和对称化损失函数，以处理非传递性和异质性偏好。

### 关键实验

在指令遵循基准上评估，对比INPO、ONPO、EGPO等基线。使用异构标注者条件和混合策略评估场景，MNPO在AlpacaEval和MT-Bench等指标上持续优于基线。

### 局限性

未讨论大规模模型训练的计算开销，以及n人博弈中对手数量选择对性能的影响。

### 研究启发

将偏好对齐从两玩家博弈扩展到多玩家博弈，更真实地模拟了现实世界中多样化的偏好结构，为处理非传递性偏好提供了新思路。

## 关联知识

纳什均衡、多智能体强化学习、偏好对齐
