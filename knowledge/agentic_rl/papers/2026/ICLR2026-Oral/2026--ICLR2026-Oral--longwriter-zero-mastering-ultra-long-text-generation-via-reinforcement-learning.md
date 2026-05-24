---
id: "3c9ced0843624db7"
title: "LongWriter-Zero: Mastering Ultra-Long Text Generation via Reinforcement Learning"
authors: "Yuhao Wu, Yushi Bai, Zhiqiang Hu, Roy Ka-Wei Lee, Juanzi Li"
arxiv_id: ""
url: ""
published: "2026"
domain: "agentic_rl"
source: "iclr2026_oral"
tags: ['RL', 'LLM', '超长文本生成', '奖励建模', 'R1-Zero', 'ICLR2026', 'Oral']
quality_score: 8.0
ingested_at: "2026-05-24"
---

# LongWriter-Zero: Mastering Ultra-Long Text Generation via Reinforcement Learning

> **来源**: 手动投递
> **核心贡献**: 用RL从零训练LLM实现超长文本生成

## 问题

解决LLM超长文本生成依赖合成SFT数据、质量差的问题。

## 方法

从基模型开始，使用强化学习（类似R1-Zero）训练，通过奖励模型引导长度控制、写作质量和结构格式。

## 结果

在WritingBench和Arena-Write上超越SFT方法，甚至超过100B+模型。

## 与研究方向的关系

展示了RL在LLM生成任务中的潜力，为agentic RL中的奖励设计和训练范式提供参考。

---

## 深度分析

### 方法详解

LongWriter-Zero 采用强化学习（RL）从头训练基础模型，无需任何标注或合成数据。它使用类似 R1-Zero 的方法，引导模型在写作过程中进行推理以促进规划和修改。通过专门设计的奖励模型，控制生成长度、写作质量和结构格式，从而激励模型生成超长且高质量的文本。

### 关键实验

在 WritingBench 和 Arena-Write 基准上评估，使用 Qwen2.5-32B 作为基础模型进行 RL 训练。结果显示，LongWriter-Zero 在所有指标上超越传统 SFT 方法，甚至超过 DeepSeek R1 和 Qwen3-235B 等更大模型。

### 局限性

RL 训练可能对奖励模型的设计敏感，且超长文本生成的稳定性和多样性仍需进一步验证。此外，计算成本较高。

### 研究启发

通过纯 RL 激励而非监督微调，可以自发涌现超长文本生成能力，表明强化学习在复杂生成任务中具有巨大潜力。

## 关联知识

R1-Zero、强化学习、奖励模型、超长文本生成、无监督学习
