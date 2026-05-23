import click
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


@click.group()
def lumina():
    """Lumina — Personal Insight Flow Engine"""
    pass


@lumina.command()
@click.argument("content")
def add(content: str):
    """投递一个碎片：URL、文件路径或文字内容"""
    from src import pipeline

    # 如果是文件路径，读取内容
    p = Path(content)
    if p.exists() and p.is_file():
        text = p.read_text(encoding="utf-8").strip()
        fragment = pipeline.ingest(text, source_file=str(p))
    else:
        fragment = pipeline.ingest(content)

    if fragment:
        click.echo(f"✓ 已入库: [{fragment.type.value}] {fragment.title}")
    else:
        click.echo("跳过（重复内容）")


@lumina.command()
def watch():
    """启动 _inbox/ 目录监控守护进程"""
    from src.collectors.watch_dir import run_forever
    click.echo("启动目录监控，按 Ctrl+C 退出...")
    run_forever()


@lumina.command()
def serve():
    """启动企业微信智能机器人长连接服务"""
    from src.collectors.wechat_webhook import run
    click.echo("启动企业微信长连接，Ctrl+C 退出...")
    run()


@lumina.command()
@click.option("--domain", default=None, help="指定域：agentic_rl / world_model / strategy_game_benchmark")
def think(domain: str):
    """触发思考层：读取 WikiLLM 知识，生成灵感（Phase 2）"""
    click.echo("[Phase 2 尚未实现] 请先完成 Phase 1 验证")


@lumina.command()
@click.option("--min-score", default=7.0, show_default=True)
def publish(min_score: float):
    """将高分灵感发布为博客草稿（Phase 3）"""
    click.echo("[Phase 3 尚未实现]")


if __name__ == "__main__":
    lumina()
