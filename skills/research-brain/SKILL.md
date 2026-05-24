---
name: research-brain
description: >
  科研知识管理。当用户发送论文链接、arxiv URL、PDF 文件、学术文章、研究笔记时，
  自动摄入并写入知识库。当用户要求检索文献、查看某领域积累、触发 arxiv/HuggingFace 追踪、
  生成每日论文摘要、或查询已有研究知识时使用。
  三个研究域：agentic_rl（Agentic RL 算法）、world_model（世界模型/AGI 架构）、strategy_game（策略游戏 Benchmark）。
metadata:
  cowagent:
    always: true
---

# Research Brain — 科研知识管理手册

知识库根目录：`/root/cow/knowledge/`

## 目录结构

```
knowledge/
├── index.md                    # 全局索引，每次变更必须更新
├── log.md                      # 操作日志，追加写入
├── _inbox/                     # 待处理文件拖入此目录
├── agentic_rl/
│   ├── _overview.md            # 领域概览（关键词、机构、代表论文）
│   ├── _index.md               # 论文索引（时间倒序全列表）
│   ├── _top.md                 # 精选论文（score >= 8.0）
│   ├── _tags.md                # 标签索引
│   ├── _venues.md              # 按来源分组
│   ├── papers/                 # 论文摘要页（Zotero 风格分层）
│   │   └── YYYY/
│   │       └── Venue/
│   │           └── YYYY-MM-DD--Venue--Title.md
│   ├── concepts/               # 概念/算法实体页
│   └── ideas/                  # Idea 笔记
├── world_model/                # 同上
└── strategy_game/              # 同上
```

**论文命名规范**：`YYYY-MM-DD--Venue--Full-Title-Slug.md`
- 日期来自 `published` 字段，若只有年份则回退到 `ingested_at`
- Venue 由 source 映射（如 `alphaxiv` → `alphaXiv`、`arxiv_personal` → `arXiv`）

## 操作一：摄入新内容（ingest）

用户发送论文链接、arxiv URL、PDF 文件附件、或文字笔记时执行。

### 1a：链接 / 文字内容

调用 `scripts/ingest.py`：
```bash
python /root/cow/skills/research-brain/scripts/ingest.py \
  --content "<内容或URL>" \
  --source "<来源：wechat|manual|arxiv|huggingface|conference:icml:2026>"
```
脚本返回 JSON：`{"status": "ok|duplicate|error", "domain": "...", "title": "...", "path": "...", "idea": "..."}`

### 1b：PDF 文件附件（用户通过 Web 上传按钮发送 PDF）

当消息附件中包含 PDF 文件时（`file_type == "file"` 且文件名以 `.pdf` 结尾）：

1. 用 `read` 工具读取 PDF 内容（CowAgent 的 web_fetch 支持 PDF 解析）：
   ```bash
   # 或直接用 bash 提取文本
   python -c "import pypdf; r=pypdf.PdfReader('<file_path>'); print('\n'.join(p.extract_text() for p in r.pages))"
   ```
2. 将提取的文本传给 `ingest.py`：
   ```bash
   python /root/cow/skills/research-brain/scripts/ingest.py \
     --content "<提取的PDF文本前3000字>" \
     --source "manual"
   ```
3. 回复用户摄入结果

### 摄入结果回复格式

- `ok`：✅ 已收录「{title}」→ `{domain_name}` 领域，评分 {score}，{idea 若有}，[查看知识页](knowledge/{domain}/papers/{year}/{venue}/{filename}.md)
- `duplicate`：⏭️ 内容已存在，跳过
- `error`：❌ 摄入失败，原因：...

**论文页格式**（`knowledge/<domain>/papers/<YYYY>/<Venue>/<YYYY-MM-DD--Venue--Title>.md`）：

```markdown
---
id: "<sha256[:16]>"
title: "<论文标题>"
authors: "<作者>"
arxiv_id: "<2405.xxxxx 或空>"
url: "<来源 URL>"
published: "<YYYY-MM-DD>"
domain: "<agentic_rl|world_model|strategy_game>"
source: "<arxiv|huggingface|wechat|conference:icml:2026|manual>"
tags: ["tag1", "tag2"]
quality_score: 8.5
ingested_at: "<YYYY-MM-DD>"
---

# 论文标题

> Source: <URL>

## 摘要

...

## 核心贡献

...

## 关联知识

- [相关概念](../concepts/xxx.md)
```

