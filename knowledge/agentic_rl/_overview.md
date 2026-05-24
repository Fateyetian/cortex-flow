---
title: "Agentic RL 算法"
domain: "agentic_rl"
updated_at: "2026-05-23"
---

# Agentic RL 算法

> 研究如何用强化学习训练 LLM 实现自主决策与多步任务执行，涵盖 RL 算法设计、奖励建模、RLHF/RLAIF 范式演变。

## 研究边界

- **核心问题**：如何让 LLM 通过 RL 在复杂、长程任务中做出可靠的自主决策
- **关键挑战**：稀疏奖励、信用分配、训练稳定性、泛化能力
- **与世界模型的交叉**：Model-based RL 中世界模型用于规划和想象

## 核心关键词

**算法**：RLHF, RLAIF, GRPO, PPO, DPO, REINFORCE, RLVR, Constitutional AI  
**范式**：reward model, process reward model (PRM), outcome reward model (ORM)  
**任务**：SWE-bench, tool use, multi-step reasoning, agentic AI, LLM agent  
**前沿**：long-chain reasoning, test-time compute, self-play RL

## 重要研究机构

- OpenAI（InstructGPT, o1, o3）
- DeepMind（Gemini, AlphaCode）
- Anthropic（Constitutional AI, Claude）
- 清华 KEG、北大、上交等国内团队

## 代表性论文

*(随知识库积累持续填入)*

## 关联领域

- [世界模型](../world_model/_overview.md) — Model-based Agentic RL 需要世界模型做规划
- [策略游戏 Benchmark](../strategy_game/_overview.md) — 部分 Benchmark 评测 Agentic RL 能力
