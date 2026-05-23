# arxiv-tracker 使用说明

本模块是 [arxiv-daily-researcher](https://github.com/ZhouYuxuanYX/arxiv-daily-researcher) 的扩展桥接层，
负责将论文检索结果写入 `LLM_Wiki_Base` 知识库。

## 文件说明

```
arxiv-tracker/
├── bridge/
│   └── wiki_exporter.py     # 将评分论文写入 wiki raw/<domain>/papers/
└── configs/
    ├── config.agentic_rl.json        # Agentic RL 领域配置
    ├── config.world_model.json       # 世界模型领域配置
    └── config.strategy_game.json     # 策略游戏 Benchmark 领域配置
```

## 使用方式

将 `bridge/` 和 `configs/` 复制到 `arxiv-daily-researcher` 根目录，然后：

```bash
python main.py --config configs/config.agentic_rl.json
python main.py --config configs/config.world_model.json
python main.py --config configs/config.strategy_game.json
```

论文分析结果会自动写入 `WIKI_BASE_PATH/raw/<domain>/papers/`。
