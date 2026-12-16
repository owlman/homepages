# -*- coding: utf-8 -*-
"""index.htm 缩进整理：统一 tab 缩进，只改行首空白，不改任何行内字符。

用法：
    python tools/reindent_html.py index.htm            # 直接原地重排
    python tools/reindent_html.py index.htm --check    # 只检查缩进是否规范（不写文件）
    python tools/reindent_html.py index.htm --verify   # 重排后用 Playwright 校验 DOM 等价，不等价则回滚

规则：
- 统一 tab 缩进；属性续行 = 标签首行 + 1 级
- script / style / HTML 注释块内部原样保留
- 同一行多个标签（如 <title>...</title>）按出现顺序处理
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

VOID = {
    "area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta",
    "param", "source", "track", "wbr",
}
RAW = {"script", "style"}


def scan_regions(lines):
    """返回 raw 行号集合（script/style/注释内部及起止行）。"""
    raw = set()
    i, n = 0, len(lines)
    while i < n:
        s = lines[i].strip()
        if s.startswith("<!--"):
            raw.add(i)
            if "-->" in s:
                i += 1
                continue
            i += 1
            while i < n and "-->" not in lines[i]:
                raw.add(i)
                i += 1
            if i < n:
                raw.add(i)
            i += 1
            continue
        m = re.match(r"<(%s)\b" % "|".join(RAW), s, re.I)
        if m:
            tag = m.group(1).lower()
            raw.add(i)
            i += 1
            while i < n:
                raw.add(i)
                if re.search(r"</%s\s*>" % tag, lines[i], re.I):
                    break
                i += 1
            i += 1
            continue
        i += 1
    return raw


TAG_RE = re.compile(r"<(/?)([A-Za-z0-9:-]+)([^>]*?)(/?)>", re.S)


def scan_tags(text, raw_lines):
    line_of = []
    line = 0
    for ch in text:
        line_of.append(line)
        if ch == "\n":
            line += 1
    tags = []
    for m in TAG_RE.finditer(text):
        ln = line_of[m.start()]
        if ln in raw_lines:
            continue
        closing, name, attrs, selfclose = m.groups()
        name_l = name.lower()
        if closing:
            kind = "close"
        elif selfclose or name_l in VOID:
            kind = "self"
        else:
            kind = "open"
        tags.append({"start": ln, "end": line_of[m.end()], "kind": kind, "name": name_l})
    return tags


def reindent_text(text):
    lines = text.split("\n")
    raw = scan_regions(lines)
    tags = scan_tags(text, raw)

    tag_at = {}
    for t in tags:
        tag_at.setdefault(t["start"], []).append(t)

    indent = {}
    level = 0
    for ln, line in enumerate(lines):
        if ln in raw:
            continue
        if not line.strip():
            continue
        tlist = tag_at.get(ln)
        if not tlist:
            indent.setdefault(ln, level)
            continue
        cur = None
        for t in tlist:
            if t["kind"] == "open":
                if cur is None:
                    cur = level
                level += 1
            elif t["kind"] == "close":
                level = max(level - 1, 0)
                if cur is None:
                    cur = level
            else:
                if cur is None:
                    cur = level
            if t["end"] > ln and cur is not None:
                for k in range(ln + 1, t["end"] + 1):
                    indent[k] = cur + 1
        indent[ln] = cur if cur is not None else level

    out = []
    for ln, line in enumerate(lines):
        if ln in raw:
            out.append(line)
            continue
        if not line.strip():
            out.append("")
            continue
        out.append("\t" * indent.get(ln, 0) + line.strip())
    return "\n".join(out)


def verify_dom(root, original_text, new_text):
    """用 Playwright 比较两份文件的 DOM 是否等价；返回 True/False/None(无法校验)。"""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("[SKIP] 未安装 playwright，跳过 DOM 等价校验")
        return None
    tmp = tempfile.mkdtemp(prefix="reindent_")
    try:
        os.makedirs(os.path.join(tmp, "a"), exist_ok=True)
        os.makedirs(os.path.join(tmp, "b"), exist_ok=True)
        with open(os.path.join(tmp, "a", "index.htm"), "w", encoding="utf-8") as f:
            f.write(original_text)
        with open(os.path.join(tmp, "b", "index.htm"), "w", encoding="utf-8") as f:
            f.write(new_text)
        port = 8791
        srv = subprocess.Popen(
            [sys.executable, "-m", "http.server", str(port)], cwd=tmp,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(2)
        try:
            with sync_playwright() as p:
                b = p.chromium.launch()
                ctx = b.new_context(java_script_enabled=False)
                blobs = []
                for sub in ("a", "b"):
                    pg = ctx.new_page()
                    pg.goto("http://127.0.0.1:%d/%s/index.htm" % (port, sub))
                    blobs.append(re.sub(r"\s+", "", pg.eval_on_selector("body", "el => el.innerHTML")))
                    pg.close()
                b.close()
            return blobs[0] == blobs[1]
        finally:
            srv.terminate()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    do_verify = "--verify" in sys.argv
    do_check = "--check" in sys.argv
    if not args:
        print(__doc__)
        return 1
    path = args[0]
    with open(path, encoding="utf-8") as f:
        original = f.read()
    new = reindent_text(original)
    if new == original:
        print("已经是规范的缩进，无需改动：", path)
        return 0
    if do_check:
        print(
            "[FAIL] 缩进需要整理：%s（运行 python tools/reindent_html.py %s）"
            % (path, path),
            file=sys.stderr,
        )
        return 1
    if do_verify:
        ok = verify_dom(os.path.dirname(os.path.abspath(path)) or ".", original, new)
        if ok is False:
            print("[FAIL] 重排前后 DOM 不等价，已回滚")
            return 1
        if ok is None:
            print("[WARN] 未校验 DOM，直接写入")
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(new)
    print("reindented", path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
