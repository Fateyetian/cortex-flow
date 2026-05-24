---
id: "286cba284b4ab76a"
title: "The Art of Scaling Reinforcement Learning Compute for LLMs"
authors: "Fnu Devvrit, Lovish Madaan, Rishabh Tiwari, Rachit Bansal, Sai Surya Duvvuri"
arxiv_id: ""
url: ""
published: "2026"
domain: "agentic_rl"
source: "iclr2026_oral"
tags: ['RL scaling', 'LLM', 'RLHF', 'compute efficiency', 'predictive methodology', 'ICLR2026', 'Oral']
quality_score: 8.5
ingested_at: "2026-05-24"
---

# The Art of Scaling Reinforcement Learning Compute for LLMs

> **来源**: 手动投递
> **核心贡献**: 首次系统研究RL训练LLM的扩展规律

## 问题

缺乏预测RL计算扩展的方法论，无法系统评估算法改进对扩展的影响。

## 方法

通过400,000 GPU小时实验，拟合S形计算-性能曲线，分析设计选择对渐近性能和计算效率的影响，提出最佳实践ScaleRL。

## 结果

发现细节主要影响计算效率而非渐近性能，稳定配方可预测扩展，ScaleRL在100,000 GPU小时运行中验证有效。

## 与研究方向的关系

为RLHF/GRPO等算法提供扩展预测框架，指导计算资源分配和算法选择。

---

## 深度分析

### 方法详解

论文提出了一个系统性的框架来分析和预测LLM强化学习训练中的计算扩展行为。通过拟合S形计算-性能曲线，并消融多种常见设计选择（如损失聚合、归一化、课程学习、离策略算法），研究揭示了这些选择主要影响计算效率而非渐近性能。基于这些发现，作者提出了最佳实践配方ScaleRL，并展示了在单个RL运行中成功扩展和预测验证性能的能力。

### 关键实验

研究进行了超过400,000 GPU小时的大规模实验，拟合了RL训练的S形计算-性能曲线，并消融了多种设计选择。在单个RL运行中扩展至100,000 GPU小时，验证了ScaleRL配方的有效性。

### 局限性

论文主要关注计算扩展的预测性，但未深入探讨不同算法（如PPO、GRPO）在更广泛任务上的泛化能力。此外，S形曲线拟合可能无法完全捕捉训练过程中的非平稳性。

### 研究启发

强化学习训练的计算扩展遵循可预测的S形曲线，且大多数设计选择仅影响计算效率而非最终性能，这为从小规模实验外推大规模训练提供了科学依据。

## 关联知识

Scaling Laws for RL、Compute-Efficient RL、RLHF Scaling
