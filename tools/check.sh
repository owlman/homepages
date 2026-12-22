#!/usr/bin/env bash
# MyHome 静态站校验：本地 pre-push / CI 通用。
# 用法：bash tools/check.sh

set -u

REPO_ROOT="$(git rev-parse --show-toplevel 2>/dev/null || echo ".")"
cd "$REPO_ROOT"

PYTHON="${PYTHON:-python}"
if ! command -v "$PYTHON" >/dev/null 2>&1; then
  if command -v python3 >/dev/null 2>&1; then
    PYTHON=python3
  else
    echo "[FAIL] check.sh: 未找到 python / python3" >&2
    exit 1
  fi
fi

err() { echo "[FAIL] check.sh: $1" >&2; exit 1; }
ok()  { echo "[PASS] $1"; }
skip() { echo "[SKIP] $1"; }

# 运行一个带 --check 的校验脚本：成功静默记 PASS，失败输出原因并中止
check_script() {
  local label="$1"
  shift
  local out
  if ! out="$("$@" 2>&1)"; then
    printf '%s\n' "$out" >&2
    err "$label"
  fi
  ok "$label"
}

# ---------- 1. CNAME BOM 检查 ----------
if [ -f CNAME ]; then
  if head -c 3 CNAME | od -An -tx1 | tr -d ' \n' | grep -q 'efbbbf'; then
    err "CNAME 含 UTF-8 BOM（GitHub Pages 会失败）"
  fi
  ok "CNAME 干净"
fi

# ---------- 2. JSON Schema 校验 ----------
if "$PYTHON" -c "import jsonschema" >/dev/null 2>&1; then
  check_schema() {
    local file="$1" schema="$2"
    if [ ! -f "$file" ] || [ ! -f "$schema" ]; then
      skip "缺少 $file 或 $schema，跳过 schema 校验"
      return 0
    fi
    if "$PYTHON" - "$file" "$schema" <<'PY'
import json
import sys

import jsonschema

file, schema = sys.argv[1], sys.argv[2]
with open(file, encoding="utf-8") as f:
    data = json.load(f)
with open(schema, encoding="utf-8") as f:
    sch = json.load(f)
try:
    jsonschema.validate(data, sch)
except jsonschema.ValidationError as exc:
    print(exc.message, file=sys.stderr)
    sys.exit(1)
PY
    then
      ok "$file 通过 $schema"
    else
      err "$file 不符合 $schema"
    fi
  }
  check_schema books.json books.schema.json
  check_schema posts.json posts.schema.json
  check_schema projects.json projects.schema.json
  check_schema data/social-links.json data/social-links.schema.json
else
  skip "jsonschema 未安装（pip install -r requirements-dev.txt），跳过全部 schema 校验"
fi

# ---------- 3. books.json 封面文件存在性 ----------
if [ -f books.json ]; then
  if "$PYTHON" - <<'PY'
import json
import os
import sys

data = json.load(open("books.json", encoding="utf-8"))
missing = [b["cover"] for b in data if not os.path.isfile(b["cover"])]
if missing:
    print("缺失封面:", missing, file=sys.stderr)
    sys.exit(1)
PY
  then
    ok "所有书籍封面文件存在"
  else
    err "books.json 中存在缺失封面，请补图"
  fi
fi

# ---------- 4. HTML skill-tag 与 JSON-LD knowsAbout 字面对齐 ----------
if [ -f index.htm ]; then
  if "$PYTHON" - <<'PY'
import re
import sys

html = open("index.htm", encoding="utf-8").read()
m = re.search(r'"knowsAbout":\s*\[([^\]]+)\]', html)
if not m:
    sys.exit(0)
html_tags = set(re.findall(r'<span class="skill-tag">([^<]+)</span>', html))
raw = m.group(1)
ld_tags = set(t.strip().strip('"').strip("'") for t in raw.split(","))
only_html = html_tags - ld_tags
only_ld = ld_tags - html_tags
if only_html or only_ld:
    print("HTML skill-tag 与 JSON-LD knowsAbout 不一致：", file=sys.stderr)
    print("  HTML 独有:", sorted(only_html), file=sys.stderr)
    print("  JSON-LD 独有:", sorted(only_ld), file=sys.stderr)
    sys.exit(1)
