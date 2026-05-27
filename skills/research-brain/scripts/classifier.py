"""
DeepSeek 分类打标：识别领域、类型、标签、质量评分
"""
import json
from typing import Optional
from openai import OpenAI
from config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL, RESEARCH_DOMAINS

_client = None

def _get_client():
    global _client
    if _client is None:
        _client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_BASE_URL)
    return _client


DOMAIN_LIST = "\n".join(
    f"- {k}：{v['description']}" for k, v in RESEARCH_DOMAINS.items()
)

SYSTEM_PROMPT = f"""你是科研内容分类助手。分析输入内容，返回纯 JSON，不含其他文字。

研究领域：
{DOMAIN_LIST}
- other：不属于以上三个领域

返回格式：
{{
  "type": "paper|link|text|xhs|mp",
  "domain": "agentic_rl|world_model|strategy_game|other",
  "title": "英文原标题（若有）",
  "title_zh": "中文译名（准确翻译，≤40字）",
  "authors": "作者列表（若能识别）",
  "arxiv_id": "arxiv ID（若有，如2405.12345）",
  "published": "发布日期（若有，YYYY-MM-DD）",
  "abstract": "核心摘要（100字以内）",
  "contribution": "核心贡献一句话",
  "tags": ["标签1", "标签2"],
  "language": "zh|en",
  "quality_score": 0.0
}}

quality_score 评分标准（0-10）：
- 10：顶会顶刊论文，方法新颖，高度相关
- 7-9：高质量论文/文章，与研究域强相关
- 5-6：一般质量，有参考价值
- 3-4：质量较低或相关性弱
- 0-2：几乎无参考价值
"""


def classify(content: str, url: Optional[str] = None) -> dict:
    text = content[:3000]
    if url:
        text = f"URL: {url}\n\n{text}"

    try:
        resp = _get_client().chat.completions.create(
            model=DEEPSEEK_MODEL,
            temperature=0.1,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": text},
            ],
        )
        raw = json.loads(resp.choices[0].message.content)
    except Exception as e:
        return {
            "type": "text", "domain": None, "title": content[:40],
            "authors": "", "arxiv_id": "", "published": "",
            "abstract": "", "contribution": "",
            "tags": [], "language": "zh", "quality_score": 5.0,
        }

    domain = raw.get("domain", "other")
    if domain not in RESEARCH_DOMAINS:
        domain = None

    return {
        "type": raw.get("type", "text"),
        "domain": domain,
        "title": raw.get("title", content[:40]) or content[:40],
        "title_zh": raw.get("title_zh", ""),
        "authors": raw.get("authors", ""),
        "arxiv_id": raw.get("arxiv_id", ""),
        "published": raw.get("published", ""),
        "abstract": raw.get("abstract", ""),
        "contribution": raw.get("contribution", ""),
        "tags": raw.get("tags", []),
        "language": raw.get("language", "zh"),
        "quality_score": float(raw.get("quality_score", 5.0)),
    }
