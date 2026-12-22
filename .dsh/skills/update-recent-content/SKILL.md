---
name: update-recent-content
description: 更新个人主页的「近期文章」和「近期项目」并发布。当用户说更新近期文章、更新文章列表、同步博客园文章、更新近期项目、同步 GitHub 项目、刷新首页近期内容时使用，涵盖抓取数据、刷新预渲染/JSON-LD/feed、校验、提交并推送到 gh-pages。
---

# 更新近期文章与近期项目

这个技能把个人主页（https://owlman.cn/）的两个数据区块刷新并发布。先判断范围：

- 只更新「近期文章」：执行 A
- 只更新「近期项目」：执行 B
- 两者都提到或未明确：执行 A + B

## 快速命令（两者都更新）

```bash
python tools/fetch_posts.py --summary
python tools/fetch_projects.py
python tools/sync_jsonld_posts.py
python tools/build_content.py
python tools/build_feed.py
python tools/build_sitemap.py
bash tools/check.sh
python tools/play_owlman.py --skip-live
```

然后按第 3 节提交并推送。下面是每一步的约束和失败处理。

## 0. 前置检查

```bash
git status --short
git fetch origin -q
git rev-list --left-right --count HEAD...origin/gh-pages
```

- 必须在 `gh-pages` 分支工作。
- 如果工作区有与本次更新无关的改动，先向用户确认，不要混进同一个提交。
- 如果落后于 `origin/gh-pages`，先 `git pull --rebase`。

## 1. 更新数据

### A. 近期文章（博客园 → `posts.json`）

```bash
python tools/fetch_posts.py --summary
```

- 需要 `requests` 和网络；不加 `--summary` 不会抓取卡片摘要。`--dry-run` 可先预览输出。
- 脚本会覆盖 `posts.json`，保留博客园首页最新 10 篇；抓取失败或结果为空时停止，不要用半成品覆盖。
- 用 `git diff -- posts.json` 检查标题、URL、日期、摘要。标题冒号后的多余空格由脚本清理。

文章数据更新后刷新生成物：

```bash
python tools/sync_jsonld_posts.py   # 同步 BlogPosting JSON-LD，保留历史条目
python tools/build_content.py       # 刷新首屏「最近更新」和文章卡片预渲染
python tools/build_feed.py          # feed.xml
python tools/build_sitemap.py       # sitemap.xml（只有站内首页）
python tools/subset_font.py         # 见下方字体说明
```

`index.htm` 的文章标题使用衬线字体，新增标题可能带来新字符；因此更新文章后通常需要重建字体子集。`subset_font.py` 需要 Playwright、fonttools/brotli 和 Google Fonts 网络；可先 `python tools/subset_font.py --dry-run` 查看字符统计。若依赖或网络不可用，明确记录“字体未重建”，不要当作已完成。

### B. 近期项目（GitHub → `projects.json`）

```bash
python tools/fetch_projects.py --dry-run   # 可选，先预览
python tools/fetch_projects.py
```

- 默认按 `pushed_at` 倒序取最近 6 个公开仓库，过滤 fork 和 archived，排除 `homepages`（本站）与 `owlman`（个人资料仓库）。
- 可用 `--limit N` 调整数量，`--exclude repo` 追加排除，`GITHUB_TOKEN` 环境变量提高 API 额度；未配置时公开 API 限额为每 IP 每小时 60 次请求。
- 脚本覆盖 `projects.json`；不要手改后再运行抓取脚本，否则手工改动会被覆盖。展示层修正（分类 chip、中文简介、语言标签）写进 `data/project-overrides.json`（按仓库名索引，字段 `category` / `description_zh` / `language_label`），抓取时会自动合并；用 `git diff -- projects.json data/project-overrides.json` 检查名称、描述、语言、Star、日期与覆盖字段。

项目数据更新后只需刷新首页预渲染：

```bash
python tools/build_content.py
```

- 项目卡片由 `#projects-grid` 承载；仓库名使用衬线 700（新项目名可能引入新字符，不确定时跑 `python tools/subset_font.py --dry-run`），元数据 / 分类 chip / 描述用衬线以外的字体。

### 两者都更新

先完成 A、B 的数据抓取与检查，再运行一次生成物命令。`build_content.py` 可以安全地重复运行。

不要手改以下预渲染区块，它们由 `tools/build_content.py` 生成，`check.sh` 会拦截漂移：
`#hero-latest`、`#hero-social`、`#tab-original-grid`、`#tab-translation-grid`、`#posts-grid`、`#projects-grid`。

## 2. 校验（必须通过）

```bash
bash tools/check.sh
python tools/play_owlman.py --skip-live
```

`check.sh` 会检查 JSON Schema、封面、JSON-LD、预渲染新鲜度、feed、sitemap、缩进、Service Worker 预缓存和 Bootstrap 裁剪一致性。任何失败都要先修复，再继续提交。

查看 `git diff --stat` 确认只改了预期文件；典型结果是更新了 `posts.json` 或 `projects.json`、`index.htm`，文章更新还会改 `feed.xml` 和可能改字体文件。

> 仅更新 JSON 内容通常不需要改 CSS/JS。如果本次同时改了 CSS 或 JS，记得同步更新 `index.htm` 中的 `?v=` 版本号（当前为 `20261222d`）。

## 3. 提交与发布

用户明确说“只更新本地/不要提交”时，停在校验完成并汇报；否则本项目的发布方式就是提交并推送到 `gh-pages`：

```bash
git add -A
git commit -m "chore: 同步博客园最新文章列表"   # 仅文章
# 仅项目：  chore: 同步 GitHub 近期项目
# 两者：    chore: 同步近期文章与项目
git push origin gh-pages
```

如果同时改动了工具或文档，按主要变更选择 `feat:` / `fix:` / `docs:` 等前缀；描述使用简体中文、不超过 50 字。

验证部署：

```bash
gh run list --workflow checks --limit 1
gh run watch <run-id> --exit-status
gh api repos/owlman/homepages/pages/builds/latest --jq '{status,commit,error}'
```

可选地通过带缓存参数（如 `https://owlman.cn/?nocache=...`）的请求确认线上页面已包含新文章或新项目。GitHub Pages 页面缓存约为 10 分钟，刚推送后可能短暂看到旧内容。

## 4. 汇报

简短汇报：更新了哪篇文章/哪些项目、修改了哪些文件、提交 hash、`check.sh`/CI/Pages 状态；如有字体未重建、GitHub API 限流、CI 失败或缓存影响，明确说明。
