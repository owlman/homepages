"""抓取 GitHub 用户近期活跃仓库，生成 projects.json。

用途：给首页「近期项目」区块提供数据，类似 posts.json 之于「近期文章」。
数据来自 GitHub REST API 的公开仓库列表，按 pushed_at 倒序，过滤 fork / archived，
并默认排除站点自身（homepages）与个人资料仓库（owlman）。

用法：
  python tools/fetch_projects.py                 # 抓取并写 projects.json
  python tools/fetch_projects.py --dry-run       # 只打印 JSON，不写文件
  python tools/fetch_projects.py --limit 6       # 显示最近 N 个项目
  python tools/fetch_projects.py --exclude name  # 追加排除的仓库名（可重复）

可选环境变量 GITHUB_TOKEN：GitHub API 未登录时每个 IP 每小时 60 次请求，配置 token 后
额度更高。本脚本依赖 requests，写文件前用 projects.schema.json 校验。

展示层手工覆盖放在 data/project-overrides.json（按仓库名索引），支持字段：
  category（卡片顶部分类 chip）、description_zh（中文描述，优先于 GitHub 描述）、
  language_label（语言标签，优先于 GitHub 统计的主语言）。
"""

from __future__ import annotations

import argparse
import io
import json
import os
import sys
from pathlib import Path

import requests

if sys.stdout.encoding and sys.stdout.encoding.lower().replace("-", "") != "utf8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
if sys.stderr.encoding and sys.stderr.encoding.lower().replace("-", "") != "utf8":
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", line_buffering=True)

TOOLS_DIR = Path(__file__).resolve().parent
PROJECT_DIR = TOOLS_DIR.parent
PROJECTS_FILE = PROJECT_DIR / "projects.json"
PROJECTS_SCHEMA = PROJECT_DIR / "projects.schema.json"
OVERRIDES_FILE = PROJECT_DIR / "data" / "project-overrides.json"
OVERRIDE_FIELDS = ("category", "description_zh", "language_label")

DEFAULT_USER = "owlman"
DEFAULT_EXCLUDE = {"homepages", "owlman"}
USER_AGENT = "Mozilla/5.0 (compatible; owlman-homepages/1.0)"
TIMEOUT = 20


def fetch_repos(user: str, token: str | None) -> list[dict]:
    url = f"https://api.github.com/users/{user}/repos"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": USER_AGENT,
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    resp = requests.get(
        url,
        params={"sort": "pushed", "per_page": 100, "type": "owner"},
        headers=headers,
        timeout=TIMEOUT,
    )
    if resp.status_code == 403 and resp.headers.get("x-ratelimit-remaining") == "0":
        raise RuntimeError(
            "GitHub API 速率限制已用尽，请稍后重试或设置 GITHUB_TOKEN 环境变量"
        )
    resp.raise_for_status()
    data = resp.json()
    if not isinstance(data, list):
        raise RuntimeError("GitHub API 返回格式异常")
    return data


def load_overrides() -> dict[str, dict]:
    if not OVERRIDES_FILE.exists():
        return {}
    try:
        data = json.loads(OVERRIDES_FILE.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"{OVERRIDES_FILE.name} 不是合法 JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise RuntimeError(f"{OVERRIDES_FILE.name} 顶层应为按仓库名索引的对象")
    return data


def build_projects(
    repos: list[dict],
    *,
    limit: int,
    exclude: set[str],
    overrides: dict[str, dict] | None = None,
) -> list[dict]:
    overrides = overrides or {}
    items: list[dict] = []
    for repo in repos:
        name = repo.get("name") or ""
        if not name or name in exclude:
            continue
        if repo.get("fork") or repo.get("archived"):
            continue
        date = (repo.get("pushed_at") or "")[:10]
        if not date:
            continue
        item = {
            "name": name,
            "url": repo.get("html_url") or "",
            "description": (repo.get("description") or "").strip(),
            "language": repo.get("language") or None,
            "stars": int(repo.get("stargazers_count") or 0),
            "date": date,
        }
        override = overrides.get(name) or {}
        for key in OVERRIDE_FIELDS:
            value = override.get(key)
            if isinstance(value, str) and value.strip():
                item[key] = value.strip()
        items.append(item)
    items.sort(key=lambda item: item["date"], reverse=True)
    return items[:limit]


def validate(projects: list[dict]) -> None:
    import jsonschema

    schema = json.loads(PROJECTS_SCHEMA.read_text(encoding="utf-8"))
    jsonschema.validate(projects, schema)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="抓取 GitHub 近期仓库，更新 projects.json")
    parser.add_argument("--user", default=DEFAULT_USER, help=f"GitHub 用户名（默认: {DEFAULT_USER}）")
    parser.add_argument("--limit", type=int, default=6, help="保留最近 N 个项目（默认: 6）")
    parser.add_argument(
        "--exclude",
        action="append",
        default=[],
        help="追加排除的仓库名（可重复传入）",
    )
    parser.add_argument("--dry-run", action="store_true", help="只打印 JSON 到 stdout，不写文件")
    args = parser.parse_args(argv)

    if args.limit < 1:
        print("[FAIL] --limit 必须大于 0", file=sys.stderr)
        return 1

    exclude = set(DEFAULT_EXCLUDE) | set(args.exclude)
    print(f"目标: github.com/{args.user}（排除: {', '.join(sorted(exclude)) or '无'}）")

    try:
        repos = fetch_repos(args.user, os.environ.get("GITHUB_TOKEN"))
    except requests.RequestException as exc:
        print(f"[FAIL] GitHub API 请求失败: {exc}", file=sys.stderr)
        return 1
    except RuntimeError as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        return 1

    try:
        overrides = load_overrides()
    except RuntimeError as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        return 1
    projects = build_projects(repos, limit=args.limit, exclude=exclude, overrides=overrides)
    if not projects:
        print("[FAIL] 没有符合条件的仓库", file=sys.stderr)
        return 1

    if not args.dry_run:
        try:
            validate(projects)
        except Exception as exc:
            print(f"[FAIL] schema 校验失败: {exc}", file=sys.stderr)
            return 1

    rendered = json.dumps(projects, ensure_ascii=False, indent=2)
    if args.dry_run:
        print(rendered)
        return 0

    PROJECTS_FILE.write_text(rendered + "\n", encoding="utf-8")
    print(f"写入 {PROJECTS_FILE}：{len(projects)} 个项目")
    for item in projects:
        print(f"  {item['date']}  {item['name']}  ★{item['stars']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
