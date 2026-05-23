# cortex-flow 架构详解

## 数据流

```
INPUT
  微信碎片 (企业微信机器人 WebSocket)
  arxiv 论文 (arxiv-daily-researcher + 三域 config)
  手动投递 (CLI / _inbox/ 目录)
       │
       ▼
Layer 1: 采集层
  - SHA256 内容哈希去重 (SQLite)
  - URL 全文抓取 (trafilatura)
  - 标准化为统一 content 字符串
       │
       ▼
Layer 2: 处理层
  - DeepSeek 分类打标 (type / domain / tags / quality_score)
  - 写入 vault/fragments/<type>/<YYYY-MM>/<slug>.md
  - YAML frontmatter，Obsidian 兼容
       │
       ▼
知识大脑: LLM_Wiki_Base (本地)
  raw/<domain>/papers/    ← arxiv-tracker bridge 写入
  raw/<domain>/insights/  ← 思考层灵感写入 (Phase 2)
  wiki/<domain>/          ← 编译后知识页面，Quartz 渲染
       │
       ▼
Layer 3: 思考层 (Phase 2, WIP)
  - chromadb 向量索引 (all-MiniLM-L6-v2 本地 embedding)
  - BM25 + 语义检索，召回相关 wiki 页面
  - DeepSeek 关联推理，生成灵感 IdeaNote
  - 评分 0-10，写入 vault/ideas/ 和 raw/<domain>/insights/
       │
       ▼
Layer 4: 输出层 (Phase 3, WIP)
  - 微信推送: 企业微信 Webhook POST (主动推送方向)
  - arxiv 日报: 定时汇总当日检索结果推送
  - Blog: 写入 LLM_Wiki_Base/wiki/blog/<slug>.md → Quartz 渲染
  - Poster: WeasyPrint HTML→PDF
```

## 组件关系

```
cortex-flow (本仓库)
│
├── lumina/              处理管线
│   └── 通过 WIKI_BASE_PATH 读写 LLM_Wiki_Base
│
├── arxiv-tracker/       arxiv 检索桥接
│   └── 需配合 arxiv-daily-researcher 主程序使用
│
LLM_Wiki_Base/           知识大脑 (独立仓库/本地目录)
│
arxiv-daily-researcher/  arxiv 检索主程序 (第三方项目)
```

## 微信的双向角色

企业微信机器人在系统中同时承担输入和输出：

- **输入方向**: 用户在微信发碎片 → 长连接接收 → 采集层
  - 当前状态: WebSocket 连接成功，但消息为 AES 加密，解析待实现
  - 计划方案: 通过成熟的企业微信开放平台项目处理加密层

- **输出方向**: 系统生成内容 → Webhook POST → 微信推送给用户
  - 使用 `WECHAT_WEBHOOK_URL` 直接推送
  - 不涉及加密，Phase 3 可直接实现
