"""抓取博客园 cnblogs.com/owlman/ 文章列表，生成 posts.json

用法：
  python tools/fetch_posts.py                 # 抓首页 10 篇，直接写 MyHome/posts.json
  python tools/fetch_posts.py --dry-run       # 只打印 JSON 到 stdout，不写文件
  python tools/fetch_posts.py --pages 2       # 抓首页 + 第 2 页（按发布时间并集去重）
  python tools/fetch_posts.py --url <URL>     # 自定义博客首页
  python tools/fetch_posts.py --summary       # 逐篇抓取文章摘要（较慢）

依赖：requests（pyproject/requirements 视项目情况安装）
"""

from __future__ import annotations

import argparse
import io
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

import requests

# ---------------------------------------------------------------------------
# Windows 下 Python 子进程 stdout 默认 GBK，会让中文打印乱码。
# 与 tools/play_owlman.py 保持一致的兜底。
# ---------------------------------------------------------------------------
if sys.stdout.encoding and sys.stdout.encoding.lower().replace("-", "") != "utf8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
if sys.stderr.encoding and sys.stderr.encoding.lower().replace("-", "") != "utf8":
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", line_buffering=True)

# ---------------------------------------------------------------------------
# 路径与常量
# ---------------------------------------------------------------------------
TOOLS_DIR = Path(__file__).resolve().parent
PROJECT_DIR = TOOLS_DIR.parent
POSTS_FILE = PROJECT_DIR / "posts.json"
POSTS_SCHEMA = PROJECT_DIR / "posts.schema.json"
DEFAULT_BLOG_URL = "https://www.cnblogs.com/owlman/"

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/126.0.0.0 Safari/537.36"
)
REQUEST_TIMEOUT = 20  # seconds


# ---------------------------------------------------------------------------
# 抓取与解析
# ---------------------------------------------------------------------------
def fetch_page(blog_url: str, page: int) -> str:
    """请求博客园第 N 页 HTML 文本。首页 page=1"""
    resp = requests.get(
        blog_url,
        params={"page": page},
        headers={"User-Agent": USER_AGENT},
        timeout=REQUEST_TIMEOUT,
    )
    resp.raise_for_status()
    # 显式按 UTF-8 解码：cnblogs meta charset=utf-8，requests r.encoding 默认按 ISO-8859-1，
    # 不显式指定会把中文显示成乱码。
    resp.encoding = "utf-8"
    return resp.text


def _normalize_title(raw: str) -> str:
    """去 HTML 标签、折叠空白"""
    text = re.sub(r"<[^>]+>", "", raw)
    text = re.sub(r"\s+", " ", text).strip()
    # 清理标题冒号后的多余空格（如「系列名： 主题」），与页面 chip 拆分保持一致
    return re.sub(r"([：:])\s+", r"\1", text)


def parse_posts(html: str) -> list[dict]:
    """从一篇列表页 HTML 中解析出 {title, url, date} 三元组列表。

    解析策略：
      - 标题 + URL：匹配 <a class="postTitle2 ..." href="...">...</a>
      - 日期：匹配 posted @ YYYY-MM-DD HH:MM，取日期部分
      - 两者在 HTML 中顺序一致，按位置 zip 配对
    """
    title_pattern = re.compile(
        r'<a[^>]*class="[^"]*\bpostTitle2\b[^"]*"[^>]*href="([^"]+)"[^>]*>(.*?)</a>',
        re.S,
    )
    posted_pattern = re.compile(r"posted\s*@\s*(\d{4}-\d{2}-\d{2})\s+\d{2}:\d{2}")

    hrefs_titles = [
        (m.group(1), _normalize_title(m.group(2)))
        for m in title_pattern.finditer(html)
    ]
    dates = posted_pattern.findall(html)

    if not hrefs_titles:
        raise RuntimeError(
            "博客园页面未匹配到任何 postTitle2，可能页面结构已变，请检查选择器"
        )
    if len(hrefs_titles) != len(dates):
        raise RuntimeError(
            f"标题数 {len(hrefs_titles)} 与日期数 {len(dates)} 不一致，"
            f"页面结构可能已变，请检查"
        )

    return [
        {"title": title, "url": url, "date": date}
        for (url, title), date in zip(hrefs_titles, dates)
    ]


def fetch_all(blog_url: str, pages: int) -> list[dict]:
    """抓前 N 页，按 url 去重合并后按 date 降序排序"""
    seen: dict[str, dict] = {}
    for page in range(1, pages + 1):
        html = fetch_page(blog_url, page)
        for entry in parse_posts(html):
            seen[entry["url"]] = entry  # 去重，保留首次出现的（更靠前）
    posts = sorted(seen.values(), key=lambda x: x["date"], reverse=True)
    return posts


# ---------------------------------------------------------------------------
# 摘要提取
# ---------------------------------------------------------------------------
_WS_RE = re.compile(r"\s+")
# Obsidian callout 标记（[!NOTE] / [!IMPORTANT] ...）
_CALLOUT_RE = re.compile(r"\[!(?:NOTE|TIP|IMPORTANT|WARNING|CAUTION|INFO)\]\s*")
# Obsidian wiki 链接：[[目标|别名]] 或 [[目标]]
_WIKI_RE = re.compile(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]")
# 残留 markdown 标记
_MD_RE = re.compile(r"[#*_>`~]+")
# 摘要开头的套话
_LEAD_RE = re.compile(r"^(?:笔记说明|笔记说明：|说明)\s*")

# 截断摘要时优先在这些句末标点断开；逗号不断开，避免摘要以「，」结尾
_SENTENCE_ENDS = "。！？；.!?;"
_BLOCK_TAGS = {
    "p", "br", "li", "ul", "ol", "h1", "h2", "h3", "h4", "h5", "h6",
    "div", "blockquote", "pre", "tr", "td", "th",
}


