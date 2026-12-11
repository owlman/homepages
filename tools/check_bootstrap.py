#!/usr/bin/env python3
"""Bootstrap 裁剪一致性检查。

vendor/bootstrap 是 tools/bs-build 的按需构建产物（见 tools/bs-build/bs.scss）。
本脚本防止「HTML/JS 用到的 Bootstrap 类，在裁剪后的 CSS 里不存在」——这类问题
不会报错，只会让某个类静默失效。

检查内容：
1. 站点源码里出现的类名，若属于 Bootstrap 5.3.3 全量类集合（tools/bs-build/bs-classes.txt），
   则必须仍存在于 vendor/bootstrap/css/bootstrap.min.css；
2. index.htm 里 data-bs-toggle 取值只能是已打包的组件（当前仅 collapse）。

用法：
    python tools/check_bootstrap.py
    python tools/check_bootstrap.py --rebuild-check   # 额外校验产物是否与源码一致
"""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSS = os.path.join(ROOT, "vendor", "bootstrap", "css", "bootstrap.min.css")
JS = os.path.join(ROOT, "vendor", "bootstrap", "js", "bootstrap.collapse.min.js")
BS_CLASSES = os.path.join(ROOT, "tools", "bs-build", "bs-classes.txt")
BUILD_DIR = os.path.join(ROOT, "tools", "bs-build")

# 站点里用到、但不是 Bootstrap 组件的类（自定义样式 / 运行时状态类）
IGNORE = set()


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def collect_classes():
    """从 index.htm 与 js/*.js 中提取所有 class 名。"""
    text = read(os.path.join(ROOT, "index.htm"))
    js_dir = os.path.join(ROOT, "js")
    for name in sorted(os.listdir(js_dir)):
        if name.endswith(".js"):
            text += "\n" + read(os.path.join(js_dir, name))

    classes = set()
    for m in re.finditer(r'class="([^"]*)"', text):
        classes.update(m.group(1).split())
    for m in re.finditer(r"classList\.(?:add|remove|toggle|contains)\(\s*\"([^\"]+)\"", text):
        classes.update(m.group(1).split())
    # JS 里动态拼接的 class="..." 片段（如 '<div class="col">'）
    for m in re.finditer(r"class=\\?[\"']([^\"'\\]+)", text):
        classes.update(m.group(1).split())
    return {c for c in classes if c}


def css_has_class(css, name):
    return re.search(r"\." + re.escape(name) + r"(?![_a-zA-Z0-9-])", css) is not None


def rebuild_check():
    """重新构建到临时目录，与入库产物比对哈希。"""
    tmp = tempfile.mkdtemp(prefix="bs-check-")
    css_out = os.path.join(tmp, "bootstrap.min.css")
    js_out = os.path.join(tmp, "bootstrap.collapse.min.js")
    npx = shutil.which("npx") or shutil.which("npx.cmd")
    if not npx:
        return "未找到 npx，跳过产物一致性校验"
    sass_bin = os.path.join(BUILD_DIR, "node_modules", ".bin", "sass.cmd")
    esbuild_bin = os.path.join(BUILD_DIR, "node_modules", ".bin", "esbuild.cmd")
    if not os.path.exists(sass_bin):
        sass_bin = os.path.join(BUILD_DIR, "node_modules", ".bin", "sass")
    if not os.path.exists(esbuild_bin):
        esbuild_bin = os.path.join(BUILD_DIR, "node_modules", ".bin", "esbuild")
    if not (os.path.exists(sass_bin) and os.path.exists(esbuild_bin)):
        return "未安装 tools/bs-build 依赖（cd tools/bs-build && npm install），跳过产物一致性校验"
    cmds = [
        [sass_bin, "--no-source-map", "--style=compressed",
         "--load-path=node_modules/bootstrap/scss", "bs.scss", css_out],
        [esbuild_bin, "bs-js.js", "--bundle", "--minify",
         "--format=iife", "--global-name=bootstrap", "--outfile=" + js_out],
    ]
    for cmd in cmds:
        r = subprocess.run(cmd, cwd=BUILD_DIR, capture_output=True, text=True)
        if r.returncode != 0:
            return "构建失败（先 cd tools/bs-build && npm install）：" + r.stderr.strip()[:200]

    def sha(p):
        # 归一化换行后再哈希：避免不同平台检出时 CRLF/LF 差异造成误报
        with open(p, "rb") as f:
            data = f.read().replace(b"\r\n", b"\n")
        return hashlib.sha256(data).hexdigest()

    problems = []
    if sha(css_out) != sha(CSS):
        problems.append("vendor/bootstrap/css/bootstrap.min.css 与 tools/bs-build 源码不一致")
    if sha(js_out) != sha(JS):
        problems.append("vendor/bootstrap/js/bootstrap.collapse.min.js 与 tools/bs-build 源码不一致")
    return problems


def main():
    if not os.path.exists(BS_CLASSES):
        print("[SKIP] 缺少 tools/bs-build/bs-classes.txt")
        return 0

    known = {line.strip() for line in read(BS_CLASSES).splitlines() if line.strip()}
    css = read(CSS)
    js = read(JS)
    html = read(os.path.join(ROOT, "index.htm"))

    missing = sorted(c for c in collect_classes()
                     if c in known and c not in IGNORE and not css_has_class(css, c))

    # data-bs-toggle 只能指向已打包的组件
    bundled = set()
    m = re.search(r"Collapse", js)
    if m:
        bundled.add("collapse")
    toggles = set(re.findall(r'data-bs-toggle="([^"]+)"', html))
    unbundled = sorted(t for t in toggles if t not in bundled)

    ok = True
    if missing:
        ok = False
        print("[FAIL] 以下 Bootstrap 类在裁剪后的 CSS 中不存在：")
        for c in missing:
            print("  - ." + c)
        print("  修复：在 tools/bs-build/bs.scss 的 $bs-keep-utilities / 组件列表中补上，再 npm run build")
    else:
        print("[PASS] 源码用到的 Bootstrap 类在裁剪产物中均存在")

    if unbundled:
        ok = False
        print("[FAIL] data-bs-toggle 引用了未打包的组件：" + ", ".join(unbundled))
        print("  修复：在 tools/bs-build/bs-js.js 里 import 对应组件")
    else:
        print("[PASS] data-bs-toggle 只使用已打包组件：" + (", ".join(sorted(toggles)) or "无"))

    if "--rebuild-check" in sys.argv:
        res = rebuild_check()
        if isinstance(res, str):
            print("[WARN] " + res)
        elif res:
            ok = False
            for p in res:
                print("[FAIL] " + p + "（重新执行 cd tools/bs-build && npm run build）")
        else:
            print("[PASS] 入库产物与 tools/bs-build 源码一致")

    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
