---
id: "459f8e80cf7b14aa"
title: "LoongRL: Reinforcement Learning for Advanced Reasoning over Long Contexts"
authors: "Siyuan Wang, Gaokai Zhang, Li Lyna Zhang, Ning Shang, Fan Yang"
arxiv_id: ""
url: ""
published: "2026"
domain: "agentic_rl"
source: "iclr2026_oral"
tags: ['RL', '长上下文推理', '数据合成', '多跳QA', '泛化能力', 'ICLR2026', 'Oral']
quality_score: 8.5
ingested_at: "2026-05-24"
---

# LoongRL: Reinforcement Learning for Advanced Reasoning over Long Contexts

> **来源**: 手动投递
> **核心贡献**: 提出KeyChain数据合成方法，实现长上下文推理的RL训练

## 问题

长上下文推理中缺乏高难度RL训练数据，且现有RL方法主要针对短上下文。

## 方法

提出KeyChain方法，通过插入UUID链将短多跳QA转化为长上下文任务；使用RL训练模型，诱导出规划-检索-推理-复核的推理模式。

## 结果

在Qwen2.5-7B和14B上，长上下文多跳QA准确率分别提升23.5%和21.1%；LoongRL-14B达到74.2分，与o3-mini和DeepSeek-R1相当。

## 与研究方向的关系

展示了RL在长上下文推理中的有效性，为agentic RL中复杂推理和工具使用提供了数据合成和训练范式。

---

## 深度分析

### 方法详解

LoongRL的核心是KeyChain数据合成方法，通过将短上下文多跳QA问题嵌入UUID链，并混入大量干扰文档，生成高难度长上下文推理任务。模型需逐步追踪UUID链、识别真实问题、检索相关事实并推理回答。RL训练后模型涌现出计划-检索-推理-复核的推理模式，且泛化到远超训练长度的任务。

### 关键实验

在Qwen2.5-7B和14B上训练16K长度，测试128K长度任务，多跳QA准确率分别提升23.5%和21.1%绝对增益。LoongRL-14B得分74.2，接近o3-mini(74.5)和DeepSeek-R1(74.9)，并通过所有128K needle-in-a-haystack测试。

### 局限性

KeyChain数据仅覆盖多跳QA类型，未验证其他长上下文推理任务（如长文档摘要、代码理解）的泛化性；RL训练依赖合成数据，真实场景噪声可能影响性能。

### 研究启发

通过合成高难度长上下文推理数据并配合RL训练，可以激发模型在长上下文场景中涌现出类似短上下文推理的'顿悟'时刻，且泛化能力远超训练长度，为长上下文推理提供了低成本高效方案。

## 关联知识

Reinforcement Learning for LLM、Long Context Reasoning、Data Synthesis for Reasoning
