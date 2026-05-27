"""
论文评分 + 结构化分析
- 所有论文：方案A（问题/方法/结果/关系）
- score >= 8.0：额外触发方案B深度分析（方法细节/实验/局限性/启发）
"""
import json
from openai import OpenAI
from config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL, RESEARCH_DOMAINS

_client = None

def _get_client():
    global _client
    if _client is None:
        _client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_BASE_URL)
    return _client


def score_paper(title: str, abstract: str, domain: str) -> dict:
    """
    返回 {score, contribution, tags, reason, analysis_a, analysis_b, qualified}
    analysis_a: 始终有，方案A快速卡片
    analysis_b: 仅 score >= 8.0 时填充，方案B深度分析
    """
    domain_desc = RESEARCH_DOMAINS.get(domain, {}).get("description", "")
    min_score = RESEARCH_DOMAINS.get(domain, {}).get("min_score", 6.0)

    prompt = f"""评估以下论文对研究领域「{domain_desc}」的价值，返回纯 JSON。

标题：{title}
摘要：{abstract[:2000]}

{{
  "score": 0.0,
  "title_zh": "论文中文译名（准确翻译，≤40字）",
  "contribution": "核心贡献一句话（中文，≤30字）",
  "tags": ["标签1", "标签2", "标签3"],
  "reason": "评分理由（≤30字）",
  "problem": "这篇论文解决什么问题？（1-2句，中文）",
  "method": "核心方法/架构是什么？（2-3句，中文）",
  "result": "关键实验结论/指标？（1-2句，中文）",
  "relevance": "对{domain}研究方向有什么具体价值？（1句，中文）"
}}

评分标准（0-10）：
9-10：顶会顶刊，方法极度新颖，与领域高度契合
7-8：高质量，强相关，有实质贡献
5-6：一般质量，有参考价值
3-4：相关性弱或贡献有限
0-2：几乎无关或质量极低"""

    try:
        resp = _get_client().chat.completions.create(
            model=DEEPSEEK_MODEL,
            temperature=0.1,
            response_format={"type": "json_object"},
            messages=[{"role": "user", "content": prompt}],
        )
        raw = json.loads(resp.choices[0].message.content)
    except Exception:
        return {
            "score": 5.0, "title_zh": "", "contribution": "", "tags": [], "reason": "",
            "analysis_a": {}, "analysis_b": None, "qualified": False,
        }

    score = float(raw.get("score", 5.0))
    analysis_a = {
        "problem":   raw.get("problem", ""),
        "method":    raw.get("method", ""),
        "result":    raw.get("result", ""),
        "relevance": raw.get("relevance", ""),
    }

    analysis_b = None
    if score >= 8.0:
        analysis_b = _deep_analysis(title, abstract, domain_desc)

    return {
        "score":       score,
        "title_zh":    raw.get("title_zh", ""),
        "contribution": raw.get("contribution", ""),
        "tags":        raw.get("tags", []),
        "reason":      raw.get("reason", ""),
        "analysis_a":  analysis_a,
        "analysis_b":  analysis_b,
        "qualified":   score >= min_score,
    }


def _deep_analysis(title: str, abstract: str, domain_desc: str) -> dict:
    """方案B：score>=8 触发的深度分析"""
    prompt = f"""对以下论文进行深度分析，返回纯 JSON。

标题：{title}
摘要：{abstract[:2000]}
研究领域：{domain_desc}

{{
  "method_detail": "核心方法详细描述，含关键设计思路（3-5句，中文）",
  "key_experiments": "关键实验设置与核心数据（2-3句，中文）",
  "limitations": "主要局限性或未解决的问题（1-2句，中文）",
  "insight": "对当前研究最有启发的一点是什么？（1-2句，中文）",
  "related_concepts": ["可能相关的概念/论文关键词1", "关键词2", "关键词3"]
}}"""

    try:
        resp = _get_client().chat.completions.create(
            model=DEEPSEEK_MODEL,
            temperature=0.2,
            response_format={"type": "json_object"},
            messages=[{"role": "user", "content": prompt}],
        )
        raw = json.loads(resp.choices[0].message.content)
        return {
            "method_detail":    raw.get("method_detail", ""),
            "key_experiments":  raw.get("key_experiments", ""),
            "limitations":      raw.get("limitations", ""),
            "insight":          raw.get("insight", ""),
            "related_concepts": raw.get("related_concepts", []),
        }
    except Exception:
        return None


def template_context(meta: dict, score_result: dict | None = None) -> dict:
    """将 scorer 输出 + meta 映射为模板占位符变量表"""
    sr = score_result or {}
    a = sr.get("analysis_a") or {}
    b = sr.get("analysis_b") or {}
    return {
        "TITLE":            meta.get("title", ""),
        "TITLE_ZH":         meta.get("title_zh", sr.get("title_zh", "")),
        "AUTHORS":          meta.get("authors", ""),
        "DATE":             meta.get("published", meta.get("ingested_at", "")),
        "VENUE":            meta.get("source", meta.get("venue", "")),
        "ARXIV_ID":         meta.get("arxiv_id", ""),
        "URL":              meta.get("url", ""),
        "CONTRIBUTION":     sr.get("contribution", ""),
        "PROBLEM":          a.get("problem", ""),
        "METHOD":           a.get("method", ""),
        "RESULT":           a.get("result", ""),
        "RELEVANCE":        a.get("relevance", ""),
        "METHOD_DETAIL":    b.get("method_detail", "") if b else "",
        "KEY_EXPERIMENTS":  b.get("key_experiments", "") if b else "",
        "LIMITATIONS":      b.get("limitations", "") if b else "",
        "INSIGHT":          b.get("insight", "") if b else "",
        "RELATED_CONCEPTS": "、".join(b.get("related_concepts", [])) if b else "",
        "TAGS":             ", ".join(sr.get("tags", []) + meta.get("tags", [])),
        "SCORE":            str(sr.get("score", meta.get("quality_score", 5.0))),
    }
