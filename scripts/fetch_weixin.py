#!/usr/bin/env python3
"""Fetch WeChat (公众号) article as Markdown. Standalone script using Playwright + BeautifulSoup."""

import sys
import json
import asyncio
import re

HEADING_TAGS = {f"h{level}" for level in range(1, 7)}
PROMPT_HINTS = (
    "{argument name=",
    "--ar ",
    "Negative prompts:",
    '"type":',
    '"instruction":',
    '"layout":',
    '"style":',
)
HANDLE_RE = re.compile(r"^@[A-Za-z0-9_.-]{2,40}$")


def normalize_text(value: str) -> str:
    value = value.replace("\xa0", " ").replace("\u200b", "")
    value = re.sub(r"\s+", " ", value)
    value = re.sub(r"(?<=[\u4e00-\u9fff])\s+(?=[\u4e00-\u9fff])", "", value)
    value = re.sub(r"\s+([,.;:!?，。！？：；、）】》〉])", r"\1", value)
    value = re.sub(r"([（【《〈])\s+", r"\1", value)
    return value.strip()


def image_markdown(node) -> str:
    src = node.get("data-src") or node.get("src") or ""
    if not src:
        return ""
    return f"![image]({src})"


def extract_inline_text(node) -> str:
    if isinstance(node, str):
        return str(node)

    name = getattr(node, "name", None)
    if not name or name in {"script", "style"}:
        return ""
    if name == "br":
        return "\n"
    if name == "img":
        return ""

    parts = []
    for child in getattr(node, "children", []):
        parts.append(extract_inline_text(child))
    return "".join(parts)


def is_image_block(block: str) -> bool:
    return block.startswith("![image](") and block.endswith(")")


def looks_like_prompt(text: str, previous_block: str) -> bool:
    stripped = text.strip()
    if len(stripped) < 80:
        return False
    if stripped.startswith("@"):
        return True
    if any(marker in stripped for marker in PROMPT_HINTS):
        return True

    ascii_letters = sum(1 for ch in stripped if ch.isascii() and ch.isalpha())
    cjk_chars = sum(1 for ch in stripped if "\u4e00" <= ch <= "\u9fff")
    comma_like = stripped.count(",") + stripped.count("，")

    return (
        is_image_block(previous_block)
        and len(stripped) >= 160
        and ascii_letters >= 40
        and ascii_letters > cjk_chars
        and comma_like >= 4
    )


def fence_prompt_block(block: str) -> str:
    stripped = block.strip()
    if "\n" in stripped and stripped.lstrip().startswith("@"):
        first_line, remainder = stripped.split("\n", 1)
        normalized_remainder = normalize_text(remainder)
        if normalized_remainder:
            return f"```text\n{first_line.strip()}\n{normalized_remainder}\n```"
    return f"```text\n{normalize_text(stripped)}\n```"


def polish_blocks(blocks: list[str]) -> list[str]:
    polished = []
    for block in blocks:
        cleaned = block.strip()
        if not cleaned:
            continue
        if polished and cleaned == polished[-1]:
            continue

        previous_block = polished[-1] if polished else ""
        if HANDLE_RE.fullmatch(previous_block) and cleaned.startswith("```") and cleaned.endswith("```"):
            handle = polished.pop()
            lines = cleaned.splitlines()
            body = "\n".join(lines[1:-1]) if len(lines) >= 3 else ""
            polished.append(fence_prompt_block(f"{handle}\n{body}"))
            continue
        if HANDLE_RE.fullmatch(previous_block) and len(cleaned) >= 80:
            handle = polished.pop()
            polished.append(fence_prompt_block(f"{handle}\n{cleaned}"))
            continue

        if (
            not cleaned.startswith(("```", "#", ">"))
            and not is_image_block(cleaned)
            and looks_like_prompt(cleaned, previous_block)
        ):
            cleaned = fence_prompt_block(cleaned)

        polished.append(cleaned)
    return polished


def extract_paragraph_blocks(node) -> list[str]:
    blocks: list[str] = []
    text_parts: list[str] = []

    def flush_text() -> None:
        text = normalize_text("".join(text_parts))
        if text:
            blocks.append(text)
        text_parts.clear()

    for child in getattr(node, "children", []):
        if isinstance(child, str):
            text_parts.append(str(child))
            continue

        name = getattr(child, "name", None)
        if not name or name in {"script", "style"}:
            continue
        if name == "br":
            text_parts.append("\n")
            continue
        if name == "img":
            flush_text()
            image = image_markdown(child)
            if image:
                blocks.append(image)
            continue
        if name in HEADING_TAGS or name in {"p", "blockquote", "ul", "ol", "li", "pre"}:
            flush_text()
            blocks.extend(extract_blocks(child))
            continue
        text_parts.append(extract_inline_text(child))

    flush_text()
    return blocks


