#!/usr/bin/env python3
"""Save a WeChat article as Markdown for local runs or GitHub Actions."""

from __future__ import annotations

import argparse
import asyncio
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from fetch_weixin import fetch_weixin_article, format_as_markdown

USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)
PROXY_CHAIN = (
    ("r.jina.ai", "https://r.jina.ai/"),
    ("defuddle.md", "https://defuddle.md/"),
)
INVALID_MARKERS = (
    "环境异常",
    "访问过于频繁",
    "请在微信客户端打开链接",
    "captcha",
    "verify",
    "just a moment",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Fetch a WeChat article and save it as a Markdown file."
    )
    parser.add_argument("url", help="WeChat article URL, usually from mp.weixin.qq.com")
    parser.add_argument(
        "--output-dir",
        default="articles",
        help="Directory for generated Markdown files. Default: articles",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print structured result JSON instead of a human-readable summary.",
    )
    parser.add_argument(
        "--no-proxy-fallback",
        action="store_true",
        help="Disable fallback through r.jina.ai and defuddle.md.",
    )
    return parser.parse_args()


def sanitize_filename(value: str) -> str:
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', "-", value)
    cleaned = re.sub(r"\s+", "-", cleaned.strip())
    cleaned = re.sub(r"-{2,}", "-", cleaned)
    cleaned = cleaned.strip("-.")
    return cleaned[:80] or "weixin-article"


def pick_date_prefix(publish_time: str) -> str:
    match = re.search(r"(20\d{2})\D+(\d{1,2})\D+(\d{1,2})", publish_time or "")
    if match:
        year, month, day = (int(part) for part in match.groups())
        return f"{year:04d}{month:02d}{day:02d}"
    return datetime.now().strftime("%Y%m%d")


def yaml_escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"')


def extract_title_from_markdown(content: str) -> str:
    frontmatter_match = re.search(
        r"(?mi)^title:\s*[\"']?(.*?)[\"']?\s*$", content[:4000]
    )
    if frontmatter_match:
        title = frontmatter_match.group(1).strip()
        if title:
            return title

    for line in content.splitlines():
        stripped = line.strip()
        if stripped.startswith("# "):
            return stripped[2:].strip()
    return ""


def proxy_content_looks_valid(content: str) -> bool:
    body = content.strip()
    if len(body) < 80:
        return False
    lowered = body.lower()
    return not any(marker in lowered for marker in INVALID_MARKERS)


def fetch_via_proxy(url: str) -> dict:
    errors = []
    for source, prefix in PROXY_CHAIN:
        request = Request(f"{prefix}{url}", headers={"User-Agent": USER_AGENT})
        try:
            with urlopen(request, timeout=45) as response:
                content = response.read().decode("utf-8", errors="replace")
        except (HTTPError, URLError, TimeoutError) as exc:
            errors.append(f"{source}: {exc}")
            continue

        if not proxy_content_looks_valid(content):
            errors.append(f"{source}: returned no usable article content")
            continue

        return {
            "title": extract_title_from_markdown(content),
            "author": "",
            "publish_time": "",
            "content": content,
            "url": url,
            "source": source,
            "proxy_raw_markdown": True,
        }

    return {"error": "; ".join(errors) or "proxy fallback failed"}


def wrap_proxy_markdown(result: dict) -> str:
    content = result.get("content", "").strip()
    if content.startswith("---"):
        return content + "\n"

    parts = [
        "---",
        f'title: "{yaml_escape(result.get("title") or "weixin-article")}"',
        f'url: "{yaml_escape(result["url"])}"',
        f'source: "{yaml_escape(result["source"])}"',
        "---",
        "",
        content,
        "",
    ]
    return "\n".join(parts)


def unique_path(path: Path) -> Path:
    if not path.exists():
        return path

    index = 2
    while True:
        candidate = path.with_name(f"{path.stem}-{index}{path.suffix}")
        if not candidate.exists():
            return candidate
        index += 1


def build_output_path(output_dir: Path, title: str, publish_time: str) -> Path:
    filename = f"{pick_date_prefix(publish_time)}-{sanitize_filename(title)}.md"
    return unique_path(output_dir / filename)


def save_markdown(url: str, output_dir: Path, allow_proxy_fallback: bool) -> dict:
    result = asyncio.run(fetch_weixin_article(url))

    if "error" in result and allow_proxy_fallback:
        result = fetch_via_proxy(url)

    if "error" in result:
        raise RuntimeError(result["error"])

    title = result.get("title") or "weixin-article"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = build_output_path(output_dir, title, result.get("publish_time", ""))

    if result.get("proxy_raw_markdown"):
        markdown = wrap_proxy_markdown(result)
    else:
        markdown = format_as_markdown(result)

    output_path.write_text(markdown, encoding="utf-8")

    return {
        "title": title,
        "author": result.get("author", ""),
        "publish_time": result.get("publish_time", ""),
        "url": url,
        "source": result.get("source", "playwright"),
        "output_path": str(output_path.resolve()),
        "output_dir": str(output_dir.resolve()),
        "content_length": len(markdown),
    }


def emit(payload: dict, as_json: bool) -> int:
    if as_json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0 if "error" not in payload else 1

    if "error" in payload:
        print(f"Error: {payload['error']}", file=sys.stderr)
        return 1

    print(f"Saved: {payload['output_path']}")
    print(f"Title: {payload['title']}")
    print(f"Source: {payload['source']}")
    return 0


def main() -> int:
    args = parse_args()
    try:
        payload = save_markdown(
            url=args.url,
            output_dir=Path(args.output_dir),
            allow_proxy_fallback=not args.no_proxy_fallback,
        )
    except Exception as exc:
        payload = {"error": str(exc), "url": args.url}
    return emit(payload, args.json)


if __name__ == "__main__":
    sys.exit(main())
