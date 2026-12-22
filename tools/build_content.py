"""把 posts.json / projects.json / books.json / data/social-links.json 预渲染进 index.htm。

页面运行时仍由 js/main.js 读取 JSON 刷新，但首屏 HTML 已包含完整内容：
  - 不执行 JS 的爬虫 / 无 JS 环境也能看到作品、文章与社交入口；
  - file:// 直接打开时即使 fetch 被浏览器拦截，页面内容也不会退化成骨架屏；
  - fetch 失败时 main.js 会保留这份静态内容。

用法：
  python tools/build_content.py            # 生成并写回 index.htm
  python tools/build_content.py --check    # 只检查 index.htm 是否为最新，不写文件

渲染规则与 js/main.js 保持一致：书籍按 type 分 Tab、文章标题按「系列名：主题」
拆 chip、项目卡片读取 projects.json、社交图标读取 data/social-links.json 的顺序。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
PROJECT_DIR = TOOLS_DIR.parent
INDEX_FILE = PROJECT_DIR / "index.htm"
BOOKS_FILE = PROJECT_DIR / "books.json"
POSTS_FILE = PROJECT_DIR / "posts.json"
PROJECTS_FILE = PROJECT_DIR / "projects.json"
SOCIAL_FILE = PROJECT_DIR / "data" / "social-links.json"


def escape_html(value: object) -> str:
    return (
        str(value)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&#39;")
    )


def split_post_title(title: str) -> tuple[str, str]:
    """与 js/main.js 的 splitPostTitle 一致：把「系列名：主题」拆成两部分。"""
    raw = str(title or "").strip()
    idx = -1
    for i, ch in enumerate(raw):
        if ch in ("：", ":"):
            idx = i
            break
    if idx < 2 or idx > 14:
        return "", raw
    series = raw[:idx].strip()
    main = raw[idx + 1 :].strip()
    if not series or not main:
        return "", raw
    return series, main


def render_books(books: list[dict]) -> list[str]:
    lines = []
    for b in books:
        title = escape_html(b["title"])
        year = (
            '<span class="book-year">%s</span>' % escape_html(b["year"])
            if b.get("year")
            else ""
        )
        lines.append(
            '<div class="col">'
            '<a class="book-thumb" target="_blank" rel="noopener noreferrer" href="%s" title="%s">'
            '<span class="book-thumb-wrap">'
            '<img src="%s" alt="《%s》封面" width="%s" height="%s" loading="lazy" />'
            "%s"
            "</span>"
            '<span class="book-thumb-title">%s</span>'
            "</a>"
            "</div>"
            % (
                escape_html(b["url"]),
                title,
                escape_html(b["cover"]),
                title,
                b["w"],
                b["h"],
                year,
                title,
            )
        )
    return lines


def render_posts(posts: list[dict]) -> list[str]:
    lines = []
    for p in posts:
        series, main = split_post_title(p.get("title", ""))
        series_html = (
            '<span class="post-card-series">%s</span>' % escape_html(series)
            if series
            else ""
        )
        date_html = (
            '<span class="post-card-date">%s</span>' % escape_html(p["date"])
            if p.get("date")
            else ""
        )
        summary_html = (
            '<p class="post-card-summary">%s</p>' % escape_html(p["summary"])
            if p.get("summary")
            else ""
        )
        lines.append(
            '<div class="col">'
            '<a class="post-card" target="_blank" rel="noopener noreferrer" href="%s">'
            "%s"
            '<h3 class="post-card-title">%s</h3>'
            "%s"
            "%s"
            '<span class="post-card-more">阅读全文 →</span>'
            "</a>"
            "</div>"
            % (
                escape_html(p["url"]),
                series_html,
                escape_html(main),
                date_html,
                summary_html,
            )
        )
    return lines


def render_social(links: list[dict]) -> list[str]:
    lines = []
    for link in links:
        attrs = 'aria-label="%s" title="%s"' % (
            escape_html(link["label"]),
            escape_html(link["label"]),
        )
        if link.get("external"):
            attrs += ' target="_blank" rel="noopener noreferrer"'
        lines.append(
            '<li><a href="%s" %s><svg class="brand-icon" aria-hidden="true">'
            '<use href="#%s" /></svg></a></li>'
            % (escape_html(link["href"]), attrs, escape_html(link["id"]))
        )
    return lines


def render_projects(projects: list[dict]) -> list[str]:
    lines = []
    for p in projects:
        name = escape_html(p["name"])
        description = escape_html(p.get("description_zh") or p.get("description") or "暂无描述")
        category = p.get("category")
        category_html = (
            '<span class="project-card-chip">%s</span>' % escape_html(category)
            if category
            else ""
        )
        language = p.get("language_label") or p.get("language")
        language_html = (
            '<span class="project-card-lang">%s</span>' % escape_html(language)
            if language
            else ""
        )
        stars = int(p.get("stars") or 0)
        stars_html = (
            '<span class="project-card-stars" aria-label="%d 个 Star">★ %d</span>'
            % (stars, stars)
            if stars
            else ""
        )
        date = p.get("date") or ""
        date_html = (
            '<time class="project-card-date" datetime="%s">%s</time>'
            % (escape_html(date), escape_html(date))
            if date
            else ""
        )
        lines.append(
            '<div class="col">'
            '<a class="project-card" target="_blank" rel="noopener noreferrer" href="%s">'
            '%s'
            '<span class="project-card-head"><svg class="brand-icon" aria-hidden="true">'
            '<use href="#i-github" /></svg><span class="project-card-name">%s</span></span>'
            '<p class="project-card-desc">%s</p>'
            '<div class="project-card-meta">%s%s%s</div>'
            '<span class="project-card-more">查看仓库 →</span>'
            "</a>"
            "</div>"
            % (
                escape_html(p["url"]),
                category_html,
                name,
                description,
                language_html,
                stars_html,
                date_html,
            )
        )
    return lines


def render_hero_latest(posts: list[dict]) -> list[str]:
    """首屏「最近更新」：取 posts.json 第一条（最新文章）。"""
    if not posts:
        return []
    p = posts[0]
    _, main = split_post_title(p.get("title", ""))
    date = p.get("date", "")
    time_html = (
        '<time class="hero-latest-date" datetime="%s">%s</time>'
        % (escape_html(date), escape_html(date))
        if date
        else ""
    )
    return [
        '<span class="hero-latest-label">最近更新</span>'
        '<a class="hero-latest-link" target="_blank" rel="noopener noreferrer" href="%s">%s</a>'
        "%s" % (escape_html(p["url"]), escape_html(main), time_html)
    ]


def replace_element_inner(html: str, elem_id: str, content_lines: list[str]) -> str:
    """替换带指定 id 的元素内部 HTML，保留外层标签与缩进。"""
    open_re = re.compile(
        r'<(?P<tag>[A-Za-z][\w-]*)\b[^>]*\bid="%s"[^>]*>' % re.escape(elem_id)
    )
    match = open_re.search(html)
    if not match:
        raise ValueError('index.htm 中找不到 id="%s" 的元素' % elem_id)
    tag = match.group("tag")
    tag_re = re.compile(
        r"<(?P<close>/?)%s\b[^>]*>" % re.escape(tag), re.IGNORECASE
    )
    depth = 1
    inner_start = match.end()
    inner_end = None
    for token in tag_re.finditer(html, inner_start):
        if token.group("close"):
            depth -= 1
            if depth == 0:
                inner_end = token.start()
                break
        elif not token.group(0).rstrip().endswith("/>"):
            depth += 1
    if inner_end is None:
        raise ValueError('id="%s" 的元素缺少闭合标签' % elem_id)

    line_start = html.rfind("\n", 0, match.start()) + 1
    prefix = html[line_start : match.start()]
    base_indent = re.match(r"[ \t]*", prefix).group(0)
    child_indent = base_indent + "\t"
    if content_lines:
        inner = "\n" + "\n".join(child_indent + line for line in content_lines) + "\n" + base_indent
    else:
        inner = ""
    return html[:inner_start] + inner + html[inner_end:]


def update_count(html: str, elem_id: str, count: int) -> str:
    pattern = re.compile(
        r'(<span class="count-badge" id="%s">)\d+(</span>)' % re.escape(elem_id)
    )
    return pattern.sub(lambda m: m.group(1) + str(count) + m.group(2), html)


def build_html(
    html: str,
    books: list[dict],
    posts: list[dict],
    projects: list[dict],
    links: list[dict],
) -> str:
    original = [b for b in books if b.get("type") == "original"]
    translation = [b for b in books if b.get("type") == "translation"]
    html = replace_element_inner(html, "tab-original-grid", render_books(original))
    html = replace_element_inner(html, "tab-translation-grid", render_books(translation))
    html = replace_element_inner(html, "posts-grid", render_posts(posts))
    html = replace_element_inner(html, "projects-grid", render_projects(projects))
    html = replace_element_inner(html, "hero-social", render_social(links))
    html = replace_element_inner(html, "hero-latest", render_hero_latest(posts))
    html = update_count(html, "count-original", len(original))
    html = update_count(html, "count-translation", len(translation))
    return html


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="把 JSON 数据预渲染进 index.htm")
    parser.add_argument(
        "--check",
        action="store_true",
        help="只检查 index.htm 中的预渲染内容是否为最新，不写文件",
    )
    args = parser.parse_args(argv)

    try:
        html = INDEX_FILE.read_text(encoding="utf-8")
        books = json.loads(BOOKS_FILE.read_text(encoding="utf-8"))
        posts = json.loads(POSTS_FILE.read_text(encoding="utf-8"))
        projects = json.loads(PROJECTS_FILE.read_text(encoding="utf-8"))
        links = json.loads(SOCIAL_FILE.read_text(encoding="utf-8"))
        new_html = build_html(html, books, posts, projects, links)
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        return 1

    if args.check:
        if new_html == html:
            print("[OK] index.htm 预渲染内容与 JSON 数据一致")
            return 0
        print(
            "[FAIL] index.htm 中的预渲染内容不是最新，请运行 python tools/build_content.py",
            file=sys.stderr,
        )
        return 1

    INDEX_FILE.write_text(new_html, encoding="utf-8", newline="\n")
    print(
        f"写入 {INDEX_FILE}：书籍 {len(books)}、文章 {len(posts)}、"
        f"项目 {len(projects)}、社交图标 {len(links)}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