def extract_list_item_blocks(node) -> list[str]:
    blocks = extract_paragraph_blocks(node)
    formatted = []
    for block in blocks:
        if is_image_block(block) or block.startswith("```"):
            formatted.append(block)
        else:
            formatted.append(f"- {block}")
    return formatted


def quote_block(text: str) -> str:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return "\n".join(f"> {line}" for line in lines)


def extract_blocks(node) -> list[str]:
    if isinstance(node, str):
        text = normalize_text(str(node))
        return [text] if text else []

    name = getattr(node, "name", None)
    if not name or name in {"script", "style"}:
        return []
    if name == "img":
        image = image_markdown(node)
        return [image] if image else []
    if name in HEADING_TAGS:
        text = normalize_text(node.get_text(" ", strip=True))
        if not text:
            return []
        return [f"{'#' * int(name[1])} {text}"]
    if name == "blockquote":
        quoted = []
        for block in extract_paragraph_blocks(node):
            if is_image_block(block):
                quoted.append(block)
            else:
                quoted.append(quote_block(block))
        return quoted
    if name == "pre":
        text = node.get_text("\n", strip=True)
        if not text:
            return []
        return [f"```text\n{normalize_text(text)}\n```"]
    if name == "li":
        return extract_list_item_blocks(node)
    if name == "p":
        return extract_paragraph_blocks(node)

    blocks: list[str] = []
    for child in getattr(node, "children", []):
        blocks.extend(extract_blocks(child))
    return blocks


def parse_weixin_html(html: str, url: str) -> dict:
    try:
        from bs4 import BeautifulSoup
    except ImportError:
        return {"error": "beautifulsoup4 not installed. Run: uv sync"}

    soup = BeautifulSoup(html, "lxml")

    title_el = soup.select_one("#activity-name")
    title = title_el.get_text(strip=True) if title_el else ""

    author_el = soup.select_one("#js_author_name") or soup.select_one(".rich_media_meta_text")
    author = author_el.get_text(strip=True) if author_el else ""

    time_el = soup.select_one("#publish_time")
    publish_time = time_el.get_text(strip=True) if time_el else ""

    content_el = soup.select_one("#js_content")
    if not content_el:
        return {"error": "Could not find article content (#js_content)"}

    for tag in content_el.find_all(["script", "style"]):
        tag.decompose()

    blocks = polish_blocks(extract_blocks(content_el))
    content = "\n\n".join(blocks).strip()
    if not content:
        content = normalize_text(content_el.get_text("\n", strip=True))

    return {
        "title": title,
        "author": author,
        "publish_time": publish_time,
        "content": content,
        "url": url,
    }

async def fetch_weixin_article(url: str) -> dict:
    """Fetch and parse a WeChat article, return dict with title, author, publish_time, content."""
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        return {
            "error": "playwright not installed. Run: uv sync; uv run python -m playwright install chromium"
        }

    html = None
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page(
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=30000)
            await page.wait_for_selector("#js_content", timeout=15000)
            html = await page.content()
        except Exception as e:
            await browser.close()
            return {"error": f"Failed to load page: {e}"}
        await browser.close()

    if not html:
        return {"error": "No HTML content retrieved"}

    return parse_weixin_html(html, url)


def format_as_markdown(result: dict) -> str:
    """Format result dict as a Markdown document."""
    if "error" in result:
        return f"Error: {result['error']}"

    parts = ["---"]
    if result.get("title"):
        parts.append(f"title: \"{result['title']}\"")
    if result.get("author"):
        parts.append(f"author: \"{result['author']}\"")
    if result.get("publish_time"):
        parts.append(f"date: \"{result['publish_time']}\"")
    parts.append(f"url: \"{result['url']}\"")
    parts.append("---")
    parts.append("")
    if result.get("title"):
        parts.append(f"# {result['title']}")
        parts.append("")
    parts.append(result.get("content", ""))
    return "\n".join(parts)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: fetch_weixin.py <weixin_url> [--json]", file=sys.stderr)
        sys.exit(1)

    url = sys.argv[1]
    use_json = "--json" in sys.argv

    result = asyncio.run(fetch_weixin_article(url))

    if use_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(format_as_markdown(result))
