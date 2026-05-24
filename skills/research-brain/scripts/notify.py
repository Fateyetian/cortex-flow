"""
微信推送工具
优先通过 CowAgent web API (/api/notify/push) 发送，fallback 写队列文件。
"""
import json
import os
from datetime import datetime
from pathlib import Path

COWAGENT_BASE_URL = "http://127.0.0.1:9899"
_SCRIPTS_DIR = str(Path(__file__).parent)
_QUEUE_PATH = Path("/root/cow/tmp/notify_queue.jsonl")

# 从 CowAgent config.json 读取 auth token（用于调用 /api/notify/push）
def _get_auth_token() -> str:
    try:
        cfg_path = Path("/root/CowAgent/config.json")
        import re
        text = re.sub(r'(?<!:)//[^\n]*', '', cfg_path.read_text(encoding="utf-8"))
        cfg = json.loads(text)
        password = cfg.get("web_password", "")
        if not password:
            return ""
        import hmac, hashlib, time
        ts = str(int(time.time()))
        sig = hmac.new(password.encode(), ts.encode(), hashlib.sha256).hexdigest()
        return f"{ts}.{sig}"
    except Exception:
        return ""


def push_weixin(text: str) -> bool:
    """推送消息：先走 HTTP API，失败则写队列"""
    try:
        return _push_via_http(text)
    except Exception:
        pass
    return _push_via_queue(text)


def _push_via_http(text: str) -> bool:
    """通过 /api/notify/push 接口推送（在 CowAgent 进程内执行发送）"""
    import requests
    token = _get_auth_token()
    if not token:
        return False
    resp = requests.post(
        f"{COWAGENT_BASE_URL}/api/notify/push",
        json={"text": text, "channel": "all"},
        cookies={"cow_auth_token": token},
        timeout=10,
    )
    data = resp.json()
    status = data.get("status", "")
    if status == "ok":
        return True
    if status == "queued":
        # CowAgent 没有活跃的 context_token，消息已写入服务端队列
        return True
    return False


def _push_via_queue(text: str) -> bool:
    """降级：写本地队列文件"""
    _QUEUE_PATH.parent.mkdir(parents=True, exist_ok=True)
    entry = json.dumps({"text": text, "ts": datetime.now().isoformat(),
                        "channel": "weixin"}, ensure_ascii=False)
    with open(_QUEUE_PATH, "a", encoding="utf-8") as f:
        f.write(entry + "\n")
    return True


def format_paper_alert(source: str, papers: list[dict]) -> str:
    today = datetime.now().strftime("%Y-%m-%d")
    lines = [f"📡 {source} 论文更新 [{today}]", ""]
    for i, p in enumerate(papers[:10], 1):
        score_str = f" [{p['score']:.1f}]" if p.get("score") else ""
        domain_str = f" #{p['domain']}" if p.get("domain") else ""
        lines.append(f"{i}. {p['title']}{score_str}{domain_str}")
        if p.get("contribution"):
            lines.append(f"   → {p['contribution']}")
    if len(papers) > 10:
        lines.append(f"\n... 共 {len(papers)} 篇，已入库 {sum(1 for p in papers if p.get('status')=='ok')} 篇")
    lines.append("\n回复「查看今日摘要」获取详情")
    return "\n".join(lines)


def format_conference_alert(conference: str, year: int, count: int, url: str = "") -> str:
    today = datetime.now().strftime("%Y-%m-%d")
    msg = f"🎓 {conference.upper()} {year} 论文列表已更新！[{today}]\n"
    msg += f"检测到约 {count} 篇新论文\n"
    if url:
        msg += f"来源：{url}\n"
    msg += "\n回复「导入 " + conference.upper() + " " + str(year) + "」开始入库"
    return msg


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--msg", default="贾维斯推送测试 ✅")
    args = parser.parse_args()
    ok = push_weixin(args.msg)
    print("推送结果:", "成功" if ok else "写入队列")
