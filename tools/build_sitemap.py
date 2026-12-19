"""生成 sitemap.xml（只收录本站 URL）

按 sitemaps.org 协议，sitemap 中所有 <loc> 必须与 sitemap 文件属于同一 host。
本站只有首页一个站内页面，因此 books.json 的豆瓣链接、posts.json 的博客园链接
不再写入 sitemap（它们属于外部站点，搜索引擎会忽略）。sitemap 只声明本站首页。

用法：
  python tools/build_sitemap.py                 # 写 sitemap.xml
  python tools/build_sitemap.py --check         # 检查 sitemap.xml 是否最新，不写文件
  python tools/build_sitemap.py --output path   # 自定义输出
  python tools/build_sitemap.py --stdout        # 打印到 stdout
"""

from __future__ import annotations

import argparse
import io
import sys
from pathlib import Path

# UTF-8 兜底（与本项目其他工具保持一致）
if sys.stdout.encoding and sys.stdout.encoding.lower().replace("-", "") != "utf8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
if sys.stderr.encoding and sys.stderr.encoding.lower().replace("-", "") != "utf8":
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", line_buffering=True)

TOOLS_DIR = Path(__file__).resolve().parent
PROJECT_DIR = TOOLS_DIR.parent
SITE_BASE = "https://www.owlman.cn"
DEFAULT_OUTPUT = PROJECT_DIR / "sitemap.xml"


def _entry(loc: str, changefreq: str, priority: str) -> str:
    return (
        "    <url>\n"
        f"        <loc>{loc}</loc>\n"
        f"        <changefreq>{changefreq}</changefreq>\n"
        f"        <priority>{priority}</priority>\n"
        "    </url>"
    )


def build_xml() -> str:
    parts: list[str] = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
        _entry(f"{SITE_BASE}/", "monthly", "1.0"),
    ]
    parts.append("</urlset>")
    return "\n".join(parts) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="合成 sitemap.xml")
    parser.add_argument("--stdout", action="store_true", help="打印到 stdout 而不是写文件")
    parser.add_argument(
        "--check",
        action="store_true",
        help="只检查 sitemap.xml 是否最新，不写文件",
    )
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT), help=f"输出路径（默认: {DEFAULT_OUTPUT}）")
    args = parser.parse_args(argv)

    xml = build_xml()
    if args.stdout:
        sys.stdout.write(xml)
        return 0

    output = Path(args.output)
    if args.check:
        if not output.exists():
            print(f"[FAIL] {output} 不存在，请运行 python tools/build_sitemap.py", file=sys.stderr)
            return 1
        if output.read_text(encoding="utf-8") == xml:
            print(f"[OK] {output.name} 已是最新")
            return 0
        print(
            f"[FAIL] {output} 不是最新，请运行 python tools/build_sitemap.py",
            file=sys.stderr,
        )
        return 1

    output.write_text(xml, encoding="utf-8", newline="\n")
    url_count = xml.count("<url>")
    print(f"写入 {output}：{url_count} 条站内 URL（只收录本站首页）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
