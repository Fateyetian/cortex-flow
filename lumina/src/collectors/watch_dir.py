from __future__ import annotations

import time
from pathlib import Path

from loguru import logger
from watchdog.events import FileSystemEventHandler, FileCreatedEvent
from watchdog.observers import Observer

from src.config import settings
from src import pipeline


class _InboxHandler(FileSystemEventHandler):
    def on_created(self, event: FileCreatedEvent):
        if event.is_directory:
            return
        path = Path(event.src_path)
        if path.suffix.lower() not in (".txt", ".md", ".url"):
            return
        logger.info(f"[WatchDir] 检测到新文件: {path.name}")
        try:
            content = path.read_text(encoding="utf-8").strip()
            if content:
                pipeline.ingest(content, source_file=str(path))
                path.unlink(missing_ok=True)  # 处理后删除 inbox 文件
        except Exception as e:
            logger.error(f"[WatchDir] 处理失败 {path.name}: {e}")


def start() -> Observer:
    inbox = settings.inbox
    inbox.mkdir(parents=True, exist_ok=True)
    observer = Observer()
    observer.schedule(_InboxHandler(), str(inbox), recursive=False)
    observer.start()
    logger.info(f"[WatchDir] 监控目录: {inbox}")
    return observer


def run_forever():
    observer = start()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()
