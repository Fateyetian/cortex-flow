from __future__ import annotations

import json
from typing import Optional

from openai import OpenAI

from src.config import settings
from src.models import FragmentType

_SYSTEM = """你是一个内容分类助手。根据输入的内容，返回以下 JSON（不要包含其他文字）：
{
  "type": "xhs|mp|paper|text|link",
  "domain": "agentic_rl|world_model|strategy_game_benchmark|other|null",
  "tags": ["标签1", "标签2"],
  "language": "zh|en",
  "quality_score": 0.0到10.0之间的浮点数,
  "title": "内容标题（简短）"
}

type 说明：
- xhs: 小红书内容
- mp: 微信公众号文章
- paper: 学术论文
- text: 纯文字想法/笔记
- link: 其他网页链接

domain 说明（研究领域）：
- agentic_rl: Agentic RL / RLHF / LLM Agent / 强化学习
- world_model: 世界模型 / 潜空间动态 / 视频预测
- strategy_game_benchmark: 策略游戏 / AI benchmark / 游戏评估
- other: 其他领域
- null: 无法判断"""


def classify(content: str, url: Optional[str] = None) -> dict:
    client = OpenAI(
        api_key=settings.DEEPSEEK_API_KEY,
        base_url=settings.DEEPSEEK_BASE_URL,
    )
    prompt = content[:2000]
    if url:
        prompt = f"URL: {url}\n\n{prompt}"

    resp = client.chat.completions.create(
        model=settings.DEEPSEEK_MODEL,
        messages=[
            {"role": "system", "content": _SYSTEM},
            {"role": "user", "content": prompt},
        ],
        temperature=0.1,
        response_format={"type": "json_object"},
    )
    raw = resp.choices[0].message.content or "{}"
    result = json.loads(raw)

    return {
        "type": FragmentType(result.get("type", "text")),
        "domain": result.get("domain") if result.get("domain") not in (None, "null", "other") else None,
        "tags": result.get("tags", []),
        "language": result.get("language", "zh"),
        "quality_score": float(result.get("quality_score", 5.0)),
        "title": result.get("title", "未命名"),
    }