class _PostBodyParser(HTMLParser):
    """提取 <div id="cnblogs_post_body"> 内的纯文本（跳过 script/style）。"""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.found = False
        self.done = False
        self.depth = 0
        self.skip_depth = 0
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if self.done:
            return
        if not self.found:
            if tag == "div" and dict(attrs).get("id") == "cnblogs_post_body":
                self.found = True
                self.depth = 1
            return
        if tag == "div":
            self.depth += 1
        if tag in ("script", "style"):
            self.skip_depth += 1
        if tag in _BLOCK_TAGS:
            self.parts.append(" ")

    def handle_endtag(self, tag: str) -> None:
        if self.done or not self.found:
            return
        if tag in ("script", "style") and self.skip_depth > 0:
            self.skip_depth -= 1
        if tag == "div":
            self.depth -= 1
            if self.depth == 0:
                self.done = True
        elif tag in _BLOCK_TAGS:
            self.parts.append(" ")

    def handle_data(self, data: str) -> None:
        if self.found and not self.done and self.skip_depth == 0:
            self.parts.append(data)

    def text(self) -> str:
        return "".join(self.parts)


def _extract_body_text(page_html: str) -> str | None:
    parser = _PostBodyParser()
    parser.feed(page_html)
    parser.close()
    return parser.text() if parser.found else None


def clean_summary(text: str) -> str:
    """清洗正文首段：去掉 Obsidian 标记与 markdown 残留。"""
    text = _CALLOUT_RE.sub("", text)
    text = _WIKI_RE.sub(lambda m: (m.group(2) or m.group(1)).strip(), text)
    text = _MD_RE.sub("", text)
    text = _WS_RE.sub(" ", text).strip()
    text = _LEAD_RE.sub("", text)
    return text.strip()


def extract_summary(post_url: str, max_chars: int = 150) -> str | None:
    """请求文章页，提取正文首段作为摘要。

    返回 None 表示无法提取（网络错误或结构不匹配，调用方自行跳过）。
    """
    try:
        resp = requests.get(
            post_url,
            headers={"User-Agent": USER_AGENT},
            timeout=REQUEST_TIMEOUT,
        )
        resp.raise_for_status()
        resp.encoding = "utf-8"
    except requests.RequestException:
        return None

    body = _extract_body_text(resp.text)
    if body is None:
        return None
    text = clean_summary(body)
    if not text:
        return None
    if len(text) <= max_chars:
        return text
    # 截断到 max_chars，优先在句号 / 问号 / 分号处断开
    truncated = text[:max_chars]
    last_end = max(truncated.rfind(ch) for ch in _SENTENCE_ENDS)
    if last_end > max_chars // 2:
        return truncated[: last_end + 1]
    return truncated.rstrip("，。；、,.;:： ") + "……"


def attach_summaries(posts: list[dict]) -> None:
    """为文章列表逐一抓取摘要（原地修改）。跳过已抓取失败的条目。"""
    import time

    for i, p in enumerate(posts):
        print(f"  摘要 [{i + 1}/{len(posts)}]: {p['title'][:40]}...", end=" ", flush=True)
        summary = extract_summary(p["url"])
        if summary:
            p["summary"] = summary
            print("✓")
        else:
            print("✗ 跳过")
        if i < len(posts) - 1:
            time.sleep(0.5)  # 礼貌间隔


# ---------------------------------------------------------------------------
# 校验
# ---------------------------------------------------------------------------
def validate(posts: list[dict]) -> None:
    """用 posts.schema.json 校验列表。失败抛 jsonschema.ValidationError"""
    import jsonschema
    schema = json.loads(POSTS_SCHEMA.read_text(encoding="utf-8"))
    jsonschema.validate(posts, schema)


# ---------------------------------------------------------------------------
# 入口
# ---------------------------------------------------------------------------
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="抓取博客园文章列表，更新 posts.json")
    parser.add_argument(
        "--url",
        default=DEFAULT_BLOG_URL,
        help=f"博客首页 URL（默认: {DEFAULT_BLOG_URL}）",
    )
    parser.add_argument(
        "--pages",
        type=int,
        default=1,
        help="抓取前 N 页（默认 1，约 10 篇）",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="只打印 JSON 到 stdout，不写文件",
    )
    parser.add_argument(
        "--summary",
        action="store_true",
        help="逐篇抓取正文摘要（需额外 HTTP 请求，较慢但丰富文章卡片展示）",
    )
    args = parser.parse_args(argv)

    print(f"目标: {args.url}")
    print(f"抓取前 {args.pages} 页")

    try:
        posts = fetch_all(args.url, args.pages)
    except requests.RequestException as exc:
        print(f"[FAIL] 网络请求失败: {exc}", file=sys.stderr)
        return 1
    except RuntimeError as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        return 1

    if not posts:
        print("[FAIL] 抓取结果为空", file=sys.stderr)
        return 1

    if args.summary:
        print(f"开始抓取 {len(posts)} 篇文章摘要...")
        attach_summaries(posts)

    # schema 校验只在要写文件时跑，dry-run 不必
    if not args.dry_run:
        try:
            validate(posts)
        except Exception as exc:
            print(f"[FAIL] schema 校验失败: {exc}", file=sys.stderr)
            return 1

    rendered = json.dumps(posts, ensure_ascii=False, indent=2)

    if args.dry_run:
        print(rendered)
        return 0

    POSTS_FILE.write_text(rendered + "\n", encoding="utf-8")
    print(f"写入 {POSTS_FILE}：{len(posts)} 条")
    if posts:
        print(f"日期范围: {posts[-1]['date']} ~ {posts[0]['date']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
