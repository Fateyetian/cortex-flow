"""
WikiLLM 素材导出器

将 arxiv-daily-researcher 的论文分析结果写入 WikiLLM 的 raw/<domain>/papers/ 目录，
供 WikiLLM 进行 Ingest（知识网络化）。
"""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional


class WikiExporter:
    def __init__(
        self,
        wiki_base_path: str,
        domain: str,
        only_qualified: bool = True,
    ):
        self.output_dir = Path(wiki_base_path) / "raw" / domain / "papers"
        self.domain = domain
        self.only_qualified = only_qualified
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def export(
        self,
        scored_papers_by_source: Dict[str, List[Dict[str, Any]]],
        analyses_by_source: Dict[str, List[Dict[str, Any]]],
    ) -> int:
        # 构建 paper_id -> analysis 的快查表
        analysis_map: Dict[str, Any] = {}
        for source_analyses in analyses_by_source.values():
            for item in source_analyses:
                analysis_map[item["paper_id"]] = item["analysis"]

        exported = 0
        for source, scored_papers in scored_papers_by_source.items():
            for paper in scored_papers:
                score_resp = paper.get("score_response")
                if self.only_qualified and (
                    score_resp is None or not score_resp.is_qualified
                ):
                    continue

                paper_id = paper.get("paper_id", "")
                analysis = analysis_map.get(paper_id)

                slug = self._make_slug(paper)
                out_path = self.output_dir / f"{slug}.md"

                if out_path.exists():
                    continue  # 幂等：已存在则跳过

                content = self._render(paper, analysis)
                out_path.write_text(content, encoding="utf-8")
                exported += 1

        return exported

    def _make_slug(self, paper: Dict[str, Any]) -> str:
        """生成 slug：作者姓_年份_arxiv_id前4位，全小写"""
        authors: str = paper.get("authors", "")
        first_author = authors.split(",")[0].strip() if authors else "unknown"
        last_name = first_author.split()[-1].lower() if first_author else "unknown"
        last_name = re.sub(r"[^a-z0-9]", "", last_name) or "unknown"

        published: str = paper.get("published", "")
        year = published[:4] if published else "0000"

        arxiv_id: str = paper.get("paper_id", "")
        arxiv_short = re.sub(r"[^0-9]", "", arxiv_id)[:4] or "0000"

        return f"{last_name}_{year}_{arxiv_short}"

    def _render(self, paper: Dict[str, Any], analysis: Optional[Any]) -> str:
        title = paper.get("title", "").replace('"', '\\"')
        authors = paper.get("authors", "")
        published = paper.get("published", "")
        arxiv_id = paper.get("paper_id", "")
        url = paper.get("url", f"https://arxiv.org/abs/{arxiv_id}")
        pdf_url = paper.get("pdf_url", f"https://arxiv.org/pdf/{arxiv_id}")
        abstract = paper.get("abstract", "")
        abstract_cn = paper.get("abstract_cn", "")

        score_resp = paper.get("score_response")
        score = getattr(score_resp, "total_score", 0.0) if score_resp else 0.0
        keywords_matched = (
            list(getattr(score_resp, "keyword_scores", {}).keys()) if score_resp else []
        )
        tldr = getattr(score_resp, "tldr", "") if score_resp else ""

        lines: List[str] = []

        # Frontmatter
        lines.append("---")
        lines.append(f'arxiv_id: "{arxiv_id}"')
        lines.append(f'title: "{title}"')
        lines.append(f'authors: "{authors}"')
        lines.append(f'published: "{published}"')
        lines.append(f'url: "{url}"')
        lines.append(f'pdf_url: "{pdf_url}"')
        lines.append(f'domain: "{self.domain}"')
        lines.append(f"score: {score:.1f}")
        kw_str = ", ".join(f'"{k}"' for k in keywords_matched)
        lines.append(f"keywords_matched: [{kw_str}]")
        lines.append("---")
        lines.append("")

        # 正文
        lines.append(f"# {paper.get('title', '')}")
        lines.append("")

        if abstract:
            lines.append("## 英文摘要")
            lines.append("")
            lines.append(abstract)
            lines.append("")

        if abstract_cn:
            lines.append("## 中文摘要")
            lines.append("")
            lines.append(abstract_cn)
            lines.append("")

        if tldr:
            lines.append("## TLDR")
            lines.append("")
            lines.append(tldr)
            lines.append("")

        if analysis is not None:
            lines.append("## 深度分析")
            lines.append("")

            chinese_title = getattr(analysis, "chinese_title", None)
            if chinese_title:
                lines.append(f"### 中文标题\n\n{chinese_title}\n")

            summary = getattr(analysis, "summary", None)
            if summary:
                lines.append(f"### 内容摘要\n\n{summary}\n")

            innovations = getattr(analysis, "innovations", None)
            if innovations:
                lines.append("### 创新点\n")
                for item in innovations:
                    lines.append(f"- {item}")
                lines.append("")

            methodology = getattr(analysis, "methodology", None)
            if methodology:
                lines.append(f"### 研究方法\n\n{methodology}\n")

            key_results = getattr(analysis, "key_results", None)
            if key_results:
                lines.append(f"### 关键结果\n\n{key_results}\n")

            tech_stack = getattr(analysis, "tech_stack", None)
            if tech_stack:
                lines.append("### 技术栈\n")
                for item in tech_stack:
                    lines.append(f"- {item}")
                lines.append("")

            limitations = getattr(analysis, "limitations", None)
            if limitations:
                lines.append(f"### 局限性\n\n{limitations}\n")

            future_work = getattr(analysis, "future_work", None)
            if future_work:
                lines.append(f"### 未来方向\n\n{future_work}\n")

        lines.append(f"---\n*导出时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}*")

        return "\n".join(lines)
