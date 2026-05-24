---
title: "策略游戏 Agent 评测（Benchmark）"
domain: "strategy_game"
updated_at: "2026-05-23"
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
**基准**：NetHack, Minecraft, Diplomacy, StarCraft II, Hanabi  
**方法**：self-play, population-based training, multi-agent benchmark  
**前沿**：LLM-as-game-agent, natural language strategy, reactive NPC

## 重要研究机构

- DeepMind（AlphaStar, AlphaGo, MuZero）
- OpenAI（Dota 2 Five）
- 腾讯 AI Lab（游戏 AI + 世界模型评测）
- Carnegie Mellon、MIT 等（多智能体博弈）

## 代表性论文

*(随知识库积累持续填入)*

## 关联领域

- [世界模型](../world_model/_overview.md) — 游戏世界模型与策略 Agent 的协同
- [Agentic RL](../agentic_rl/_overview.md) — 游戏是 Agentic RL 训练/评测的主要场景