PY
  then
    ok "skill-tag 与 knowsAbout 一致"
  else
    err "HTML 与 JSON-LD 字段不同步"
  fi
fi

# ---------- 5. JSON-LD 与数据文件同步 ----------
check_script "JSON-LD Books 与 books.json 同步" \
  "$PYTHON" tools/build_jsonld.py --check

if [ -f index.htm ] && [ -f posts.json ]; then
  if "$PYTHON" - <<'PY'
import json
import re
import sys

html = open("index.htm", encoding="utf-8").read()
m = re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
if not m:
    print("index.htm 中没有 JSON-LD 脚本", file=sys.stderr)
    sys.exit(1)
graph = json.loads(m.group(1)).get("@graph", [])
ld_urls = {
    item.get("url")
    for item in graph
    if isinstance(item, dict) and item.get("@type") == "BlogPosting"
}
posts = json.load(open("posts.json", encoding="utf-8"))
missing = [p["url"] for p in posts if p["url"] not in ld_urls]
if missing:
    print("posts.json 中的文章未写入 JSON-LD BlogPosting：", file=sys.stderr)
    for url in missing:
        print("  " + url, file=sys.stderr)
    sys.exit(1)
PY
  then
    ok "JSON-LD BlogPosting 覆盖 posts.json 全部文章"
  else
    err "JSON-LD BlogPosting 与 posts.json 不同步，请运行 python tools/sync_jsonld_posts.py"
  fi
fi

# ---------- 6. 生成物 / 预渲染内容是否最新 ----------
check_script "index.htm 预渲染内容与 JSON 数据一致" \
  "$PYTHON" tools/build_content.py --check
check_script "feed.xml 与 posts.json 同步" \
  "$PYTHON" tools/build_feed.py --check
check_script "sitemap.xml 为最新生成结果" \
  "$PYTHON" tools/build_sitemap.py --check
check_script "index.htm 缩进规范" \
  "$PYTHON" tools/reindent_html.py index.htm --check

# ---------- 7. Service Worker 预缓存清单 ----------
if [ -f sw.js ]; then
  if "$PYTHON" - <<'PY'
import glob
import os
import re
import sys

text = open("sw.js", encoding="utf-8").read()
m = re.search(r"var PRECACHE = \[(.*?)\];", text, re.S)
if not m:
    print("sw.js 中未找到 PRECACHE 列表", file=sys.stderr)
    sys.exit(1)
files = re.findall(r'"\./([^"]+)"', m.group(1))
missing = [f for f in files if not os.path.isfile(f)]
if missing:
    print("PRECACHE 中文件不存在:", *missing, sep="\n  ", file=sys.stderr)
    sys.exit(1)
covers = [
    p.replace("\\", "/")
    for p in glob.glob("img/books/*.webp")
]
not_listed = [c for c in covers if c not in files]
if not_listed:
    print("书籍封面未加入 SW 预缓存:", *not_listed, sep="\n  ", file=sys.stderr)
    sys.exit(1)
PY
  then
    ok "sw.js 预缓存清单完整"
  else
    err "sw.js 的 PRECACHE 与实际文件不一致"
  fi
fi

# ---------- 8. Bootstrap 裁剪一致性 ----------
bs_rc=0
bs_out="$("$PYTHON" tools/check_bootstrap.py --rebuild-check 2>&1)" || bs_rc=$?
printf '%s\n' "$bs_out"
if [ "$bs_rc" -ne 0 ]; then
  err "Bootstrap 裁剪检查失败（见上方输出）"
fi
if printf '%s\n' "$bs_out" | grep -q '^\[SKIP\]'; then
  skip "Bootstrap 产物一致性未校验（原因见上方）"
else
  ok "Bootstrap 裁剪产物与源码一致"
fi

echo "[PASS] check.sh 全部通过"
