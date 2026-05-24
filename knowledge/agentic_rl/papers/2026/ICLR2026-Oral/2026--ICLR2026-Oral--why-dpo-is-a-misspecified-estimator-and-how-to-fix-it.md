---
id: "0ff8f18e3045a675"
title: "Why DPO is a Misspecified Estimator and How to Fix It"
authors: "Aditya Gopalan, Sayak Ray Chowdhury, Debangshu Banerjee"
arxiv_id: ""
url: ""
published: "2026"
domain: "agentic_rl"
source: "iclr2026_oral"
tags: ['DPO', 'RLHF', '偏好优化', '奖励建模', 'LLM对齐', 'ICLR2026', 'Oral']
quality_score: 8.0
ingested_at: "2026-05-24"
---

# Why DPO is a Misspecified Estimator and How to Fix It

> **来源**: 手动投递
> **核心贡献**: 指出DPO的误设定问题并提出AuxDPO修复

## 问题

DPO在真实奖励函数无法被策略类实现时存在误设定，导致偏好反转、奖励下降等问题。

## 方法

通过理论分析揭示DPO的误设定本质，提出AuxDPO，在DPO损失中引入辅助变量以逼近RLHF的自然梯度解。

## 结果

在玩具bandit和LLM对齐任务上，AuxDPO优于DPO，缓解了误设定问题。

## 与研究方向的关系

为RLHF/DPO类算法提供理论修正，提升LLM自主决策中的奖励建模准确性。

---

## 深度分析

### 方法详解

本文提出AuxDPO，通过在DPO损失函数中引入辅助变量来缓解DPO的模型误设问题。核心思想是当真实奖励函数无法被策略类参数化时，DPO的估计会产生偏差，而AuxDPO通过添加额外变量使得优化过程更接近两阶段RLHF的自然梯度步骤，从而修正偏好顺序反转和奖励下降等失败模式。

### 关键实验

在模拟的bandit设置中，AuxDPO相比DPO显著减少了偏好顺序反转和策略奖励下降。在LLM对齐任务（如摘要生成）中，AuxDPO在奖励和人类偏好指标上均优于DPO，验证了其缓解模型误设的有效性。

### 局限性

AuxDPO引入了额外的超参数（辅助变量维度），需要调优；理论分析主要针对线性策略类，对非线性策略的泛化性未充分验证。

### 研究启发

DPO的模型误设问题源于其隐含假设真实奖励函数可被策略类参数化，而AuxDPO通过辅助变量弥补了这一缺陷，揭示了DPO与RLHF之间的几何关系。

## 关联知识

Direct Preference Optimization、Reinforcement Learning from Human Feedback、Natural Gradient、Model Misspecification、Auxiliary Variables
