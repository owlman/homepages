# 维护指南

本文档记录 MyHome (owlman.cn) 的结构、设计约定、关键决策与维护要点，供日后维护参考。

## 目录

1. [项目概览](#项目概览)
2. [目录结构](#目录结构)
3. [内容维护](#内容维护)
4. [关键设计约定](#关键设计约定)
5. [关键文件说明](#关键文件说明)
6. [Bootstrap 按需构建](#bootstrap-按需构建)
7. [社交图标顺序约定](#社交图标顺序约定)
8. [易踩坑点](#易踩坑点)
9. [数据获取小贴士](#数据获取小贴士)
10. [主要重构历史](#主要重构历史)
11. [评估工具](#评估工具)
12. [博客同步工具](#博客同步工具)
13. [字体子集化工具](#字体子集化工具)
14. [已知限制](#已知限制)

## 项目概览

**定位**：以"外链聚合"为核心的个人主页，定位为内容入口（博客、GitHub、出版书籍），非原创内容站。

**技术栈**：
- 纯静态站点（HTML5 + CSS3 + 原生 JS）
- Bootstrap 5.3.3（本地化，非 CDN）
- Simple Icons / Bootstrap Icons 风格 SVG（内联 sprite）
- Noto Serif SC 衬线字体（子集化 woff2，本地 `vendor/fonts/`，`display=swap`）
- GitHub Pages 部署 + CNAME 自定义域名

**特色**：
- 衬线体（标题）+ 黑体（正文）文人风格
- 深色模式为默认，可切换
- 响应式：移动端单列、桌面端主-侧栏
- 首页作品/文章/社交入口预渲染进 HTML（无 JS 抓取器也能读到）
- 页面运行零构建；数据变更后用 Python 脚本刷新预渲染内容
- `tools/check.sh` 统一校验 + GitHub Actions CI

## 目录结构

```
MyHome/
├── index.htm              # 主页（head + SVG sprite + 主体 + 预渲染内容）
├── books.json             # 作品数据（15 本著作）
├── posts.json             # 博客文章列表（来自博客园）
├── projects.json          # GitHub 近期项目（fetch_projects.py 生成）
├── projects.schema.json
├── data/project-overrides.json # 项目卡片展示层手工覆盖（按仓库名索引）
├── feed.xml               # Atom feed（build_feed.py 生成）
├── robots.txt             # 搜索引擎指令
├── sitemap.xml            # 站点地图（build_sitemap.py 生成，只含站内首页）
├── site.webmanifest       # PWA 配置
├── sw.js                  # Service Worker：网络优先 + 离线缓存
├── CNAME                  # 自定义域名 (owlman.cn)
├── .nojekyll              # 关闭 GitHub Pages 的 Jekyll 处理
├── .github/workflows/checks.yml  # CI：check.sh + 本地评估
├── .dsh/skills/update-recent-content/SKILL.md  # 项目级技能：更新近期文章/项目
├── css/
│   └── style.css          # 全部自定义样式（含深色模式覆写）
├── js/
│   └── main.js            # 主题切换 / 数据刷新 / 滚动动画 / Tab 路由
├── img/
│   ├── me.png             # 头像原图（JSON-LD image / favicon / PWA 图标源）
│   ├── me-128.webp       # Hero 头像（128px）
│   ├── me-256.webp       # Hero 头像（256px，srcset 2x）
│   ├── og-image.png       # OG / README 预览图
│   ├── books/             # 15 本封面（WebP 格式，width 400px）
│   ├── icon-192.png       # PWA 图标（从 me.png 生成）
│   ├── icon-512.png       # PWA 图标（从 me.png 生成）
│   ├── icon-maskable-192.png  # PWA maskable 图标（安全区内圆形头像）
│   ├── icon-maskable-512.png
│   ├── apple-touch-icon.png
│   ├── favicon-16.png
│   └── favicon-32.png
├── vendor/
│   ├── bootstrap/         # 按需构建产物，源码在 tools/bs-build/
│   │   ├── css/bootstrap.min.css
│   │   └── js/bootstrap.collapse.min.js
│   └── fonts/
│       ├── noto-serif-sc-400.woff2   # 子集化（tools/subset_font.py）
│       └── noto-serif-sc-700.woff2
├── data/
│   ├── social-links.json
│   └── social-links.schema.json
└── tools/
    ├── fetch_posts.py      # 从博客园抓取文章列表
    ├── fetch_projects.py   # 从 GitHub 抓取近期项目（--limit / --exclude / --dry-run）
    ├── build_content.py    # 把 JSON 数据预渲染进 index.htm（--check）
    ├── play_owlman.py      # 核心评估工具（schema / 封面 / sitemap / 线上渲染）
    ├── build_sitemap.py    # 生成 sitemap.xml（只含站内 URL，--check）
    ├── build_feed.py       # 从 posts.json 生成 feed.xml（--check）
    ├── build_jsonld.py     # 从 books.json 生成 JSON-LD Books 列表（--check）
    ├── sync_jsonld_posts.py # 用 posts.json 同步 JSON-LD BlogPosting 列表
    ├── subset_font.py      # 下载并子集化字体
    ├── reindent_html.py    # index.htm 缩进整理（--check / --verify）
    ├── check.sh            # 预推送 / CI 校验脚本
    ├── check_bootstrap.py  # Bootstrap 裁剪一致性检查
    ├── bs-build/           # Bootstrap 按需构建源码
    ├── install-hook.sh     # 安装 Git 钩子
    └── pre-push            # 预推送钩子模板
```

## 内容维护

### 新增 / 修改书籍

编辑 `books.json`：

```json
{
  "title": "书名",
  "url": "https://book.douban.com/subject/12345/",
  "type": "original" | "translation",
  "cover": "img/books/封面文件名.webp",
  "w": 400,
  "h": 580,
  "year": 2026
}
```

- `type` 决定归属"原创"还是"翻译" Tab
- `w`/`h` 用于保留图片原始宽高（防 CLS）
- `year` 是出版年份，会在封面右下角显示
- 封面必须本地化（豆瓣图床防盗链，**不可直接外链**）
- 顺序：每个 type 内按 year 倒序（最新在前）

封面获取方法：服务端带 Referer 下载到 `img/books/`，转 WebP（建议 quality 80，width ≤400）。

Tab 角标的数字会自动从 JSON 计数。

改完 `books.json` 后刷新生成物：

```bash
python tools/build_jsonld.py --update   # 覆盖 index.htm 的 Books JSON-LD
python tools/build_content.py           # 刷新首页预渲染的作品卡片
```

### 新增 / 修改博客文章

**推荐**：`python tools/fetch_posts.py` 一行从博客园 `cnblogs.com/owlman/` 抓取首页 10 篇文章，直接覆盖 `posts.json`。原理见 `tools/fetch_posts.py` 顶部 docstring。

```bash
python tools/fetch_posts.py            # 抓首页 10 篇，直接写 posts.json
python tools/fetch_posts.py --dry-run  # 只打印 JSON 到 stdout，不写文件（先看 diff）
python tools/fetch_posts.py --pages 2  # 抓首页 + 第 2 页（按 date 去重）
python tools/fetch_posts.py --url <URL>  # 自定义博客首页
python tools/fetch_posts.py --summary    # 同时抓取每篇文章的正文摘要（较慢但丰富卡片展示）
```

> 摘要清洗：`fetch_posts.py` 会把正文首段里的 Obsidian 标记（`[!NOTE]` 等 callout、`[[wiki 链接]]`）与 markdown 残留（`#` `*` `_`）清掉，并去掉开头的「笔记说明」套话，避免摘要里出现 `[[关于 AI 的学习路线图]]` 这类内部语法。

或者一次性"抓取 + 校验"：`python tools/play_owlman.py --fetch --skip-live` —— `play_owlman.py` 会先调用 `fetch_posts.py` 再跑 schema 校验。

抓完 `posts.json` 后，还要把新文章写进 `index.htm` 的 JSON-LD `BlogPosting` 列表（SEO 声明用；首页卡片已由 `build_content.py` 预渲染，运行时 `js/main.js` 会读 `posts.json` 刷新）：

```bash
python tools/sync_jsonld_posts.py           # 合并写入 index.htm
python tools/sync_jsonld_posts.py --dry-run # 只打印将要写入的条目
```

该脚本取 `posts.json` 最新文章 + `index.htm` 里已有的历史条目，按 URL 去重（`posts.json` 优先）后按日期降序重写，**不会**丢掉旧文章的 SEO 声明。

接着刷新其余生成物：

```bash
python tools/build_content.py   # index.htm 预渲染文章卡片
python tools/build_feed.py      # feed.xml
python tools/build_sitemap.py   # sitemap.xml（只有站内首页）
```

**手动维护**（仅在脚本失效时退回）：编辑 `posts.json`：

```json
{
  "title": "文章标题",
  "url": "https://www.cnblogs.com/owlman/p/12345",
  "date": "2026-07-08",
  "summary": "可选，文章卡片里显示的两行摘要"
}
```

`date` 必填，文章卡片会显示；`summary` 可选（有则卡片显示两行摘要，CSS 用 `-webkit-line-clamp: 2` 截断）。

### 同步 GitHub 近期项目

首页「近期项目」由 `projects.json` 驱动，使用 GitHub 公开仓库 API 生成（不是 Atom Activity 流）：

```bash
python tools/fetch_projects.py                 # 默认取最近 6 个非 fork、非归档仓库
python tools/fetch_projects.py --dry-run       # 先看将要写入的 JSON
python tools/fetch_projects.py --limit 8       # 调整展示数量
python tools/fetch_projects.py --exclude myebook  # 追加排除仓库
```

- 按 `pushed_at` 倒序；默认排除 `homepages`（本站）与 `owlman`（GitHub 个人资料仓库）
- 基础字段（API 自动生成）：`name`、`url`、`description`、`language`、`stars`、`date`；写入前通过 `projects.schema.json` 校验
- 展示层可选字段（来自 `data/project-overrides.json`，按仓库名索引）：`category`（卡片分类 chip）、`description_zh`（中文简介，优先于 GitHub 描述）、`language_label`（语言标签，优先于 GitHub 统计的主语言，用于修正 `HTML` / `Makefile` 等失真统计）；`fetch_projects.py` 写盘前合并这些覆盖字段，**不要直接手改 `projects.json`**
- 项目卡片按「分类 chip + 仓库名（衬线 700）+ 两行简介 + 语言/Star/最近推送日期」渲染；日期仅显示 `YYYY-MM-DD`，不写「更新」；简介预留两行高度，同排卡片元信息对齐；暗色模式元信息使用提亮灰色
- 注意 `.project-card-desc` 要用 `.project-card .project-card-desc` 提高优先级，否则会被 `.content-card p` 的 18px / 1.75 行高 / `margin-bottom: 1.5rem` 覆盖，导致简介与元信息间出现大空隙且同行错位
- 未设置 `GITHUB_TOKEN` 时公开 API 限额为每 IP 每小时 60 次；需要更稳定可在环境变量中配置 token
- 更新后运行 `python tools/build_content.py` 刷新首页卡片；`check.sh` 会校验 schema 和预渲染新鲜度

### 修改个人简介 / 荣誉 / 技能

直接编辑 `index.htm` 的 `#about` section（搜索 `个人简介`、`专长领域`、`曾获荣誉`）。

- 个人简介：单段文字（`max-width: 42em` 限制行长）
- 专长：用 `.skill-tag` 标签胶囊呈现
- 荣誉：用 `.timeline > li` 时间线，年份用 `<span class="timeline-year">` 强调

### 修改购买链接

> 2026-12 起：代表作卡片已改为「封面 + 标题」的 `.book-thumb` 网格，旧的 `.shop-badge`（异步社区 / 当当网 / 京东）购买徽章区与其样式一并移除，当前页面不含任何电商链接。

如需重新加入购买入口，请使用纯商品页链接：**京东链接必须去掉推广追踪参数**（`extension_id` / `jd_pop` / `abt`），只留商品页主体 `https://item.jd.com/<id>.html`，避免把联盟账号标识暴露到公开仓库的 commit 历史里。

### 修改联系区邮箱

联系区展示两个邮箱（QQ + Gmail）并列：
- QQ 邮箱：`owl2008@qq.com` + 国内 标签
- Gmail：`jie.owl2008@gmail.com` + 国际 标签

- 每个邮箱右侧有 `.contact-copy` 复制按钮：`data-copy` 保存邮箱地址，默认 `hidden`，`initEmailCopy()` 初始化后显示；无 JS 时自动隐藏
- `index.htm` 搜索 `contact-email` 修改对应 `<p>` 块；改邮箱时同步 `mailto:`、`data-copy`、`aria-label` 文案，并保留 `#copyStatus`（`aria-live`）状态区

### 修改社交链接

**Hero 图标条由数据驱动**：[`data/social-links.json`](data/social-links.json) 是唯一数据源，`js/main.js` 的 `renderSocial()` 渲染，`tools/build_content.py` 预渲染到 `index.htm` 的 `#hero-social`。顺序由 JSON 决定：推特 → GitHub → QQ 邮箱 → 豆瓣 → Facebook → RSS（RSS 指向站内 `/feed.xml`，`external: false`）。

侧栏「网际存在」是带用途说明的手写文字链接（当前：推特 → 豆瓣 → 博客园 → GitHub），新增社交平台时这里也要手动补。联系区不再放图标条，只展示两个邮箱和复制按钮。

图标定义在 SVG sprite 顶部（搜索 `<svg xmlns`）。新增图标：到 simple-icons CDN 下载对应 `.svg`，提取 `<path d="...">` 内联为 `<symbol id="i-xxx">`。

## 关键设计约定

### 字体

- **标题（`.content-heading` h2 / `.sub-heading` h3/h4）**：`var(--font-serif)` = `Noto Serif SC` → `Source Han Serif SC` → `Songti SC` → `STSong` → `SimSun` → Georgia → serif
- **正文**：`var(--font-sans)` = `Noto Sans SC` → `PingFang SC` → `Microsoft YaHei` → `Helvetica Neue` → Arial → sans-serif

字体已本地化为子集 woff2：700 字重 preload，400 字重按需加载；`tools/subset_font.py` 用无头浏览器按实际渲染的衬线文本分字重收集字符（400 只覆盖 `.sidebar-quote` 等小字，700 覆盖标题 / 数字 / 文章标题），正文与文档字符不会进入子集。当前 400 约 10 字、700 约 119 字，合计约 24 KB。

### 颜色变量

`style.css` 的 `:root` 定义浅色变量；`[data-bs-theme="dark"]` 覆写深色。**深色为默认**（首次访问即深色），用户切换后会存 localStorage。

主题优先级（`index.htm` 首屏内联脚本 + `js/main.js` 共同实现）：
1. localStorage `owlman-theme`（用户手动选择，优先级最高）
2. 系统 `prefers-color-scheme`（light / dark）
3. 兜底：深色

系统主题为浅色时首屏即为浅色；用户未手动切换时，系统主题变化会实时跟随（`matchMedia` 的 `change` 事件）。首屏内联脚本在 CSS 之前设置 `data-bs-theme`，避免深浅色闪烁。

主要变量：
- `--tw-bg` / `--tw-surface`：背景
- `--tw-text` / `--tw-muted`：正文 / 弱化
- `--tw-accent` / `--tw-accent-light`：强调色（棕色系）
- `--tw-heading`：标题色
- `--tw-border` / `--tw-code-bg`：边框 / 代码块背景

### 间距

- `section` 上下 padding 3rem
- `content-card` padding 2rem
- 区块标题 `.content-heading`：宋体 1.5rem，无下边框（已移除）
- 区块子标题 `.sub-heading`：宋体 1.1rem，`margin-top: 1.5rem; margin-bottom: 1rem`
- 段落行高 1.8，`.content-card p` 限宽 `max-width: 42em`

### 交互

- **入场动画**：`section` 滚动到视口时渐入（IntersectionObserver）
- **Hero 入场**：元素依次上滑（CSS `@keyframes`，0.1s/0.2s/.../0.6s 错峰）
- **主题切换**：CSS `transition` 0.4s 颜色过渡；默认跟随系统，用户手动切换后以用户选择为准
- **滚动**：CSS `scroll-behavior: smooth`，section 有 `scroll-margin-top: 70px` 防 sticky 导航遮挡
- **阅读进度条**：顶部 3px 渐变细线（`#readingProgress`）
- **回到顶部**：滚动 > 400px 时显示；页脚进入视口后收起，避免遮挡页脚链接
- **触控目标**：移动端导航按钮、主题按钮、Hero 社交、侧栏/页脚链接、联系邮箱与复制按钮、回到顶部均不小于 44px
- **Tab hash 路由**：URL `#works-original` / `#works-translation` 直接激活对应 Tab
- **只给可点击元素加 hover**：`.skill-tag`（专长标签）、`.interest-icon`（兴趣图标）都是静态展示，不要加 hover 变色 / 缩放，否则用户会以为能点
- **移动端文章折叠**：`#posts-grid` 在 ≤767.98px 只显示前 5 篇（`posts-collapsed` 用 `:nth-child(n + 6)` 隐藏），`#postsMore` 按钮文案由 JS 注入为「展开其余 N 篇」，点击展开后按钮自行隐藏；桌面端按钮始终隐藏（`.posts-more-wrap` 默认 `display:none`）

## Bootstrap 按需构建

`vendor/bootstrap/` 里的两个文件不是官方 dist 原件，而是 `tools/bs-build/` 的按需构建产物：

| 文件 | 内容 | 原 dist | 现在 |
|---|---|---|---|
| `css/bootstrap.min.css` | grid + containers + nav/navbar + type/reboot/helpers + 精简 utilities | 227.4 KB（gzip 30.3） | 83.7 KB（gzip 12.2） |
| `js/bootstrap.collapse.min.js` | 只打包 collapse（移动端导航展开），tabs 由 `js/main.js` 自己实现 | 78.8 KB bundle（gzip 23.3） | 18.2 KB（gzip 6.1） |

未引入：tables / forms / buttons / dropdown / modal / offcanvas / carousel / accordion / tooltip / popover / alert / badge / card / progress / list-group / breadcrumb / pagination / spinner / toast / placeholder 等。

### 重建

```bash
cd tools/bs-build
npm install          # 首次
npm run build        # sass 编译 bs.scss + esbuild 打包 collapse
```

产物直接写到 `vendor/bootstrap/`，页面侧仍然零构建。

### 新增样式类时

- **新增 Bootstrap 工具类**（如 `text-muted`、`mt-5`、`border`）：先在 `tools/bs-build/bs.scss` 的 `$bs-keep-utilities` 里补上对应 utility 键（或放开某个组件 import），再 `npm run build`；
- **新增交互组件**（如 modal、dropdown）：在 `tools/bs-build/bs-js.js` 里 `import` 对应模块，`bs.scss` 里 `@import` 对应组件样式，再重建；
- `tools/check_bootstrap.py` 会拦住两类事故：源码用了未打包的类（静默失效）、`data-bs-toggle` 指向未打包组件。它已接入 `tools/check.sh`，带 `--rebuild-check` 时还会比对入库产物与源码哈希。

### 约束

- `tools/bs-build/node_modules/` 不入库（`.gitignore`）；
- 官方 dist 原件备份在 `out/bs-orig/`（本地，未入库），需要回滚或对比时取用；
- 裁剪后**没有** `.btn` 基类，按钮一律用 `css/style.css` 里的 `btn-accent` / `btn-outline-accent` / `btn-outline-surface`。


## 关键文件说明

### `index.htm`

- `<head>`：SEO meta、OG、Twitter Card、JSON-LD（Person + 15 Books + BlogPosting）、Bootstrap CSS、style.css
  - 首屏内联脚本：加 `js` class + 按「localStorage > prefers-color-scheme > 深色」设置 `data-bs-theme`（避免闪烁）；`main.js` 未在 2 秒内启动时移除 `js` class，避免 `.js .reveal` 把整页藏住
  - `<noscript><style>`：无 JS 时直接展示两个作品分类面板
- `<body>` 开头：阅读进度条 `<div id="readingProgress">`
- SVG sprite：所有图标内联（`<symbol id="i-xxx">`），通过 `<use href="#i-xxx">` 引用
- 主体结构：
  - `<header>`：sticky 导航（锚点：#about / #works / #posts / #projects / #contact）+ 主题切换 + 移动汉堡菜单
  - `<section class="hero" id="top">`：Hero 首屏
  - `<main>`：#about（简介+侧栏） / #works（作品） / #posts（文章） / #projects（近期项目） / #contact（联系）
  - `<button id="backToTop">`：回到顶部
  - `<footer>`：快速锚点 + 版权
- 预渲染内容：#hero-latest、#hero-social、#tab-original-grid、#tab-translation-grid、#posts-grid、#projects-grid 的初始 HTML 由 `tools/build_content.py` 生成，不要手改（`check.sh` 会校验）
- `<script>`：bootstrap.collapse.min.js（按需构建）→ main.js

### `css/style.css`

组织顺序：变量 → 基础样式 → 响应式 → 导航 → Hero → 区块 → 时间线 → 技能 → 文章 → 联系 → 回到顶部 → 页脚 → 滚动动画。

每节有 `/* ---------- */` 注释，便于定位。

### `js/main.js`

IIFE 形式，关键函数：
- `readStoredTheme()` / `storeTheme()`：try/catch 封装 localStorage，读写异常不影响页面初始化
- `getPreferredTheme()`：返回 localStorage 中的手动选择，否则跟随系统 `prefers-color-scheme`，兜底深色
- `systemTheme()`：读取系统深浅色偏好
- `applyTheme()`：切换 `data-bs-theme`，同步主题按钮 `aria-label` 与 `theme-color`
- `loadBooks()` / `loadPosts()` / `loadProjects()`：fetch JSON + 渲染；失败时保留预渲染内容
- `renderHeroLatest(posts)`：用最新一篇文章更新首屏「最近更新」入口（系列名去掉，只显示主题与日期）
- `renderSocial()`：读取社交 JSON 渲染 Hero 图标条，并写入 `aria-label` 与 `title`
- `updateJsonLd(books)`：从 `books.json` 动态覆盖 JSON-LD Book 实体（消除 HTML 硬编码双源）
- `initBackToTop()`：滚动 > 400px 显示，页脚进入视口时收起；`initEmailCopy()` / `copyText()`：邮箱复制按钮与 `aria-live` 反馈
- `initReveal()` / `initReadingProgress()` / `initTabs()` / `initNavScrollspy()`：交互初始化（Tab 支持左右方向键、Home / End；scrollspy 按滚动位置高亮当前 section 并设置 `aria-current`）
- `registerServiceWorker()`：http(s) 下注册 `sw.js`（`file://` 跳过）
- 初始化完成后设 `window.__owlmanBooted = true`，与 head 内联脚本的 2 秒兜底配合

### `sw.js`

Service Worker：只处理同源 GET，网络优先；在线请求成功时写入缓存，离线回退缓存，导航请求兜底 `./index.htm`；带 `?v=` 的 CSS/JS 离线时会回退匹配预缓存的无查询路径；`PRECACHE` 预缓存页面核心资源与 15 张封面。`tools/check.sh` 会校验 `PRECACHE` 中文件都存在且所有 `img/books/*.webp` 都已列入（新增封面后记得同步）。缓存名为 `owlman-static-v1`，修改预缓存清单或离线策略时同步 bump 版本。

### `books.json` / `posts.json` / `projects.json`

- books 按 type 过滤（original/translation）
- posts 直接渲染
- projects 由 `tools/fetch_projects.py` 从 GitHub 仓库 API 生成，按最近推送日期展示 6 张项目卡
- 加载失败时控制台会报错，页面保留 `build_content.py` 生成的预渲染内容

## 社交图标顺序约定

**数据源**：`data/social-links.json` 是社交图标的唯一数据源；`js/main.js` 的 `renderSocial()` 在运行时刷新 Hero（`#hero-social`），`tools/build_content.py` 负责把同一份数据预渲染进 `index.htm`。修改顺序只需编辑该 JSON，再跑 `python tools/build_content.py`，不要手改 `index.htm` 里的图标条。

> 2026-12 起：联系区的重复图标条（`#contact-social`）已删除，社交入口唯一化——图标只在 Hero 出现，侧栏「网际存在」保留带文字说明的链接（便于说明用途），联系区改为一句引导文案。

**图标顺序**（由 JSON 决定）：
1. 推特
2. GitHub
3. QQ 邮箱（mailto）
4. 豆瓣
5. Facebook
6. RSS 订阅（指向站内 `/feed.xml`，`"external": false`，不加 target="_blank"）

> 2026-12 起：微博、码云两个平台已下线，相关入口（Hero 图标、侧栏「网际存在」、JSON-LD `sameAs`、README 联系列表）一并移除，对应的 `i-weibo` / `i-gitee` symbol 与 CSS/JS 死代码已清理。

Gmail 不在图标列表（已用文字邮箱地址 + 标签在联系区独立展示）。

> RSS 另有一处文字入口：页脚快速导航「RSS」链接（`<a href="/feed.xml" type="application/rss+xml">`），同时 `<head>` 里有 `<link rel="alternate" type="application/rss+xml">`，供阅读器自动发现。

新增条目：到 simple-icons CDN 下载对应 `.svg`，提取 `<path d="...">` 内联为 `<symbol id="i-xxx">`，再在 `data/social-links.json` 加一项（id 必须与 symbol 一致）。

## 侧栏外链图标约定

侧栏「常逛的社区」的 5 个外链（异步社区 / 哔哩哔哩 / YouTube / CSDN / 知乎）统一用 `#i-external`（Bootstrap Icons `box-arrow-up-right`），表示「点了会离开本站」。
这几项是跳转、不是折叠，历史上一度误用 `#i-chevron-right`，会让用户以为可以展开下级菜单。

## 易踩坑点

1. **豆瓣图床防盗链**：**不可** 直接在 `<img src="https://img.doubanio.com/...">` 外链，403。必须下载到本地 `img/books/`。
2. **外站链接**：`target="_blank"` 必加 `rel="noopener noreferrer"`。
3. **头像/favicon**：源文件是 `me.png`，favicon 系列（16/32/180/192/512）必须**用 Pillow 从 me.png 重新生成**，否则浏览器标签页与实际头像不一致。
4. **深色模式默认**：主题优先级为「localStorage 手动选择 > 系统 prefers-color-scheme > 深色」。首次访问若系统为浅色则直接浅色；用户手动切换后以手动选择为准（localStorage key：`owlman-theme`）。如需重置，清除 localStorage 即可。
5. **GitHub Pages 部署**：gh-pages 分支，push 后自动部署。
6. **CNAME 文件**：保持 apex `owlman.cn`（不要写 `www.`）；GitHub Pages 以 apex 为主域时会自动把 `www.owlman.cn` 301 重定向到 apex，并为 apex + www 签发证书。删除 CNAME 会导致域名失效。
7. **CSS / JS 缓存与版本参数**：`index.htm` 引用 `css/style.css?v=...` 与 `js/main.js?v=...`，改样式或脚本后同步更新版本号（当前 `20261222e`），避免出现新 HTML 配旧 CSS 的错配；浏览器缓存异常时硬刷新（Ctrl+F5）或给页面加查询参数强制重载。
8. **联系区分隔线**：用 `border-top` 不用 `::before + position: absolute`（后者在 `inline-flex` 父元素中会出现 60% 宽度居中偏移问题）。
9. **社交图标顺序**：社交图标只在 Hero 渲染一处（`#hero-social`），数据源是 `data/social-links.json`，改完跑 `python tools/build_content.py`；侧栏「网际存在」是手写文字链接，若新增社交账号两处都要补。两处顺序目前不同：Hero 按使用频率（推特 → GitHub → QQ 邮箱 → 豆瓣 → Facebook → RSS），侧栏按内容价值（推特 → 豆瓣 → 博客园 → GitHub）。侧栏「分享本页」区块与 `initShareLinks()` 已于 2026-12 移除，页面不再提供分享入口。
10. **`tools/check.sh` 跳过项**：未安装 `jsonschema` 时，schema 校验会显示 `[SKIP]`；未安装 `tools/bs-build/node_modules` 时，Bootstrap 产物哈希校验也会显示 `[SKIP]`（CI 会完整安装）。新工作区先 `pip install -r requirements-dev.txt`、必要时 `cd tools/bs-build && npm ci` 再跑 `check.sh` 才能完整生效。
11. **`index.htm` 缩进规范**：全文统一 **tab 缩进**；属性续行比标签首行多一级；`<script>` / `<style>` / HTML 注释块内部原样保留。改动 HTML 结构后可用 `python tools/reindent_html.py index.htm --verify` 统一排版（重排后自动比对重排前后的 DOM，不等价则回滚；脚本幂等，已规范时直接跳过），`--check` 只检查不写入，已接入 `check.sh`。
12. **预渲染与生成物**：`#hero-latest` / `#hero-social` / 两个作品网格 / `#posts-grid` 的初始 HTML 由 `build_content.py` 生成；改 `books.json` / `posts.json` / `data/social-links.json` 后必须重跑，否则 `check.sh` 报错。JSON-LD Books 用 `build_jsonld.py --update`，BlogPosting 用 `sync_jsonld_posts.py`，feed / sitemap 分别用 `build_feed.py` / `build_sitemap.py`。

## 数据获取小贴士

### 书籍封面（服务端下载 + 转换）

```powershell
$headers = @{Referer="https://book.douban.com/"; UserAgent="Mozilla/5.0"}
Invoke-WebRequest "https://img.doubanio.com/view/subject/l/public/s<id>.jpg" `
  -OutFile "img/books/<id>.jpg" -Headers $headers
```

```python
# 转 WebP、限宽 400
from PIL import Image
im = Image.open("img/books/<id>.jpg").convert("RGB")
w, h = im.size
if w > 400:
    h = round(h * 400 / w); w = 400
    im = im.resize((w, h), Image.LANCZOS)
im.save("img/books/<id>.webp", "WEBP", quality=80, method=6)
```

### 出版年份（批量）

```powershell
$ids = @(10483528, 11580452, 21372235, ...)
foreach ($id in $ids) {
  $html = Invoke-WebRequest "https://book.douban.com/subject/$id/" -UserAgent $ua
  $year = if ($html.Content -match "(\d{4})[-/]\d{1,2}[-/]\d{1,2}") { $matches[1] }
  Write-Output "$id => $year"
}
```

### 文章日期

`博客园` 列表页不显示日期，需访问每篇文章页，正文前有 `20\d{2}-\d{2}-\d{2}` 格式。

## 主要重构历史

| 日期 | 改动 |
|------|------|
| 2019-2022 | 原版（无依赖，纯 HTML+CSS） |
| 2026-07 | Bootstrap 5 重构响应式布局 |
| 2026-07 | 全面设计重构：Hero / 衬线体 / 时间线 / 作品墙 / 文章 / 联系 |
| 2026-07 | 技术优化：本地化 Bootstrap / SVG sprite / 字体优化 / SEO / JSON-LD / WebP |
| 2026-07 | 交互增强：深色模式 / 滚动动画 / 阅读进度 / 回到顶部 / Tab hash 路由 |
| 2026-07 | 头像从 owl.png 改为 me.png（人像） |
| 2026-07 | 深色模式设为默认 |
| 2026-07 | 作品封面加出版年份徽章 + 正文阅读宽度优化 |
| 2026-07 | favicon 重新生成自 me.png |
| 2026-07 | QQ 邮箱加入社交图标首位 |
| 2026-07 | 联系区双邮箱并列（国内/国际 标签） |
| 2026-07 | 社交图标顺序统一（Hero 与联系区一致） |
| 2026-07 | 修复联系我标题下方横线歪斜（border-top 替代 ::before） |
| 2026-07 | 移除一级标题下边框（更简洁） |
| 2026-07 | 新增 MAINTENANCE.md 维护指南 |
| 2026-07 | 引入 books.schema.json / posts.schema.json 校验数据 |
| 2026-07 | 社交图标改由 data/social-links.json 数据驱动（消除两处硬编码） |
| 2026-07 | 修复 about 侧栏多余 `</ul>` 闭合 |
| 2026-07 | 统一书籍封面命名（OpenClaw 改为豆瓣 ID `38549104.webp`） |
| 2026-07 | 引入 `tools/play_owlman.py` 作为项目专用评估工具（Playwright 抓取 + JSON Schema 校验 + 报告输出） |
| 2026-07 | 引入 `tools/fetch_posts.py` 抓取博客园首页同步 `posts.json`，`play_owlman.py --fetch` 一键串起抓取+校验 |
| 2026-07 | 代表作新增京东购买链接（异步社区 → 当当网 → 京东，后于 2026-12 随旧卡片布局移除） |
| 2026-07 | 清理 `.gitignore` Eclipse/JDT/CDT 模板残留，仅保留项目相关条目 |
| 2026-07 | 引入 `tools/build_sitemap.py` 从 books/posts 合成 sitemap.xml（26 URL），`play_owlman.py` 内建一致性校验 |
| 2026-07 | 引入 `tools/build_jsonld.py` 从 books.json 生成 JSON-LD Books 列表（消除 15 本书的双源 drift），`check.sh` 加校验 |
| 2026-12 | 同步博客园最新 10 篇（2026-07-01 ~ 2026-12-05）；新增 `tools/sync_jsonld_posts.py` 同步 `index.htm` 的 JSON-LD `BlogPosting` 列表（合并历史条目、按 URL 去重） |
| 2026-12 | P1 批次：文章卡片加摘要（`fetch_posts.py --summary` + 摘要清洗）、社交入口唯一化（图标只在 Hero）、清理 `.book-cover`/`.shop-badge`/`.book-desc`/`.contact-social` 等死 CSS、Hero 首屏压缩、代表作封面填满列宽 |
| 2026-12 | P2 批次：主题跟随系统深浅色（localStorage > prefers-color-scheme > 深色，首屏内联脚本防闪烁）、RSS 订阅入口（Hero 图标 + 页脚链接）、`index.htm` 全量缩进整理（统一 tab，DOM 等价校验） |
| 2026-12 | 首页可用性修复：`.reveal` 默认可见（仅 `.js` 环境隐藏）、新增 `@media print` 打印样式（白底、隐藏导航/骨架屏、展开入场动画）、分享链接改为运行时注入当前 URL（twitter.com → x.com）、Hero 统计条改竖线分隔与三列网格、移动端侧栏资料改两列栅格并保留「分享本页」入口 |
| 2026-07 | 字体本地化：Noto Serif SC 子集化到 633 CJK + 52 Latin 字符，woff2 存放 `vendor/fonts/`，告别 Google Fonts CDN |
| 2026-12 | 第二轮改进：正文行长收到 42em；触控目标统一 44px（导航/主题按钮/Hero 社交）；顶栏新增 RSS 入口；侧栏资料小标题改 `<p>`（消除 h4 跳级）、正文区保持 h3；移动端主栏在前、侧栏在后；联系区双邮箱改三列网格对齐；Hero 头像改 `me-128/256.webp` + srcset；页脚年份去掉 `document.write`；Hero 渐变与强调色变量化（浅色模式与导航同色、对比度达标）；字体只预加载 700 字重 |
| 2026-12 | 「联系我」区邮件行改为「图标 + 邮箱/标签组」两列网格，标签紧跟各自邮箱右侧 0.6rem，消除 Gmail 长邮箱与「国际」标签 0px 贴边（原三列共享列宽导致）；标签不再跨行垂直对齐 |
| 2026-12 | 侧栏「网际存在」GitHub 移到第四位（推特 → 豆瓣 → 博客园 → GitHub），README 联系列表同步 |
| 2026-12 | 侧栏「网际存在」调整：博客改名博客园、豆瓣提到第二位并改为「书评影评」、推特用途说明改为「日常分享」（README 联系列表同步） |
| 2026-12 | 社交入口精简：删除微博、码云；X 前置为第一位、GitHub 第二位（Hero 图标 / 侧栏「网际存在」/ JSON-LD `sameAs` / README 同步）；删除侧栏「分享本页」区块与 `initShareLinks()`；联系区删除「可在网际存在中找到我」的引导文案 |
| 2026-07 | 修复 HTML skill-tag 与 JSON-LD knowsAbout 字面不一致（`AI / Agent` → `AI 与 Agent`） |
| 2026-07 | 视觉改善：Hero 渐变分离 / 骨架屏 / 跳过链接 / 统计数字强化 / Tab 过渡 / 字体预加载 / 侧边栏图标 / 完善 reduced-motion |
| 2026-07 | 工程改善：theme-color 统一 / og:image 尺寸 / 文章按钮去内联样式 / 代表作双列 / JSON-LD 动态注入 / CSS 过渡变量 DRY |
| 2026-07 | `posts.schema.json` 新增 `summary` 可选字段；`fetch_posts.py` 新增 `--summary` 摘要抓取 |
| 2026-07 | 新增 `tools/build_feed.py` 从 posts.json 生成 Atom feed（`feed.xml`） |
| 2026-12 | 第八轮：深色模式 Hero 提亮（`#1b1f25 → #262b34`，导航同色）并加 1px 内阴影高光，解决首屏与正文糊成一片；移动端近期文章只展示 5 篇 + 「展开其余 N 篇」；侧栏「常去社区」chevron 换外链箭头；「联系我：」去冒号；Hero 第三项统计改「20 / 年从业」与其他两项结构一致；移除 `.skill-tag`/`.interest-icon` 的 hover 反馈；文章标题「系列名：主题」拆成 chip + 主题 |
| 2026-12 | Bootstrap 按需构建：`tools/bs-build`（sass + esbuild）只打包 grid / nav / navbar / collapse 与用到的工具类，CSS 227.4→83.7 KB（gzip 30.3→12.2）、JS 78.8→18.2 KB（gzip 23.3→6.1），四视图逐像素零差异；配套 `tools/check_bootstrap.py` 拦截未打包类与 `data-bs-toggle` 指向缺失组件 |
| 2026-12-16 | 稳定性与工程化：localStorage 访问加 try/catch + `.js/.reveal` 2 秒兜底，避免存储不可用时整页主体不可见；新增 `tools/build_content.py` 把作品/文章/社交数据预渲染进 `index.htm`（无 JS 抓取与 `file://` 也有内容，fetch 失败保留静态内容）；sitemap 改为只收录站内 URL；`check.sh` 修正 schema 路径、`set -e` 吞错误、Bootstrap 跳过却报通过，并新增生成物新鲜度/缩进校验；修复 `build_jsonld.py` 在 BlogPosting 后改写时丢失尾逗号导致 JSON-LD 非法、硬编码 15 本书；`play_owlman.py` 延迟导入 Playwright；`fetch_posts.py` 摘要不再以逗号截断；新增 GitHub Actions CI 与 `.nojekyll`；清理重复 schema 与 `img/icons/` 死资源；文档同步 |
| 2026-12-16 | 后续优化：字体改为按实际渲染的衬线文本分字重子集化（约 468 KB → 24 KB）；新增 PWA maskable 图标与 `sw.js`（网络优先 + 离线缓存，封面纳入预缓存）；导航 scrollspy 改为滚动位置计算并加 `aria-current`；CI action 升级到 Node 24 版本 |
| 2026-12-22 | 设计打磨：首屏新增「最近更新」文章入口并补社交图标 `title`；侧栏社区区改名「常逛的社区」并说明平台首页入口；联系区文案聚焦技术写作/翻译/AI Agent，新增邮箱复制按钮与 `aria-live` 反馈；移动端侧栏/页脚/联系链接/导航按钮/回到顶部触控目标补到 44px，回到顶部在页脚进入视口时收起；作品封面标题提级、年份徽章弱化 |
| 2026-12-22 | 「最近更新」改为衬线标题 + 无衬线小标签 + 箭头，链接显式处理 `:link/:visited` 为白色；CSS/JS 引用加 `?v=20261222` 版本参数，SW 离线匹配忽略查询串 |
| 2026-12-22 | 去掉侧栏「常逛的社区」下方的说明文字与对应 `.sidebar-note` 样式 |
| 2026-12-22 | 从侧栏「常逛的社区」移除博客园（个人博客园入口仍保留在「网际存在」） |
| 2026-12-22 | 新增「近期项目」区块：接入 GitHub 公开仓库 API，生成 `projects.json`（默认最近 6 个项目，排除本站与 profile 仓库），预渲染项目卡片并加入导航/页脚 |
| 2026-12-22 | 新增项目级技能 `update-recent-content`（`.dsh/skills/update-recent-content/SKILL.md`），沉淀近期文章与近期项目的抓取、刷新、校验、提交发布流程 |
| 2026-12-22 | 近期项目卡片打磨：新增 `data/project-overrides.json` 展示层覆盖（分类 chip / 中文简介 / 语言标签）；日期去掉「更新」、简介预留两行并修复 `.content-card p` 优先级覆盖导致的错位、暗色 meta 提亮；项目名改为衬线字体；版本号 `20261222d` |
| 2026-12-22 | 近期项目简介字号由 `0.9rem` 调大到 `1rem`（16px）；精简 Tetris 中文简介，桌面单行展示且移动端两行内完整显示；版本号 `20261222e` |

## 评估工具

`tools/play_owlman.py` 是本项目的专用评估工具，四步校验一次完成：

1. **JSON Schema 校验**：`books.json`、`posts.json`、`data/social-links.json` 必须通过各自的 schema。
2. **文件存在性校验**：`books.json` 中 `cover` 字段指向的图片必须真实存在。
3. **sitemap 合规性**：`sitemap.xml` 的 `<loc>` 必须全部属于 `owlman.cn` 且包含首页（外站的作品/文章链接按协议不收录）。
4. **Playwright 抓取线上版**：访问 `https://owlman.cn/`，渲染后输出 Markdown 摘要 + 全页截图，便于发现仅在运行时显现的问题。

默认输出落在项目内 `out/`（`out/render.md` 与 `out/full.png`），可用 `--output-dir` 改写：

```bash
python tools/play_owlman.py --output-dir out
```

加 `--fetch` 会先调用 `tools/fetch_posts.py` 同步博客园数据再校验；`--skip-live` 只跑本地校验、不开浏览器，且不需要安装 Playwright（Playwright 改为在 `render_live()` 内延迟导入）。脚本结束会在 stdout 给出汇总表；任何 schema 校验失败都会以非 0 退出码报错。

## 博客同步工具

`tools/fetch_posts.py` 是博客园文章列表的同步工具。从 `https://www.cnblogs.com/owlman/` 抓取首页（或前 N 页）文章，按发布时间降序排列，生成符合 `posts.schema.json` 的 JSON，默认直接覆盖 `MyHome/posts.json`。

内部解析策略：

- 标题 + URL：`<a class="postTitle2 ..." href="...">...</a>`，去标签后 trim 空白
- 日期：`posted @ YYYY-MM-DD HH:MM`（cnblogs footer 行内），只取日期部分
- 分页：`?page=N`，按 URL 去重合并
- 写文件前过一遍 `jsonschema.validate()`，失败不写

依赖 `requests`（环境装一下即可）。一次命令等价于原来手工粘贴标题/URL/日期的流程。

## 字体子集化工具

`tools/subset_font.py` 管理 Noto Serif SC 本地字体。

**原理**：用 Playwright 加载 `index.htm`，遍历文本节点，按 `getComputedStyle()` 的 font-family / font-weight 分别收集真正使用衬线字体的字符（400 / 700），再向 Google Fonts API v1 的 `text=` 参数按字重请求子集，转 woff2 存 `vendor/fonts/`。正文黑体文字、README / MAINTENANCE 等文档字符不会进入子集。

**依赖**：`pip install requests playwright fonttools brotli` 且 `playwright install chromium`。

**触发条件**：新增文章或修改 HTML 引入了新的衬线文本字符时，需要重跑。`js/main.js` 动态渲染的后台文章标题与预渲染 HTML 中一致，改数据后先跑 `build_content.py` 再重建字体。

```bash
python tools/subset_font.py              # 下载 + 子集化
python tools/subset_font.py --dry-run    # 只看字符统计
```

字体引用在 `css/style.css` 顶部的 `@font-face`，指向 `vendor/fonts/noto-serif-sc-{400,700}.woff2`。`index.htm` 已移除 Google Fonts CDN 的 `<link>` 和 `preconnect`。

## 已知限制

- **Noto Serif SC 已本地化**：`tools/subset_font.py` 按实际渲染的衬线文本分字重从 Google Fonts 下载子集，转 woff2 存放于 `vendor/fonts/`（400 约 10 字、700 约 119 字，合计约 24 KB）。`style.css` 顶部 `@font-face` 引用本地路径，`index.htm` 不引入 Google Fonts CDN
- **字体会随内容增加而漂移**：若新增文章或修改 HTML 引入了新的衬线文本字符，需先跑 `build_content.py` 再跑 `python tools/subset_font.py` 更新字体（依赖 Playwright + fonttools/brotli；正文黑体文字与 README / MAINTENANCE 等文档字符不会进入子集）
- **Service Worker 离线缓存**：在线时网络优先，离线时使用上次成功缓存的资源；首次访问需等待 SW 安装完成。修改 `PRECACHE` 或离线策略时要同步 bump `CACHE_NAME`
- **首页预渲染内容需刷新**：修改 `books.json` / `posts.json` / `projects.json` / `data/social-links.json` 后要跑 `tools/build_content.py`，否则 `tools/check.sh` 会失败
- **GitHub 项目需手动同步**：`tools/fetch_projects.py` 使用 GitHub 公开 API，未设置 `GITHUB_TOKEN` 时每 IP 每小时 60 次请求；数据更新后需要重跑脚本并刷新预渲染内容
- **Bootstrap 是裁剪产物**：`vendor/bootstrap/` 由 `tools/bs-build/` 按需构建，新增类/组件须先改构建源；`check.sh` 的 `--rebuild-check` 需要 `tools/bs-build/node_modules`（未安装时显示 `[SKIP]`，CI 中会 `npm ci` 后完整校验）
- **feed.xml / sitemap.xml 需手动更新**：`tools/build_feed.py` 从 `posts.json` 生成；`tools/build_sitemap.py` 只生成站内首页（外站的作品/文章链接不再进 sitemap）；`check.sh` 用 `--check` 校验它们是否最新
- **JSON-LD 文章列表需手动同步**：`tools/sync_jsonld_posts.py` 从 `posts.json` 同步 `index.htm` 的 `BlogPosting` 条目，`check.sh` 会检查新文章是否已写入
- **文章摘要需额外请求**：`fetch_posts.py --summary` 会逐篇请求博客页面提取摘要，10 篇文章约需 10-15 秒
