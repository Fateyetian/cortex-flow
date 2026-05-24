"""
统一调度器 — 串联所有追踪器，支持命令行按任务运行
用法：
  python monitor.py --task arxiv_personal   # arxiv 个人方向
  python monitor.py --task arxiv_trending   # arxiv 热门
  python monitor.py --task hf_trending      # HuggingFace trending
  python monitor.py --task papers_cool      # papers.cool
  python monitor.py --task alphaxiv         # alphaXiv
  python monitor.py --task cv_portal        # CV Paper Portal 监控
  python monitor.py --task daily_digest     # 每日摘要推送
  python monitor.py --task all              # 全部（除 cv_portal 外）
"""
import argparse
import json
import sys
import traceback
from datetime import datetime
from pathlib import Path

# 确保 scripts 目录始终是 sys.path 第一项，防止被 CowAgent 路径覆盖
_SCRIPTS_DIR = str(Path(__file__).parent)
if _SCRIPTS_DIR in sys.path:
    sys.path.remove(_SCRIPTS_DIR)
sys.path.insert(0, _SCRIPTS_DIR)

import notify


def _run_task(name: str) -> dict:
    try:
        if name == "arxiv_personal":
            import arxiv_tracker
            return arxiv_tracker.run(mode="personal")

        if name == "arxiv_trending":
            import arxiv_tracker
            return arxiv_tracker.run(mode="trending")

        if name == "hf_trending":
            import hf_trending_tracker
            return hf_trending_tracker.run()

        if name == "papers_cool":
            import papers_cool_tracker
            return papers_cool_tracker.run()

        if name == "alphaxiv":
            import alphaxiv_tracker
            return alphaxiv_tracker.run()

        if name == "cv_portal":
            import cv_portal_tracker
            return cv_portal_tracker.run()

        if name == "daily_digest":
            import daily_digest
            return daily_digest.run()

        return {"error": f"unknown task: {name}"}
    except Exception as e:
        return {"error": str(e), "traceback": traceback.format_exc()}


def _push_results(results: list[dict]):
    """把所有追踪器的新论文汇总后推送微信"""
    all_new = []
    for r in results:
        source = r.get("source", "unknown")
        new_papers = r.get("new", [])
        for p in new_papers:
            p["source"] = source
            all_new.append(p)

    if not all_new:
        return

    msg = notify.format_paper_alert("多源追踪", all_new)
    notify.push_weixin(msg)


def run_all(push: bool = True) -> dict:
    tasks = ["arxiv_personal", "arxiv_trending", "hf_trending", "papers_cool", "alphaxiv"]
    all_results = {}
    tracker_results = []

    for task in tasks:
        print(f"[monitor] running {task} ...", flush=True)
        r = _run_task(task)
        all_results[task] = r
        if "new" in r and r["new"]:
            tracker_results.append(r)
        print(f"[monitor] {task}: {r.get('total', '?')} found, {len(r.get('new', []))} new", flush=True)

    if push and tracker_results:
        _push_results(tracker_results)

    return all_results


def main():
    parser = argparse.ArgumentParser(description="Research Brain Monitor")
    parser.add_argument("--task", default="all",
                        choices=["all", "arxiv_personal", "arxiv_trending",
                                 "hf_trending", "papers_cool", "alphaxiv",
                                 "cv_portal", "daily_digest"])
    parser.add_argument("--no-push", action="store_true", help="不发送微信推送")
    args = parser.parse_args()

    if args.task == "all":
        result = run_all(push=not args.no_push)
    else:
        result = _run_task(args.task)
        if not args.no_push and args.task not in ("cv_portal", "daily_digest"):
            new_papers = result.get("new", [])
            if new_papers:
                msg = notify.format_paper_alert(args.task, new_papers)
                notify.push_weixin(msg)

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
