"""
Review Queue — 检索→审查→入库 中间态

数据格式 (JSONL):
{"id":"sha256[:16]","title":"...","abstract":"...","score":8.5,"domain":"agentic_rl",
 "source":"arxiv","url":"...","tags":["GRPO"],"reason":"高质量相关",
 "status":"pending","created":"2026-05-25T..."}

用法:
  python review_queue.py add --data '{"title":"...",...}'
  python review_queue.py list [--status pending]
  python review_queue.py stats
  python review_queue.py accept <id>
  python review_queue.py reject <id> [--reason "irrelevant"]
"""
import json
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

QUEUE_FILE = Path(os.path.expanduser("~")) / "cow" / "tmp" / "review_queue.jsonl"
REJECTED_FILE = Path(os.path.expanduser("~")) / "cow" / "tmp" / "review_rejected.jsonl"


def _ensure_dirs():
    QUEUE_FILE.parent.mkdir(parents=True, exist_ok=True)


def add(item: dict) -> str:
    """添加一条待审记录。返回其 id。"""
    _ensure_dirs()
    now = datetime.now().isoformat()
    item.setdefault("status", "pending")
    item.setdefault("created", now)
    if "id" not in item:
        import hashlib
        raw = item.get("title", "") + item.get("abstract", "") + now
        item["id"] = hashlib.sha256(raw.encode()).hexdigest()[:16]
    with open(QUEUE_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(item, ensure_ascii=False) + "\n")
    return item["id"]


def _read_all() -> list[dict]:
    if not QUEUE_FILE.exists():
        return []
    items = []
    with open(QUEUE_FILE, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                items.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return items


def _write_all(items: list[dict]):
    _ensure_dirs()
    with open(QUEUE_FILE, "w", encoding="utf-8") as f:
        for item in items:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")


def list_queue(status: str = None) -> list[dict]:
    """列出队列中的项，可按 status 过滤"""
    items = _read_all()
    if status:
        items = [i for i in items if i.get("status") == status]
    return items


def get(item_id: str) -> Optional[dict]:
    for item in _read_all():
        if item.get("id") == item_id:
            return item
    return None


def stats() -> dict:
    items = _read_all()
    result = {"total": len(items), "pending": 0, "accepted": 0, "rejected": 0, "skipped": 0, "filtered": 0}
    for item in items:
        s = item.get("status", "pending")
        result[s] = result.get(s, 0) + 1
    return result


def accept(item_id: str) -> Optional[dict]:
    """接受一条记录，触发入库。返回被接受的 item，失败返回 None。"""
    items = _read_all()
    for item in items:
        if item.get("id") == item_id and item.get("status") == "pending":
            item["status"] = "accepted"
            item["accepted_at"] = datetime.now().isoformat()
            _write_all(items)
            return item
    return None


def skip(item_id: str, reason: str = "") -> Optional[dict]:
    """跳过（无法判断），标记后保留在队列中。返回被跳过的 item，失败返回 None。"""
    items = _read_all()
    for item in items:
        if item.get("id") == item_id and item.get("status") == "pending":
            item["status"] = "skipped"
            item["skipped_at"] = datetime.now().isoformat()
            item["skip_reason"] = reason
            _write_all(items)
            return item
    return None


def filter_out(item_id: str, reason: str = "") -> Optional[dict]:
    """过滤掉不相关的论文（非 Agentic RL），移到 filtered log。"""
    items = _read_all()
    filtered = None
    remaining = []
    for item in items:
        if item.get("id") == item_id and item.get("status") in ("pending", "skipped"):
            item["status"] = "filtered"
            item["filtered_at"] = datetime.now().isoformat()
            item["filter_reason"] = reason
            filtered = item
            _ensure_dirs()
            with open(REJECTED_FILE, "a", encoding="utf-8") as f:
                f.write(json.dumps(item, ensure_ascii=False) + "\n")
        else:
            remaining.append(item)
    if filtered:
        _write_all(remaining)
    return filtered


def batch_filter_out(item_ids: list[str], reason: str = "") -> int:
    """批量过滤"""
    count = 0
    for iid in item_ids:
        if filter_out(iid, reason):
            count += 1
    return count


def update_item(item_id: str, updates: dict) -> Optional[dict]:
    """原地更新一条记录的字段。返回更新后的 item，失败返回 None。"""
    items = _read_all()
    for item in items:
        if item.get("id") == item_id:
            item.update(updates)
            item["updated_at"] = datetime.now().isoformat()
            _write_all(items)
            return item
    return None


def batch_add(entries: list[dict]) -> list[str]:
    """批量添加"""
    ids = []
    for entry in entries:
        ids.append(add(entry))
    return ids


def clear_accepted():
    """清除已接受的条目（保留 pending/rejected）"""
    items = [i for i in _read_all() if i.get("status") != "accepted"]
    _write_all(items)


# ── CLI ──
if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd")

    sub.add_parser("list")
    sub.add_parser("stats")

    a = sub.add_parser("add")
    a.add_argument("--data", required=True, help="JSON string or @filepath")

    acc = sub.add_parser("accept")
    acc.add_argument("id")

    rej = sub.add_parser("reject")
    rej.add_argument("id")
    rej.add_argument("--reason", default="")

    sub.add_parser("clear-accepted")

    args = parser.parse_args()

    if args.cmd == "add":
        raw = args.data
        if raw.startswith("@"):
            raw = Path(raw[1:]).read_text(encoding="utf-8")
        data = json.loads(raw)
        if isinstance(data, list):
            ids = batch_add(data)
            print(json.dumps({"status": "ok", "ids": ids, "count": len(ids)}))
        else:
            item_id = add(data)
            print(json.dumps({"status": "ok", "id": item_id}))

    elif args.cmd == "list":
        items = list_queue()
        print(json.dumps(items, ensure_ascii=False, indent=2))

    elif args.cmd == "stats":
        print(json.dumps(stats(), ensure_ascii=False, indent=2))

    elif args.cmd == "accept":
        item = accept(args.id)
        if item:
            print(json.dumps({"status": "ok", "item": item}, ensure_ascii=False))
        else:
            print(json.dumps({"status": "error", "message": "not found or not pending"}))

    elif args.cmd == "reject":
        item = reject(args.id, args.reason)
        if item:
            print(json.dumps({"status": "ok", "item": item}, ensure_ascii=False))
        else:
            print(json.dumps({"status": "error", "message": "not found or not pending"}))

    elif args.cmd == "clear-accepted":
        clear_accepted()
        print(json.dumps({"status": "ok"}))

    else:
        print(json.dumps(stats(), ensure_ascii=False, indent=2))
