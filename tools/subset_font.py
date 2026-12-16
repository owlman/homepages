"""下载并子集化 Noto Serif SC 字体（400 + 700）

按实际渲染的衬线文本分字重收集字符：用无头浏览器读取 index.htm 的 computed style，
只收集 font-family 包含 Noto Serif SC 的文本节点，再按字重（400 / 700）分别向
Google Fonts API 请求子集并转成 woff2。这样正文里的黑体文字、README / MAINTENANCE
等文档字符都不会被塞进字体。

依赖：requests、playwright（含 chromium）、fontTools、brotli
  pip install requests playwright fonttools brotli
  playwright install chromium

用法：
  python tools/subset_font.py                 # 下载 + 子集化 + 输出到 vendor/fonts/
  python tools/subset_font.py --dry-run       # 只统计字符，不下载
"""

from __future__ import annotations

import argparse
import io
import re
import sys
import urllib.parse
from pathlib import Path

import requests

if sys.stdout.encoding and sys.stdout.encoding.lower().replace("-", "") != "utf8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
if sys.stderr.encoding and sys.stderr.encoding.lower().replace("-", "") != "utf8":
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", line_buffering=True)

TOOLS_DIR = Path(__file__).resolve().parent
PROJECT_DIR = TOOLS_DIR.parent
INDEX_FILE = PROJECT_DIR / "index.htm"
FONTS_DIR = PROJECT_DIR / "vendor" / "fonts"

FONT_FAMILY = "Noto Serif SC"
GF_V1_URL = "https://fonts.googleapis.com/css?family=Noto+Serif+SC:{weight}&text={text}"

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0.0.0 Safari/537.36"
TIMEOUT = 120
TARGET_WEIGHTS = (400, 700)


def collect_serif_characters() -> dict[int, str]:
    """用 Playwright 渲染 index.htm，按字重收集实际会用衬线字体的字符。"""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        raise RuntimeError(
            "需要 playwright 才能统计衬线字符：pip install playwright && playwright install chromium"
        ) from None

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            ctx = browser.new_context(java_script_enabled=False)
            page = ctx.new_page()
            page.goto(INDEX_FILE.resolve().as_uri(), wait_until="load", timeout=60000)
            data = page.evaluate(
                """() => {
                    const out = { "400": new Set(), "700": new Set() };
                    const walker = document.createTreeWalker(
                        document.body, NodeFilter.SHOW_TEXT
                    );
                    let node;
                    while ((node = walker.nextNode())) {
                        const el = node.parentElement;
                        if (!el) continue;
                        const cs = getComputedStyle(el);
                        if (
                            !cs.fontFamily ||
                            cs.fontFamily.indexOf("Noto Serif SC") === -1
                        ) {
                            continue;
                        }
                        const weight =
                            parseInt(cs.fontWeight, 10) >= 600 ? "700" : "400";
                        for (const ch of node.nodeValue) {
                            if (ch.codePointAt(0) >= 0x20) out[weight].add(ch);
                        }
                    }
                    return {
                        "400": Array.from(out["400"]).join(""),
                        "700": Array.from(out["700"]).join(""),
                    };
                }"""
            )
        finally:
            browser.close()
    return {weight: data.get(str(weight), "") for weight in TARGET_WEIGHTS}


def _fetch_font_url(weight: int, text: str) -> str:
    """用 text= 请求 Google Fonts，返回指定字重的字体 URL。"""
    url = GF_V1_URL.format(weight=weight, text=urllib.parse.quote(text))
    print(f"请求 Google Fonts API（weight {weight}，{len(text)} 字符）……")
    resp = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT)
    resp.raise_for_status()
    m = re.search(r"url\(([^)]+)\)", resp.text)
    if not m:
        raise requests.RequestException("Google Fonts 响应中未找到字体 URL")
    return m.group(1)


def _download_and_convert(url: str, weight: int, chars: str) -> Path:
    """下载字体子集 → 校验覆盖度 → 保存为 woff2。"""
    from fontTools.ttLib import TTFont

    print(f"下载 weight {weight} ……")
    resp = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT)
    resp.raise_for_status()

    FONTS_DIR.mkdir(parents=True, exist_ok=True)
    tmp_path = PROJECT_DIR / f"._notoserif_{weight}.woff2"
    tmp_path.write_bytes(resp.content)
    out = FONTS_DIR / f"noto-serif-sc-{weight}.woff2"
    try:
        font = TTFont(str(tmp_path))
        cmap = font.getBestCmap() or {}
        missing = [c for c in chars if ord(c) not in cmap]
        if missing:
            print(
                f"  [warn] {len(missing)} 个字符缺失: {''.join(missing[:20])}",
                file=sys.stderr,
            )
        font.flavor = "woff2"
        font.save(str(out))
    finally:
        tmp_path.unlink(missing_ok=True)

    woff_kb = out.stat().st_size // 1024
    print(f"  → woff2 {woff_kb} KB")
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="子集化 Noto Serif SC 字体")
    parser.add_argument("--dry-run", action="store_true", help="只统计字符，不下载")
    args = parser.parse_args(argv)

    try:
        chars_by_weight = collect_serif_characters()
    except RuntimeError as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"[FAIL] 统计衬线字符失败: {exc}", file=sys.stderr)
        return 1

    print(f"字体: {FONT_FAMILY}（按实际渲染的衬线文本分字重统计）")
    for weight in TARGET_WEIGHTS:
        chars = chars_by_weight.get(weight, "")
        cjk = [c for c in chars if 0x4E00 <= ord(c) <= 0x9FFF]
        latin = [c for c in chars if c.isascii() and c.isalpha()]
        other = len(chars) - len(cjk) - len(latin)
        print(
            f"  weight {weight}: {len(chars)} 唯一（CJK {len(cjk)} + Latin {len(latin)} + 其他 {other}）"
        )

    if args.dry_run:
        return 0

    for weight in TARGET_WEIGHTS:
        chars = chars_by_weight.get(weight, "")
        if not chars:
            print(f"[SKIP] weight {weight} 没有被衬线字体渲染的文本")
            continue
        try:
            url = _fetch_font_url(weight, chars)
            _download_and_convert(url, weight, chars)
        except ImportError as exc:
            print(
                f"[FAIL] 缺少字体处理依赖: {exc}（pip install fonttools brotli）",
                file=sys.stderr,
            )
            return 1
        except requests.RequestException as exc:
            print(f"[FAIL] weight {weight} 下载失败: {exc}", file=sys.stderr)
            return 1

    total_kb = sum(f.stat().st_size for f in FONTS_DIR.glob("*.woff2")) // 1024
    print(f"\n完成: 字体输出到 {FONTS_DIR}（合计 {total_kb} KB）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
