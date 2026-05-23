import threading
import time
from loguru import logger

from src.collectors.watch_dir import start as start_watcher
from src.collectors.wechat_webhook import run as run_wechat
from src.config import settings


def main():
    logger.info("Lumina 启动...")

    observer = start_watcher()

    if settings.WECHAT_BOT_ID and settings.WECHAT_BOT_SECRET:
        logger.info("启动企业微信长连接...")
        # wechat run_forever 在主线程跑，watchdog 在后台线程
        run_wechat()
    else:
        logger.warning("未配置 WECHAT_BOT_ID / WECHAT_BOT_SECRET，仅启动目录监控")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            pass

    observer.stop()
    observer.join()


if __name__ == "__main__":
    main()
