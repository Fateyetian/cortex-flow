from __future__ import annotations

"""
企业微信智能机器人 — WebSocket 长连接接收消息
使用 websocket-client 库（支持禁用 mask，符合企业微信服务端要求）
"""

import json
import ssl
import time
import threading
import uuid
from typing import Optional

import websocket
from loguru import logger

from src.config import settings
from src import pipeline

WS_URL = "wss://openws.work.weixin.qq.com"
HEARTBEAT_INTERVAL = 25


def _req_id() -> str:
    return uuid.uuid4().hex


def _on_open(ws):
    logger.info("[WeChat] WebSocket 已连接，发送订阅请求...")
    ws.send(json.dumps({
        "cmd": "aibot_subscribe",
        "headers": {"req_id": _req_id()},
        "body": {
            "bot_id": ws._bot_id,
            "secret": ws._secret,
        },
    }))

    # 启动心跳线程
    def heartbeat():
        while True:
            time.sleep(HEARTBEAT_INTERVAL)
            try:
                ws.send(json.dumps({
                    "cmd": "ping",
                    "headers": {"req_id": _req_id()},
                    "body": {},
                }))
            except Exception:
                break

    t = threading.Thread(target=heartbeat, daemon=True)
    t.start()


def _on_message(ws, raw):
    logger.info(f"[WeChat] 原始消息: {raw}")
    try:
        msg = json.loads(raw)
    except Exception:
        return

    cmd = msg.get("cmd", "")

    # 订阅确认
    if "errcode" in msg and "errmsg" in msg:
        if msg["errcode"] == 0:
            logger.info(f"[WeChat] 长连接建立成功，Bot ID: {ws._bot_id[:8]}...")
        else:
            logger.error(f"[WeChat] 订阅失败: {msg}")
        return

    if cmd == "aibot_event_callback":
        return

    if cmd != "aibot_msg_callback":
        logger.debug(f"[WeChat] 忽略 cmd: {cmd}")
        return

    body = msg.get("body", {})
    msgtype = body.get("msgtype", "")
    chat_id = body.get("chatid", "")
    msg_id = body.get("msgid", "")

    if msgtype != "text":
        logger.debug(f"[WeChat] 忽略消息类型: {msgtype}")
        return

    raw_text = body.get("text", {}).get("content", "").strip()
    # 去掉 @机器人 前缀
    if raw_text.startswith("@"):
        parts = raw_text.split(None, 1)
        content = parts[1].strip() if len(parts) > 1 else ""
    else:
        content = raw_text

    if not content:
        return

    logger.info(f"[WeChat] 收到消息: {content[:80]}...")

    fragment = pipeline.ingest(content, source_file="wechat_bot")

    if fragment:
        reply = (
            f"✅ 已收录：**{fragment.title}**\n"
            f"分类：`{fragment.type.value}` | 领域：`{fragment.domain or '待识别'}` | 评分：{fragment.quality_score:.1f}"
        )
    else:
        reply = "⏭️ 内容已存在，跳过重复收录"

    ws.send(json.dumps({
        "cmd": "aibot_send_msg",
        "headers": {"req_id": _req_id()},
        "body": {
            "chatid": chat_id,
            "reply_to_msgid": msg_id,
            "msgtype": "markdown",
            "markdown": {"content": reply},
            "finish": True,
        },
    }))


def _on_error(ws, error):
    logger.warning(f"[WeChat] 错误: {error}")


def _on_close(ws, close_status_code, close_msg):
    logger.warning(f"[WeChat] 连接关闭: {close_status_code} {close_msg}")


def run(bot_id: Optional[str] = None, secret: Optional[str] = None):
    bid = bot_id or settings.WECHAT_BOT_ID
    sec = secret or settings.WECHAT_BOT_SECRET
    if not bid or not sec:
        raise ValueError("请在 .env 中配置 WECHAT_BOT_ID 和 WECHAT_BOT_SECRET")

    while True:
        logger.info("[WeChat] 正在连接企业微信智能机器人...")
        try:
            ws = websocket.WebSocketApp(
                WS_URL,
                on_open=_on_open,
                on_message=_on_message,
                on_error=_on_error,
                on_close=_on_close,
            )
            ws._bot_id = bid
            ws._secret = sec

            ctx = ssl.create_default_context()
            ws.run_forever(sslopt={"context": ctx}, reconnect=0)
        except Exception as e:
            logger.warning(f"[WeChat] 异常: {e}")

        logger.info("[WeChat] 5 秒后重连...")
        time.sleep(5)
