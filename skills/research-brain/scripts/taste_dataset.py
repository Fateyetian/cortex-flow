"""
Taste 数据集：记录用户审查决策，用于训练自动审查分类器
数据格式 (JSONL):
{"id":"...","title":"...","abstract":"...","features":{...},"decision":"accept|reject",
 "reason":"...","timestamp":"..."}

用法：
  python taste_dataset.py record <queue_item_id> <accept|reject> [--reason "..."]
  python taste_dataset.py stats
  python taste_dataset.py export  # 导出为训练集
"""
import json
import os
import re
from datetime import datetime
from pathlib import Path

TASTE_FILE = Path(os.path.expanduser("~")) / "cow" / "tmp" / "review_taste.jsonl"

# 用于特征提取的关键词组
FEATURE_KEYWORDS = {
    "is_survey": ["survey", "comprehensive review", "systematic review"],
    "is_benchmark": ["benchmark", "evaluation", "arena", "gym"],
    "is_theory": ["theorem", "proof", "convergence", "bound", "theoretical"],
    "has_grpo": ["GRPO", "group relative policy"],
    "has_credit": ["credit assignment", "process reward", "step reward"],
    "has_rlhf": ["RLHF", "human feedback", "preference optimization", "DPO"],
    "has_agent": ["agent", "tool use", "multi-turn", "planning"],
    "has_world_model": ["world model", "environment model"],
    "has_multi_agent": ["multi-agent", "multi agent", "cooperative"],
}


def extract_features(title: str, abstract: str) -> dict:
    """从论文元数据中提取特征向量"""
    text = (title + " " + abstract).lower()
    features = {}
    for feat_name, keywords in FEATURE_KEYWORDS.items():
        features[feat_name] = int(any(kw.lower() in text for kw in keywords))
    # Additional numeric features
    features["title_len"] = len(title)
    features["abstract_len"] = len(abstract)
    features["has_arxiv_id"] = 0  # will be set by caller
    return features


def record(item: dict, decision: str, reason: str = "") -> str:
    """记录一次审查决策到 taste 数据集"""
    TASTE_FILE.parent.mkdir(parents=True, exist_ok=True)
    features = extract_features(
        item.get("title", ""),
        item.get("abstract", ""),
    )
    # Add item-level features
    features["score"] = item.get("score", 0)
    features["from_conference"] = int(any(
        tag in str(item.get("tags", []))
        for tag in ["ICML", "ICLR", "NeurIPS", "AAAI", "ACL", "EMNLP"]
    ))

    record = {
        "id": item.get("id", ""),
        "title": item.get("title", ""),
        "abstract": item.get("abstract", "")[:500],
        "source": item.get("source", ""),
        "tags": item.get("tags", []),
        "features": features,
        "decision": decision,
        "reason": reason,
        "timestamp": datetime.now().isoformat(),
    }

    with open(TASTE_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    return record["id"]


def get_dataset() -> list[dict]:
    """返回全部 taste 数据"""
    if not TASTE_FILE.exists():
        return []
    items = []
    with open(TASTE_FILE, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    items.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    return items


def stats() -> dict:
    items = get_dataset()
    accepted = sum(1 for i in items if i.get("decision") == "accept")
    rejected = sum(1 for i in items if i.get("decision") == "reject")
    return {
        "total": len(items),
        "accepted": accepted,
        "rejected": rejected,
        "accept_rate": accepted / len(items) if items else 0,
        "last_updated": items[-1]["timestamp"] if items else None,
    }


def export_training_data() -> dict:
    """导出为分类器可用的格式"""
    items = get_dataset()
    X = []
    y = []
    for item in items:
        X.append(item.get("features", {}))
        y.append(1 if item.get("decision") == "accept" else 0)
    return {"X": X, "y": y, "n_samples": len(y)}


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd")

    sub.add_parser("stats")
    sub.add_parser("export")

    rec = sub.add_parser("record")
    rec.add_argument("queue_item_id")
    rec.add_argument("decision", choices=["accept", "reject"])
    rec.add_argument("--reason", default="")

    args = parser.parse_args()

    if args.cmd == "stats":
        print(json.dumps(stats(), ensure_ascii=False, indent=2))
    elif args.cmd == "export":
        print(json.dumps(export_training_data(), ensure_ascii=False, indent=2))
    elif args.cmd == "record":
        # 从 review queue 中找到该 item
        import review_queue as rq
        item = rq.get(args.queue_item_id)
        if not item:
            print(json.dumps({"error": "item not found"}))
        else:
            rid = record(item, args.decision, args.reason)
            print(json.dumps({"status": "ok", "id": rid}))
    else:
        print(json.dumps(stats(), ensure_ascii=False, indent=2))
