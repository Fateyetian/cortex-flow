"""
CV Paper Portal 监控器
来源：https://github.com/hongsong-wang/CV_Paper_Portal
监测 GitHub README 更新，当检测到新会议论文列表时发送微信提醒。
状态持久化到 /root/cow/tmp/cv_portal_state.json
"""
import json
import re
import time
from datetime import datetime
from pathlib import Path

import requests

import notify

GITHUB_CONTENTS_URL = "https://api.github.com/repos/hongsong-wang/CV_Paper_Portal/contents/README.md"
GITHUB_COMMITS_URL = "https://api.github.com/repos/hongsong-wang/CV_Paper_Portal/commits?path=README.md&per_page=1"
STATE_FILE = Path("/root/cow/tmp/cv_portal_state.json")
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; ResearchBot/1.0)"}

# 支持识别的会议名称
CONFERENCE_PATTERN = re.compile(
    r'\b(CVPR|ICCV|ECCV|NeurIPS|ICML|ICLR|AAAI|IJCAI|ACL|EMNLP|NAACL|SIGGRAPH|MICCAI|WACV)\b'
    r'[\s\-_]*(\d{4})',
    re.IGNORECASE
)


def _load_state() -> dict:
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text())
        except Exception:
            pass
    return {"last_commit_sha": "", "known_conferences": []}


def _save_state(state: dict):
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2))


def _get_latest_commit_sha() -> str:
    try:
        resp = requests.get(GITHUB_COMMITS_URL, headers=HEADERS, timeout=20)
        resp.raise_for_status()
        data = resp.json()
        if data:
            return data[0]["sha"]
    except Exception:
        pass
    return ""


def _fetch_readme() -> str:
    """通过 GitHub Contents API 获取 README（base64 编码），避免访问 raw.githubusercontent.com"""
    import base64
    try:
        resp = requests.get(GITHUB_CONTENTS_URL, headers=HEADERS, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        content_b64 = data.get("content", "")
        if content_b64:
            return base64.b64decode(content_b64).decode("utf-8", errors="replace")
    except Exception:
        pass
    return ""


def _extract_conferences(readme: str) -> list[tuple[str, int]]:
    """从 README 中提取所有 (会议名, 年份) 对"""
    matches = CONFERENCE_PATTERN.findall(readme)
    seen = set()
    result = []
    for conf, year in matches:
        key = (conf.upper(), int(year))
        if key not in seen:
            seen.add(key)
            result.append(key)
    return result


def run() -> dict:
    """
    检查 CV_Paper_Portal 是否有更新。
    - 有新 commit → 解析 README 找新增会议 → 发微信提醒
    - 无更新 → 跳过
    返回 {"checked": bool, "new_conferences": [...], "notified": bool}
    """
    state = _load_state()
    result = {"checked": False, "new_conferences": [], "notified": False}

    latest_sha = _get_latest_commit_sha()
    if not latest_sha:
        return result

    result["checked"] = True

    # 无新提交
    if latest_sha == state.get("last_commit_sha"):
        return result

    readme = _fetch_readme()
    if not readme:
        return result

    all_conferences = _extract_conferences(readme)
    known = set(tuple(c) for c in state.get("known_conferences", []))
    new_conferences = [(c, y) for c, y in all_conferences if (c, y) not in known]

    if new_conferences:
        result["new_conferences"] = [{"conference": c, "year": y} for c, y in new_conferences]
        # 发微信提醒
        lines = ["📢 CV Paper Portal 更新！以下会议论文列表已收录：\n"]
        for conf, year in new_conferences:
            lines.append(f"• {conf} {year}")
        lines.append(f"\n如需导入，请发送：「导入 {new_conferences[0][0]} {new_conferences[0][1]}」")
        msg = "\n".join(lines)
        notify.push_weixin(msg)
        result["notified"] = True

    # 更新状态
    state["last_commit_sha"] = latest_sha
    state["known_conferences"] = [[c, y] for c, y in all_conferences]
    state["last_checked"] = datetime.now().isoformat()
    _save_state(state)

    return result


if __name__ == "__main__":
    r = run()
    print(json.dumps(r, ensure_ascii=False, indent=2))
