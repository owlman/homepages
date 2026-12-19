"""从 books.json 生成 JSON-LD Books 片段

Person 节点（含 knowsAbout / sameAs）保留在 index.htm 手写（一年改不了几次，
不适合做数据驱动）；Books 列表从 books.json 自动生成，避免双源 drift。

用法：
  python tools/build_jsonld.py --stdout   # 打印 Books 数组到 stdout
  python tools/build_jsonld.py --update   # 直接改写 index.htm 替换 Books 列表
  python tools/build_jsonld.py --check    # 只检查 index.htm 的 Books 是否为最新
"""

from __future__ import annotations

import argparse
import io
import json
import re
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower().replace("-", "") != "utf8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
if sys.stderr.encoding and sys.stderr.encoding.lower().replace("-", "") != "utf8":
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", line_buffering=True)

TOOLS_DIR = Path(__file__).resolve().parent
PROJECT_DIR = TOOLS_DIR.parent
BOOKS_FILE = PROJECT_DIR / "books.json"
INDEX_FILE = PROJECT_DIR / "index.htm"
PERSON_ID = "https://www.owlman.cn/#owlman"

# 匹配 JSON-LD 内整个 Books 数组：{ "@type": "Book", ... }, ... } 的逐行形式
BOOKS_LINE_PATTERN = re.compile(
    r'^\s*\{\s*"@type":\s*"Book",\s*.*?\}\s*,?\s*$',
    re.M,
)


def build_books_entries(books: list[dict], trailing_comma: bool = False) -> list[str]:
    """根据 type 字段决定 author/translator，每本书一行 JSON"""
    lines: list[str] = []
    for b in books:
        role_key = "author" if b.get("type") == "original" else "translator"
        entry = {
            "@type": "Book",
            "name": b["title"],
            role_key: {"@id": PERSON_ID},
            "url": b["url"],
            "inLanguage": "zh-CN",
        }
        # 先全部补逗号；列表末尾是否保留由 trailing_comma 控制（JSON 不允许尾逗号）
        lines.append("\t\t\t\t" + json.dumps(entry, ensure_ascii=False) + ",")
    if lines and not trailing_comma:
        lines[-1] = lines[-1].rstrip(",")
    return lines


def render_books_block(books: list[dict], trailing_comma: bool = False) -> str:
    """生成 index.htm 中 Books 列表的整块文本"""
    return "\n".join(build_books_entries(books, trailing_comma))


def updated_html(html: str, books: list[dict]) -> tuple[str | None, str | None]:
    """返回 (改写后的 HTML, 错误信息)；出错时第一项为 None。"""
    matches = list(BOOKS_LINE_PATTERN.finditer(html))
    if not matches:
        return None, "未在 index.htm 中找到 Book 行"
    if len(matches) != len(books):
        return (
            None,
            f"找到 {len(matches)} 个 Book 行（books.json 有 {len(books)} 本），文件结构可能已变，请手动检查",
        )

    start = matches[0].start()
    end = matches[-1].end()
    # Books 后面如果还有 BlogPosting 等条目，最后一行必须保留逗号；
    # 如果 Books 是 @graph 的最后一项，则不能有尾逗号。
    trailing_comma = html[end:].lstrip()[:1] != "]"
    new_block = render_books_block(books, trailing_comma)
    new_html = html[:start] + new_block + html[end:]

    m = re.search(
        r'<script type="application/ld\+json">(.*?)</script>', new_html, re.S
    )
    if not m:
        return None, "index.htm 中未找到 JSON-LD 脚本"
    try:
        json.loads(m.group(1))
    except json.JSONDecodeError as exc:
        return None, f"改写后的 JSON-LD 不是合法 JSON：{exc}"
    return new_html, None


def update_index(books: list[dict]) -> tuple[bool, str]:
    """替换 index.htm 中的 Books 列表，返回 (是否修改, 改后内容)"""
    if not INDEX_FILE.exists():
        return False, f"index.htm 缺失: {INDEX_FILE}"

    html = INDEX_FILE.read_text(encoding="utf-8")
    new_html, err = updated_html(html, books)
    if err or new_html is None:
        return False, err or "生成失败"
    if new_html == html:
        return True, "Books 列表已是最新"
    INDEX_FILE.write_text(new_html, encoding="utf-8", newline="\n")
    return True, f"替换 {len(books)} 行 Books"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="生成 JSON-LD Books 片段")
    parser.add_argument("--stdout", action="store_true", help="打印到 stdout，不写文件")
    parser.add_argument("--update", action="store_true", help="直接改写 index.htm")
    parser.add_argument(
        "--check",
        action="store_true",
        help="只检查 index.htm 中的 Books 列表是否最新，不写文件",
    )
    args = parser.parse_args(argv)

    books = json.loads(BOOKS_FILE.read_text(encoding="utf-8"))

    if args.check:
        if not INDEX_FILE.exists():
            print(f"[FAIL] index.htm 缺失: {INDEX_FILE}", file=sys.stderr)
            return 1
        html = INDEX_FILE.read_text(encoding="utf-8")
        new_html, err = updated_html(html, books)
        if err or new_html is None:
            print(f"[FAIL] {err}", file=sys.stderr)
            return 1
        if new_html == html:
            print("[OK] index.htm 中的 Books JSON-LD 已是最新")
            return 0
        print(
            "[FAIL] index.htm 中的 Books JSON-LD 不是最新，请运行 python tools/build_jsonld.py --update",
            file=sys.stderr,
        )
        return 1

    if args.stdout:
        print(render_books_block(books))
        return 0

    if args.update:
        ok, msg = update_index(books)
        if not ok:
            print(f"[FAIL] {msg}", file=sys.stderr)
            return 1
        print(f"[OK] index.htm: {msg}")
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