## 操作二：触发文献追踪（track）

用户说"追踪今日 arxiv"、"看看 HuggingFace 热榜"、"导入 ICML 2026 论文"时执行。

**arxiv 追踪（双轨）：**
```bash
# 个人方向精准追踪
python /root/cow/skills/research-brain/scripts/arxiv_tracker.py --mode personal --days 1

# 热点发现（cs.AI/LG/CL 领域宽泛追踪）
python /root/cow/skills/research-brain/scripts/arxiv_tracker.py --mode trending --days 1
```

**HuggingFace 热榜：**
```bash
python /root/cow/skills/research-brain/scripts/hf_tracker.py
```

**会议论文批量导入：**
```bash
python /root/cow/skills/research-brain/scripts/conference_tracker.py \
  --conference icml --year 2026
```

所有追踪脚本均输出 JSON 摘要，包含新增论文数、跳过数、各域分布。

## 操作三：生成每日摘要（digest）

用户要求"今日论文摘要"或定时任务触发时执行。

```bash
python /root/cow/skills/research-brain/scripts/daily_digest.py
```

输出格式（按域分组，发送到微信）：
```
📚 今日科研摘要 [YYYY-MM-DD]

【Agentic RL】2 篇
• [8.5] 论文标题 A（来源：arxiv）
  → 核心贡献一句话摘要

【世界模型】1 篇
• [7.2] 论文标题 B（来源：huggingface）
  → 核心贡献一句话摘要
```

## 操作四：查询知识库（query）

用户询问某领域积累时：
1. 先读 `knowledge/index.md` 确认相关页面
2. 用 `read` 工具读取具体页面
3. 结合已有知识回答，并附上知识库链接

**回复中引用知识页的链接格式（必须严格遵守，否则 Web 界面无法跳转）：**

```markdown
[论文标题](knowledge/agentic_rl/papers/2026/alphaXiv/2026-05-20--alphaXiv--paper-title.md)
[概念名](knowledge/world_model/concepts/yyy.md)
```

格式规则：链接 href 必须以 `knowledge/` 开头，后跟相对于知识库根目录的完整路径。
不要写 `/root/cow/knowledge/`，不要写 `../`，只写 `knowledge/<domain>/...` 格式。

## Idea 关联推送规则

每次摄入新论文后，脚本自动检测：若生成的 idea 关联评分 > 7，同步写入 `knowledge/<domain>/ideas/` 并推送：
> 💡 新论文「X」与你之前关注的「Y」有潜在关联：{idea 内容}

## 论文结构化分析格式（重要）

所有论文入库时采用两档分析格式（scorer.py 自动生成）：

**方案A（所有论文）** — 快速卡片：
- **问题**：这篇论文解决什么问题？
- **方法**：核心方法/架构是什么？
- **结果**：关键实验结论/指标
- **与研究方向的关系**：对当前域的具体价值

**方案B（score ≥ 8.0，自动追加）** — 深度分析：
- **方法详解**：含关键设计思路（3-5句）
- **关键实验**：实验设置与核心数据
- **局限性**：主要未解决问题
- **研究启发**：最有价值的一点
- **关联知识**：相关概念/论文关键词

## 通知队列检查规则（重要）

**每次对话开始时**，自动检查队列文件 `/root/cow/tmp/notify_queue.jsonl`：
- 若文件存在且非空，将队列内容发送给用户（即在本次对话回复中输出），然后清空队列
- 队列中通常是后台脚本生成的论文 Poster、会议更新提醒等
- 输出格式：直接展示 Poster 内容，前缀加「📬 后台消息队列：」

```python
# 检查并清空队列
import json
from pathlib import Path
q = Path("/root/cow/tmp/notify_queue.jsonl")
if q.exists() and q.stat().st_size > 0:
    msgs = [json.loads(l) for l in q.read_text().strip().split('\n') if l.strip()]
    q.write_text("")  # 清空
    for m in msgs:
        print("📬", m['text'])
```

## 索引维护规则

每次创建或更新知识页后，必须：
1. 更新 `knowledge/index.md`（格式：`[标题](路径) — 一句话摘要`）
2. 更新对应域的 `_index.md`（时间倒序全列表）
3. 若 score >= 8.0，更新 `_top.md`
4. 更新 `_tags.md` 和 `_venues.md`（按需）
5. 追加 `knowledge/log.md`（格式：`## [YYYY-MM-DD] ingest | 标题`）
