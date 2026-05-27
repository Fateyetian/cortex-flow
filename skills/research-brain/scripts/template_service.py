"""
模板服务 — 加载、解析、填充 Markdown 模板
模板文件位于 ../templates/ 目录，使用 {{VAR}} 占位符
"""
import re
from datetime import datetime
from pathlib import Path
from config import TEMPLATES_DIR, CONTENT_TYPES, DEEP_READ_SCORE_THRESHOLD


def load_template(template_name: str) -> str | None:
    """读取模板 body（已剥离模板自身的 frontmatter）"""
    path = TEMPLATES_DIR / f"{template_name}.md"
    if not path.exists():
        return None
    raw = path.read_text(encoding="utf-8")
    if raw.startswith("---"):
        parts = raw.split("---", 2)
        if len(parts) >= 3:
            return parts[2].lstrip("\n")
    return raw


def list_templates() -> list[dict]:
    """返回可用模板元数据列表（供 UI 选择器用）"""
    result = []
    for ctype, cfg in CONTENT_TYPES.items():
        result.append({
            "content_type": ctype,
            "label": cfg["label"],
            "template": cfg["template"],
            "raw_subdir": cfg["raw_subdir"],
        })
    # 确保 draft 排最后
    result.sort(key=lambda x: 99 if x["content_type"] == "draft" else 0)
    return result


def resolve_template(content_type: str, score: float | None = None) -> str | None:
    """根据类型和评分决定模板名"""
    cfg = CONTENT_TYPES.get(content_type)
    if not cfg:
        return None
    if content_type == "paper" and score is not None:
        return "deep_read" if score >= DEEP_READ_SCORE_THRESHOLD else "skim"
    return cfg.get("template")


def populate_template(template_content: str, vars: dict) -> str:
    """替换 {{VAR}} 占位符，未提供的变量保留空字符串"""
    if not template_content:
        return ""
    return re.sub(
        r'\{\{(\w+)\}\}',
        lambda m: str(vars.get(m.group(1), "")),
        template_content,
    )


def get_filename(content_type: str, meta: dict, source: str = "") -> str:
    """按内容类型规则生成文件名"""
    cfg = CONTENT_TYPES.get(content_type)
    if not cfg:
        cfg = CONTENT_TYPES["draft"]

    pattern = cfg["filename_pattern"]
    today = datetime.now().strftime("%Y-%m-%d")
    published = meta.get("published", meta.get("ingested_at", today))
    title = meta.get("title", "untitled")

    date_match = re.match(r"(\d{4}-\d{2}-\d{2})", published)
    if date_match:
        date = date_match.group(1)
    elif published and len(published) == 4:
        date = today
    else:
        date = today

    slug = _slugify(title)

    if "Venue" in pattern and source:
        from wiki_writer import venue_label
        venue = venue_label(source)
        fname = pattern.replace("YYYY-MM-DD", date).replace("Venue", venue).replace("Title", slug)
    else:
        fname = pattern.replace("YYYY-MM-DD", date).replace("Title", slug)

    return fname + ".md"


def _slugify(title: str, max_len: int = 80) -> str:
    s = title.lower()
    s = re.sub(r"[^\w\s一-鿿-]", "", s)
    s = re.sub(r"[\s_]+", "-", s)
    s = re.sub(r"-+", "-", s)
    s = s.strip("-")
    return s[:max_len]
