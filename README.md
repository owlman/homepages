# MyHome — owlman.cn

> 凌杰（网名 owlman）的个人主页 —— 技术作家、译者与 AI Agent 实践者。
> 汇聚博客、出版作品、社交账号等外链，作为个人网络存在的统一入口。

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](./LICENSE)
[![GitHub Pages](https://img.shields.io/badge/deploy-GitHub%20Pages-222222?logo=githubpages)](https://owlman.cn/)
[![Tech](https://img.shields.io/badge/stack-HTML%20%2B%20CSS%20%2B%20JS-orange)](#技术栈)
[![No page build](https://img.shields.io/badge/page%20build-none-success)](#快速开始)

> 最后更新：2026-12-16（首页内容预渲染 + 校验增强 + CI）

## 预览

线上版本：[https://owlman.cn](https://owlman.cn)

![首页预览](img/og-image.png)

## 特色

- **文人风格**：标题用 Noto Serif SC 衬线字体、正文用黑体，强调"书卷气"
- **深色模式为默认**：首次访问即深色，可切换主题并写入本地存储；深色下 Hero 与内容区以分隔线分层，不用纯色块拼接
- **响应式布局**：桌面端主-侧栏，移动端单列；近期文章在手机上只列 5 篇，其余点「展开其余 N 篇」（按钮带 `aria-expanded` 状态）
- **文章卡整卡可点**：卡片本身是链接，hover 时抬升，右侧「阅读全文 →」只是视觉提示；标题里的「系列名：主题」会把系列名拆成独立的 chip 标签
- **近期项目**：`tools/fetch_projects.py` 从 GitHub 公开仓库 API 生成 `projects.json`，按最近推送时间展示项目卡片（分类 chip、简介、语言标签、Star、最近推送日期）；展示层的手工修正写进 `data/project-overrides.json`（按仓库名覆盖 `category` / `description_zh` / `language_label`），不直接改 `projects.json`
- **外链有出站提示**：侧栏「网际存在 / 常逛的社区」的每条外链带 ↗ 图标，统一 `target="_blank"` + `rel="noopener noreferrer"`
- **完整 SEO**：OG / Twitter Card / JSON-LD（1 Person + 15 Books + BlogPosting）；首屏「最近更新」、作品、文章、近期项目与社交图标由 `tools/build_content.py` 预渲染进 HTML，不执行 JS 的抓取器也能读到
- **页面运行零构建**：纯静态 HTML + CSS + 原生 JavaScript，没有 webpack / vite 流水线；数据变更后用 Python 脚本刷新预渲染内容（仅维护 Bootstrap 裁剪时需要 node，见下）
- **离线可访问**：Bootstrap、字体、图标全部本地化，无任何外部 CDN 依赖；Service Worker 缓存核心资源与封面，断网后仍可打开首页
- **PWA 支持**：`site.webmanifest`（含 `any` / `maskable` 图标）+ 多尺寸 favicon / apple-touch-icon + Service Worker
- **联系区一键复制**：两个邮箱右侧提供复制按钮，成功后有图标切换与 `aria-live` 提示；无 JS 时按钮自动隐藏
- **博客一键同步**：`python tools/fetch_posts.py` 从博客园首页抓取文章列表
- **自动校验**：`tools/check.sh` 覆盖 schema / 封面 / JSON-LD / 预渲染内容 / feed / sitemap / 缩进 / Service Worker 预缓存 / Bootstrap 裁剪一致性，并提供 GitHub Actions 工作流

## 技术栈

- **HTML5 + CSS3 + 原生 JavaScript**（无构建步骤）
- **Bootstrap 5.3.3**（本地化到 `vendor/bootstrap/`，**按需构建**：只含 grid / nav / navbar / collapse 与白名单工具类——CSS 227.4 → 83.7 KB（gzip 30.3 → 12.2），JS 78.8 → 18.2 KB（gzip 23.3 → 6.1）；源码在 `tools/bs-build/`）
- **Noto Serif SC** 衬线字体（按实际渲染的衬线文本分字重子集化：400 约 10 字、700 约 119 字，两个 woff2 合计约 24 KB，存于 `vendor/fonts/`）
- **内联 SVG sprite**（无图标字体）
- **GitHub Pages** + `CNAME` 自定义域名 `owlman.cn`（`www.owlman.cn` 自动 301 到 apex）

## 目录结构

```
homepages/
├── index.htm              # 主页面（head + SVG sprite + 主体）
├── books.json             # 15 部作品（5 原创 + 10 翻译）
├── posts.json             # 10 篇博客文章
├── projects.json          # GitHub 近期项目（fetch_projects.py 生成）
├── projects.schema.json
├── feed.xml               # Atom feed（由 posts.json 生成）
├── sitemap.xml            # 站点地图（build_sitemap.py 生成，只含站内首页）
├── site.webmanifest       # PWA 配置
├── sw.js                  # Service Worker：网络优先 + 离线缓存
├── robots.txt
├── CNAME                  # owlman.cn
├── .gitattributes         # 构建产物按字节保存；源码/文档统一 LF
├── .nojekyll              # 关闭 GitHub Pages 的 Jekyll 处理
├── .github/workflows/     # CI：check.sh + 本地评估
├── .dsh/skills/update-recent-content/  # 项目级技能：更新近期文章/项目并发布
├── LICENSE                # MIT
├── README.md              # 本文件
├── MAINTENANCE.md         # 详细维护文档（设计约定、易踩坑、数据获取等）
├── css/
│   └── style.css          # 全部自定义样式（含深色模式覆写）
├── js/
│   └── main.js            # 主题切换 / 数据加载 / 滚动动画 / Tab 路由
├── data/
│   ├── project-overrides.json # 项目卡片展示层手工覆盖（按仓库名索引，可选）
│   ├── social-links.json  # 社交图标数据（驱动 Hero 图标条）
│   └── social-links.schema.json
├── img/
│   ├── me.png             # 头像原图（favicon / PWA 图标源）
│   ├── me-128.webp       # Hero 头像（128px，srcset 候选）
│   ├── me-256.webp       # Hero 头像（256px，srcset 候选）
│   ├── og-image.png       # OG / README 预览图
│   ├── icon-192.png       # PWA 图标
│   ├── icon-512.png       # PWA 图标
│   ├── icon-maskable-192.png # PWA maskable 图标
│   ├── icon-maskable-512.png # PWA maskable 图标
│   ├── apple-touch-icon.png
│   ├── favicon-16.png / favicon-32.png
│   └── books/             # 15 本封面（WebP，width 400px）
├── vendor/
│   ├── bootstrap/         # 按需构建产物：bootstrap.min.css + bootstrap.collapse.min.js
│   └── fonts/             # noto-serif-sc-{400,700}.woff2
└── tools/
    ├── fetch_posts.py     # 抓博客园 → posts.json
    ├── fetch_projects.py  # 抓 GitHub 近期仓库 → projects.json
    ├── build_content.py   # 把 books/posts/projects/social JSON 预渲染进 index.htm（--check）
    ├── play_owlman.py     # 综合校验（4 步）
    ├── build_feed.py      # 生成 feed.xml
    ├── build_sitemap.py   # 生成 sitemap.xml
    ├── build_jsonld.py    # 生成 JSON-LD Books 片段
    ├── sync_jsonld_posts.py # 用 posts.json 同步 JSON-LD BlogPosting 片段
    ├── subset_font.py     # 按实际渲染的衬线文本分字重下载 + 子集化
    ├── reindent_html.py   # 统一 index.htm 缩进（--check / --verify）
    ├── check.sh           # 预推送 / CI 校验（含生成物新鲜度与 Bootstrap 裁剪一致性）
    ├── check_bootstrap.py # 拦截「用了未打包的 Bootstrap 类」
    ├── bs-build/          # Bootstrap 按需构建源码（bs.scss / bs-js.js / bs-classes.txt）
    └── install-hook.sh    # 安装 pre-push git 钩子
```

## 快速开始

### 本地预览

推荐起静态服务（页面运行时仍会 fetch JSON 刷新内容，浏览器会拦截 `file://` 下的 fetch）：

```bash
python -m http.server 8000
# 然后访问 http://localhost:8000/
```

直接打开 `index.htm` 也能看到预渲染的作品、文章与社交图标（数据刷新与部分交互会因浏览器限制降级）。

### 开发依赖（可选）

```bash
pip install -r requirements-dev.txt    # jsonschema（check.sh / play_owlman.py 需要）
pip install requests                   # fetch_posts.py 依赖
pip install playwright                 # play_owlman.py 线上校验 / subset_font.py / reindent --verify 用，另需 playwright install chromium
pip install fonttools brotli           # subset_font.py 生成 woff2 用
```

只有**重建 Bootstrap 裁剪产物**时才需要 Node（页面本身不依赖 Node）：

```bash
cd tools/bs-build
npm install        # bootstrap / sass / esbuild
npm run build      # 产物直接写回 vendor/bootstrap/
```

### 安装 pre-push 校验钩子

clone 出新工作区后手动安装，让 `git push` 前自动跑 schema / 链接校验：

```bash
bash tools/install-hook.sh
```

> GitHub Actions（`.github/workflows/checks.yml`）会在 push / PR 时自动运行同一套校验，本地钩子只是提前反馈。

## 内容维护

| 任务 | 入口 |
| --- | --- |
| 同步博客园最新文章（含摘要） | `python tools/fetch_posts.py --summary` |
| 同步 GitHub 近期项目 | `python tools/fetch_projects.py`（默认取最近 6 个，排除站点自身与 profile 仓库） |
| 刷新首页预渲染内容 | `python tools/build_content.py`（`--check` 只校验不写入） |
| 新增 / 修改一本书 | 编辑 `books.json` + 封面 WebP，再跑 `build_jsonld.py --update` 与 `build_content.py` |
| 修改个人简介 / 技能 / 荣誉 | 直接编辑 `index.htm` 的 `#about` section |
| 修改社交链接 | 编辑 `data/social-links.json` |
| 修改联系邮箱 | 编辑 `index.htm` 联系区文案 |
| 重建 feed.xml | `python tools/build_feed.py` |
| 重建 sitemap.xml（只含站内首页） | `python tools/build_sitemap.py` |
| 同步文章 JSON-LD | `python tools/sync_jsonld_posts.py` |
| 整理 `index.htm` 缩进 | `python tools/reindent_html.py index.htm --verify`（改结构后跑，重排并校验 DOM 等价） |
| 重建 Bootstrap 裁剪产物 | `cd tools/bs-build && npm run build`（新增工具类/组件时先改 `bs.scss` / `bs-js.js`） |
| 一次校验所有生成物 | `bash tools/check.sh` |

字段语义、Tab 归属、易踩坑（豆瓣图床防盗链 / 深色模式默认 / 社交顺序等）详见 **[MAINTENANCE.md](./MAINTENANCE.md)**。

> 数据类改动建议顺序：改 JSON → `build_content.py` →（书籍）`build_jsonld.py --update` → `sync_jsonld_posts.py` → `build_feed.py` → `build_sitemap.py`。漏跑任一生成物都会被 `check.sh` 拦下。

> 项目级技能：直接说「更新近期文章」或「更新近期项目」，会使用 `.dsh/skills/update-recent-content/SKILL.md` 中的更新与发布流程。

## 工具脚本

| 脚本 | 作用 |
| --- | --- |
| `tools/fetch_posts.py` | 从博客园 `cnblogs.com/owlman/` 抓首页 10 篇，写 `posts.json` |
| `tools/fetch_projects.py` | 从 GitHub 公开仓库 API 抓取近期项目，合并 `data/project-overrides.json` 的展示层覆盖后写 `projects.json`（`--limit` / `--exclude` / `--dry-run`） |
| `tools/build_content.py` | 把 books/posts/projects/social JSON 预渲染进 `index.htm`（`--check` 校验新鲜度） |
| `tools/play_owlman.py` | 综合校验：JSON Schema / 文件存在性 / sitemap 合规性 / 线上 Playwright 抓取 |
| `tools/build_feed.py` | 从 `posts.json` 生成 `feed.xml`（Atom），`--check` 校验新鲜度 |
| `tools/build_sitemap.py` | 生成 `sitemap.xml`（只收录站内 URL），`--check` 校验新鲜度 |
| `tools/build_jsonld.py` | 从 `books.json` 生成 `index.htm` 的 Books JSON-LD 片段，`--check` 校验新鲜度 |
| `tools/sync_jsonld_posts.py` | 用 `posts.json` 同步 `index.htm` 的 BlogPosting JSON-LD 片段（保留历史条目，按 URL 去重） |
| `tools/subset_font.py` | 读取渲染后的衬线文本，按字重下载并子集化 Noto Serif SC（woff2） |
| `tools/check.sh` | 预推送 / CI 校验：schema / 封面 / JSON-LD / 预渲染 / feed / sitemap / 缩进 / Service Worker 预缓存 / Bootstrap 裁剪一致性 |
| `tools/reindent_html.py` | 统一 `index.htm` 缩进（tab；`--check` 只检查，`--verify` 重排后比对 DOM 等价，不等价回滚） |
| `tools/check_bootstrap.py` | 源码用到的 Bootstrap 类是否存在于裁剪产物、`data-bs-toggle` 是否指向已打包组件；`--rebuild-check` 另比对产物哈希 |
| `tools/bs-build/` | Bootstrap 按需构建（`bs.scss` 白名单工具类 + `bs-js.js` 只打包 collapse） |
| `tools/install-hook.sh` | 安装 pre-push 钩子（调用 `check.sh`） |

常用命令：

```bash
python tools/fetch_posts.py                    # 抓取首页 10 篇，直接覆盖 posts.json
python tools/fetch_posts.py --pages 2          # 抓前 2 页（按发布时间并集去重）
python tools/fetch_posts.py --summary          # 同时抓取每篇正文摘要（较慢，~10-15s）
python tools/fetch_posts.py --dry-run          # 只打印 JSON 到 stdout，不写文件

python tools/fetch_projects.py                 # 抓取 GitHub 近期项目，写 projects.json
python tools/fetch_projects.py --dry-run       # 只打印 JSON，不写文件

python tools/play_owlman.py --fetch            # 先 fetch_posts 再做综合校验
python tools/play_owlman.py --skip-live        # 只跑本地校验，不开浏览器

python tools/build_content.py                  # 数据变更后刷新首页预渲染内容
bash tools/check.sh                            # 一次跑完所有本地校验

python tools/subset_font.py --dry-run          # 只看字符统计，不下载
```

## 部署

- GitHub Pages（`gh-pages` 分支），`git push` 后自动部署
- 自定义域名 `owlman.cn`（通过 `CNAME` 文件绑定，不要删除）
- `www.owlman.cn` 作为 www 变体由 GitHub Pages 自动 301 重定向到 `owlman.cn`，TLS 证书同时覆盖 apex 与 www
- 每次 push / PR 由 `.github/workflows/checks.yml` 运行 `tools/check.sh` 与本地评估

```bash
git push origin gh-pages
```

## 设计约定（简版）

| 区块 | 字体 / 字号 |
| --- | --- |
| 区块标题 h2（`content-heading`） | 宋体 1.5rem |
| 子标题 h3/h4（`sub-heading`） | 宋体 1.1rem |
| 正文 | 黑体，行高 1.8，`max-width: 42em` 限宽 |

**颜色变量**（`css/style.css` 的 `:root`，深色 `[data-bs-theme="dark"]` 覆写）：

- `--tw-bg` / `--tw-surface`：背景
- `--tw-text` / `--tw-muted`：正文 / 弱化
- `--tw-accent` / `--tw-accent-light`：强调色（棕色系）
- `--tw-heading`：标题色

**主题**：优先级为「localStorage 手动选择 > 系统 `prefers-color-scheme` > 深色」，首屏内联脚本先定主题避免闪烁；未手动切换时跟随系统变化。

**交互**：入场动画、Hero 错峰、主题切换 0.4s 过渡、阅读进度条、回到顶部、Tab hash 路由。

**HTML 排版**：`index.htm` 统一 tab 缩进，属性续行多一级，`script` / `style` / 注释块内部原样保留。

完整设计规范与配色变量见 **[MAINTENANCE.md](./MAINTENANCE.md#关键设计约定)**。

## 已知限制

- **Bootstrap 是裁剪产物，加类前得先改构建源**：`vendor/bootstrap/` 由 `tools/bs-build/` 生成，新增 Bootstrap 工具类要补进 `bs.scss` 的 `$bs-keep-utilities` 再 `npm run build`；漏补会被 `check_bootstrap.py` 拦下（裁剪后也没有 `.btn` 基类，按钮统一用 `btn-accent` 系列）
- **预渲染内容需刷新**：修改 `books.json` / `posts.json` / `projects.json` / `data/social-links.json` 后要跑 `tools/build_content.py`，`check.sh` 会校验其新鲜度
- **GitHub 项目需手动同步**：`fetch_projects.py` 走 GitHub 公开 API，未设置 `GITHUB_TOKEN` 时每个 IP 每小时 60 次请求；它按 `pushed_at` 取最近 6 个非 fork、非归档仓库，默认排除 `homepages` 与 `owlman` 资料仓库。分类、中文简介、语言标签等展示层修正统一写进 `data/project-overrides.json`，不要手改 `projects.json`
- **字体会随内容漂移**：新增文章或修改 HTML 引入新的衬线文本字符时，需重跑 `tools/subset_font.py`（需要 Playwright + fonttools/brotli；脚本只统计实际用衬线字体的文本节点，并按 400 / 700 字重分别子集化）
- **feed.xml / sitemap.xml 需手动重建**：抓取文章后跑 `build_feed.py`；`sitemap.xml` 只收录站内首页，书籍/文章的外链按 sitemap 协议不再写入
- **文章摘要需额外请求**：`fetch_posts.py --summary` 会逐篇访问博客页面，10 篇约 10-15 秒
- **翻译 Tab 封面仍会在首屏加载**：隐藏的 `.tab-pane` 里的图片即使带 `loading="lazy"` 也会被浏览器提前请求；要彻底延后需在 Tab 激活后再挂载图片，会牺牲无 JS 时的翻译 Tab 封面

## 协议

本项目以 [MIT License](./LICENSE) 协议开源 —— Copyright (c) 2019-2026 owlman。

使用项目代码（包括样式、布局、脚本）时请保留版权声明。

## 联系

- E-mail: [jie.owl2008@gmail.com](mailto:jie.owl2008@gmail.com)
- 推特: [@lingjieowl](https://x.com/lingjieowl)
- 豆瓣: [owlman](https://www.douban.com/people/owlman/)
- 博客园: [owlman](https://www.cnblogs.com/owlman)
- GitHub: [owlman](https://github.com/owlman)
- Facebook: [jie.owlman](https://www.facebook.com/jie.owlman)

## 致谢

- [Bootstrap 5](https://getbootstrap.com/) — MIT
- [Simple Icons](https://simpleicons.org/) — CC0
- [Noto Serif SC](https://fonts.google.com/noto/specimen/Noto+Serif+SC) — SIL OFL 1.1
- [博客园](https://www.cnblogs.com/) — 内容来源
