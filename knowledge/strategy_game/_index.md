---
title: "策略游戏 Benchmark"
domain: "strategy_game"
updated_at: "2026-05-24"
---

# 策略游戏 Agent 评测（Benchmark）

> 研究在策略游戏（RTS、卡牌、棋类、多人博弈）中评测 AI Agent 能力的基准体系，关注评测设计、泛化性、与人类对比。

## 研究边界

- **核心问题**：如何设计公平、可复现、有区分度的游戏 AI 评测体系
- **关键挑战**：零样本泛化、跨游戏迁移、与人类行为的对齐评估
- **与世界模型的交叉**：游戏环境可作为世界模型训练/评测的沙盒
- **与 Agentic RL 的交叉**：游戏 Benchmark 是 Agentic RL 的重要评测场

## 核心关键词

**游戏类型**：RTS, MOBA, card game, board game, open-world game  
**评测维度**：zero-shot transfer, strategy generalization, human-level performance  
**相关技术**：MCP, agentic workflow, self-reflection, planning, arena evaluation

## 论文列表

1. [Orak: A Foundational Benchmark for Training and Evaluating LLM Agents on Diverse Video Games](papers/151b74-orak-a-foundational-benchmark-for-training-and-eva.md) — KRAFTON×NVIDIA, ICLR 2026, 12款游戏×6大类型的LLM Agent评测基准
