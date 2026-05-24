---
id: "0993841302528044"
title: "SafeDPO: A Simple Approach to Direct Preference Optimization with Enhanced Safety"
authors: "Geon-Hyeong Kim, Yu Jin Kim, Byoungjip Kim, Honglak Lee, Kyunghoon Bae"
arxiv_id: ""
url: ""
published: "2026"
domain: "agentic_rl"
source: "iclr2026_oral"
tags: ['RLHF', '安全对齐', '直接偏好优化', 'ICLR2026', 'Oral']
quality_score: 8.0
ingested_at: "2026-05-24"
---

# SafeDPO: A Simple Approach to Direct Preference Optimization with Enhanced Safety

> **来源**: 手动投递
> **核心贡献**: 提出轻量级安全对齐方法SafeDPO，无需额外模型

## 问题

解决RLHF中安全约束与帮助性平衡的复杂性问题

## 方法

推导安全约束下的最优策略闭式解，转化为可直接优化的目标，仅需偏好数据和安全标签

## 结果

在PKU-SafeRLHF-30K上显著提升安全性，保持帮助性，可扩展至13B模型

## 与研究方向的关系

为agentic RL中的安全决策提供轻量级对齐方法，可直接用于工具使用等场景

---

## 深度分析

### 方法详解

SafeDPO 从带安全约束的偏好优化目标出发，推导出闭式最优策略，并转化为等价的、可直接优化的目标函数。该方法仅需在原始 DPO 损失中添加一个超参数 λ 来调整安全偏好数据的权重，无需奖励模型、成本模型或在线采样，仅依赖偏好数据和安全标签。关键设计在于理论保证下保持最优解，同时实现轻量级修改。

### 关键实验

在 PKU-SafeRLHF-30K 基准上评估，使用 Llama2-7B 和 Llama2-13B 模型。实验显示 SafeDPO 在保持有用性的同时显著提升安全性，消融研究验证了超参数 λ 可灵活调节安全-有用性权衡，且方法可扩展至 13B 参数。

### 局限性

方法依赖安全标签的准确性，未探索无安全标签场景；实验仅在单一基准上验证，泛化性需进一步测试。

### 研究启发

通过理论推导将安全约束偏好优化简化为单超参数修改，证明了简单理论驱动方法可媲美复杂多阶段安全对齐方法，为实际部署提供轻量级方案。

## 关联知识

Direct Preference Optimization (DPO)、Safety Alignment、Constrained RLHF
