"""
research-brain 配置
从 CowAgent config.json 读取 API key，统一管理研究域定义和路径。
"""
import json
import os
from pathlib import Path

# 路径
COWAGENT_ROOT = Path("/root/CowAgent")
WORKSPACE_ROOT = Path("/root/cow")
KNOWLEDGE_BASE = WORKSPACE_ROOT / "knowledge"
TMP_DIR = WORKSPACE_ROOT / "tmp"
DEDUP_DB = TMP_DIR / "dedup.db"
FILTERED_LOG = TMP_DIR / "filtered_log.md"

TMP_DIR.mkdir(parents=True, exist_ok=True)

# 从 CowAgent config.json 读取 DeepSeek API key
def _load_cowagent_config() -> dict:
    cfg_path = COWAGENT_ROOT / "config.json"
    if cfg_path.exists():
        with open(cfg_path, encoding="utf-8") as f:
            import re
            # 只去掉独立的行注释（//后无冒号斜杠），保留 URL 中的 ://
            text = re.sub(r'(?<!:)//[^\n]*', '', f.read())
            return json.loads(text)
    return {}

_cfg = _load_cowagent_config()
DEEPSEEK_API_KEY = _cfg.get("deepseek_api_key", "") or os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = _cfg.get("deepseek_api_base", "https://api.deepseek.com/v1")
DEEPSEEK_MODEL = "deepseek-chat"

# 研究域定义
RESEARCH_DOMAINS = {
    "agentic_rl": {
        "name": "Agentic RL 算法",
        "description": "用强化学习训练 LLM 实现自主决策，涵盖 RLHF/RLAIF/GRPO/PPO 等算法、奖励建模、多步推理、工具使用。",
        "keywords": [
            "reinforcement learning from human feedback", "RLHF", "RLAIF", "GRPO", "PPO",
            "RLVR", "reward model", "process reward model", "agentic AI", "LLM agent",
            "multi-step reasoning", "constitutional AI", "SWE-bench", "tool use",
            "test-time compute", "long-chain reasoning",
        ],
        "min_score": 6.0,
    },
    "world_model": {
        "name": "世界模型（AGI 架构）",
        "description": "构建能在潜空间模拟环境动态的模型，涵盖视频预测、JEPA、DreamerV3、因果推理、AGI 架构。",
        "keywords": [
            "world model", "latent space dynamics", "RSSM", "dreamer", "JEPA",
            "video prediction", "video generation", "diffusion world model",
            "predictive coding", "model-based RL", "causal reasoning",
            "reactive world model", "universal world model",
        ],
        "min_score": 6.0,
    },
    "strategy_game": {
        "name": "策略游戏 Benchmark",
        "description": "在策略游戏中评测 AI Agent 能力，涵盖 RTS/棋类/卡牌游戏、零样本泛化、多智能体博弈、Benchmark 设计。",
        "keywords": [
            "strategy game", "game AI", "benchmark", "zero-shot transfer",
            "multi-agent", "self-play", "StarCraft", "NetHack", "Minecraft",
            "LLM game agent", "game world model", "NPC strategy",
            "population-based training", "game benchmark",
        ],
        "min_score": 6.0,
    },
}

# Trending 追踪配置（热点发现轨）
TRENDING_CONFIG = {
    "arxiv_categories": ["cs.AI", "cs.LG", "cs.CL"],
    "min_score": 7.0,
    "max_results": 50,
}

# 模板目录
TEMPLATES_DIR = Path(__file__).parent.parent / "templates"

# 内容类型注册表（模板 → raw子目录 → 文件命名规则）
CONTENT_TYPES = {
    "paper": {
        "label": "精读论文",
        "raw_subdir": "papers",
        "template": "deep_read",
        "filename_pattern": "YYYY-MM-DD--Venue--Title",
        "frontmatter_fields": ["id", "title", "authors", "arxiv_id", "url", "published",
                               "domain", "source", "tags", "quality_score", "ingested_at"],
    },
    "paper_skim": {
        "label": "略读论文",
        "raw_subdir": "papers",
        "template": "skim",
        "filename_pattern": "YYYY-MM-DD--Venue--Title",
        "frontmatter_fields": ["id", "title", "authors", "arxiv_id", "url", "published",
                               "domain", "source", "tags", "quality_score", "ingested_at"],
    },
    "article": {
        "label": "文章分析",
        "raw_subdir": "articles",
        "template": "article_analysis",
        "filename_pattern": "YYYY-MM-DD--Title",
        "frontmatter_fields": ["id", "title", "url", "published", "domain", "source", "tags", "ingested_at"],
    },
    "note": {
        "label": "学习笔记",
        "raw_subdir": "notes",
        "template": "learning_notes",
        "filename_pattern": "YYYY-MM-DD--Title",
        "frontmatter_fields": ["id", "title", "created", "domain", "tags", "status"],
    },
    "experiment": {
        "label": "实验报告",
        "raw_subdir": "notes",
        "template": "experiment_report",
        "filename_pattern": "YYYY-MM-DD--Title",
        "frontmatter_fields": ["id", "title", "created", "domain", "tags", "status"],
    },
    "knowledge_card": {
        "label": "知识卡片",
        "raw_subdir": "notes",
        "template": "knowledge_card",
        "filename_pattern": "YYYY-MM-DD--Title",
        "frontmatter_fields": ["id", "title", "domain", "tags"],
    },
    "draft": {
        "label": "空白草稿",
        "raw_subdir": "notes",
        "template": None,
        "filename_pattern": "YYYY-MM-DD--Title",
        "frontmatter_fields": ["id", "title", "created", "domain", "tags", "status"],
    },
}

DEEP_READ_SCORE_THRESHOLD = 8.0

# HuggingFace 热榜配置
HF_CONFIG = {
    "min_upvotes": 20,
    "url": "https://huggingface.co/papers",
}
