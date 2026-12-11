"""用 posts.json 同步 index.htm 中的 JSON-LD BlogPosting 片段。

用法：
  python tools/sync_jsonld_posts.py            # 同步写入 index.htm
  python tools/sync_jsonld_posts.py --dry-run  # 只打印将要写入的条目

规则：
  - 现有 posts.json 的最新文章（首页展示的 10 篇）
  - + index.htm 中已有的历史条目（保留旧文章的 SEO 声明）
  - 按 url 去重（posts.json 优先），按 datePublished 降序排列

依赖：git（读取 HEAD 版 index.htm 取历史条目）；无第三方依赖。
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
PROJECT_DIR = TOOLS_DIR.parent
POSTS_FILE = PROJECT_DIR / "posts.json"
INDEX_FILE = PROJECT_DIR / "index.htm"

ITEM_RE = re.compile(r'\{"@type": "BlogPosting".*?"inLanguage": "zh-CN"\}')
BLOCK_RE = re.compile(
    r'\t\t\t\t\{"@type": "BlogPosting".*?"inLanguage": "zh-CN"\},?\n(?=\t\t\t\])',
    re.S,
)


def load_posts() -> list[dict]:
    return json.loads(POSTS_FILE.read_text(encoding="utf-8"))


def load_history() -> list[tuple[str, str, str]]:
    """从 git HEAD 版 index.htm 提取历史 BlogPosting，返回 (date, headline, url) 列表"""
    try:
        head = subprocess.run(
            ["git", "show", "HEAD:index.htm"],
            cwd=PROJECT_DIR,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        ).stdout
    except (subprocess.CalledProcessError, FileNotFoundError):
        return []
    out = []
    for raw in ITEM_RE.findall(head):
        obj = json.loads(raw)
        out.append((obj["datePublished"], obj["headline"], obj["url"]))
    return out


def merge(posts: list[dict], history: list[tuple[str, str, str]]) -> list[tuple[str, str, str]]:
    merged: dict[str, tuple[str, str]] = {}
    for date, headline, url in history:
        merged[url] = (date, headline)
    for p in posts:  # posts.json 优先（当前博客标题）
        merged[p["url"]] = (p["date"], p["title"])
    return sorted(
        ((d, t, u) for u, (d, t) in merged.items()),
        key=lambda x: x[0],
        reverse=True,
    )


def render(items: list[tuple[str, str, str]]) -> str:
    lines = [
        '\t\t\t\t{"@type": "BlogPosting", "headline": %s, "url": "%s", "datePublished": "%s", '
        '"author": {"@id": "https://www.owlman.cn/#owlman"}, "inLanguage": "zh-CN"}'
        % (json.dumps(title, ensure_ascii=False), url, date)
        for date, title, url in items
    ]
    return ",\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="用 posts.json 同步 index.htm 的 JSON-LD BlogPosting 片段"
    )
    parser.add_argument("--dry-run", action="store_true", help="只打印结果，不写文件")
    args = parser.parse_args(argv)

    posts = load_posts()
    history = load_history()
    items = merge(posts, history)

    if args.dry_run:
        for date, title, url in items:
            print(f"{date}  {title}  {url}")
        print(f"[DRY-RUN] posts.json {len(posts)} 条 + 历史 {len(history)} 条 → 共 {len(items)} 条")
        return 0

    text = INDEX_FILE.read_text(encoding="utf-8")
    m = BLOCK_RE.search(text)
    if not m:
        print("未在 index.htm 中找到 BlogPosting 区块", file=sys.stderr)
        return 1
    new_text = text[: m.start()] + render(items) + "\n" + text[m.end():]
    INDEX_FILE.write_text(new_text, encoding="utf-8")
    print(
        f"写入 {INDEX_FILE}：posts.json {len(posts)} 条 + 历史 {len(history)} 条 → 合并去重 {len(items)} 条"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
