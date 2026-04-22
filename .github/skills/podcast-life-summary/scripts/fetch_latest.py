#!/usr/bin/env python3
"""Fetch the latest 肥话连篇 episode: shownotes text + images + audio URL."""

import json
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from html import unescape
from html.parser import HTMLParser

RSS_URL = "https://www.ximalaya.com/album/56109512.xml"
USER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) podcast-life-summary/1.0"
TIMEOUT_SECONDS = 30
BGM_RE = re.compile(r"^【\s*本期\s*BGM", re.IGNORECASE)
VOL_RE = re.compile(r"VOL\.(\d+)", re.IGNORECASE)
TITLE_SEP_RE = re.compile(r"\s*[｜|]\s*")
DEFAULT_OUTPUT_DIR = "output/podcast-life-summary"


# ---------------------------------------------------------------------------
# HTML → structured content (text blocks + inline images)
# ---------------------------------------------------------------------------

class HTMLContentExtractor(HTMLParser):
    """Parse HTML shownotes into an ordered sequence of text and image items."""

    BLOCK = {"p", "div", "section", "article", "ul", "ol", "li",
             "h1", "h2", "h3", "h4", "h5", "h6"}

    def __init__(self):
        super().__init__()
        self._parts: list[dict] = []
        self._buf: list[str] = []

    def _flush(self):
        raw = "".join(self._buf)
        raw = unescape(raw).replace("\xa0", " ")
        stripped = raw.strip()
        if stripped:
            self._parts.append({"type": "text", "content": stripped})
        self._buf.clear()

    def handle_starttag(self, tag, attrs):
        if tag == "img":
            self._flush()
            d = dict(attrs)
            url = unescape(d.get("data-origin", d.get("src", "")))
            self._parts.append({"type": "image", "key": d.get("data-key", ""), "url": url})
        elif tag in {"br", "hr"}:
            self._buf.append("\n")
        elif tag in self.BLOCK:
            self._flush()

    def handle_endtag(self, tag):
        if tag in self.BLOCK:
            self._flush()

    def handle_data(self, data):
        self._buf.append(data)

    def close(self):
        self._flush()
        super().close()

    def get_parts(self):
        return self._parts


# ---------------------------------------------------------------------------
# Post-processing helpers
# ---------------------------------------------------------------------------

def _normalize(text: str) -> str:
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r"(?<=[\u4e00-\u9fff])\s+(?=[\u4e00-\u9fff])", "", text)
    text = re.sub(r"(?<=[（《【])\s+", "", text)
    text = re.sub(r"\s+(?=[）》】])", "", text)
    return text.strip()


def build_content_items(parts: list[dict]) -> list[dict]:
    """Group sequential images with the preceding text block.

    Returns list of ``{"text": str, "images": [{"key", "url"}]}``.
    Lines matching 本期BGM are dropped.
    """
    items: list[dict] = []
    for p in parts:
        if p["type"] == "text":
            text = _normalize(p["content"])
            if not text or BGM_RE.search(text):
                continue
            items.append({"text": text, "images": []})
        elif p["type"] == "image" and items:
            items[-1]["images"].append({"key": p["key"], "url": p["url"]})
    return items


# ---------------------------------------------------------------------------
# Title helpers
# ---------------------------------------------------------------------------

def parse_title(title: str) -> tuple[str | None, str]:
    """Extract VOL number and clean title from the episode title.

    Example: '槽点满满的生活…｜VOL.222' → ('222', '槽点满满的生活…')
    """
    m = VOL_RE.search(title)
    vol_number = m.group(1) if m else None
    parts = TITLE_SEP_RE.split(title)
    clean_parts = [p.strip() for p in parts if not VOL_RE.search(p)]
    clean_title = "、".join(clean_parts).strip() if clean_parts else title
    return vol_number, clean_title


def build_output_paths(base_dir: str, vol_number: str | None, clean_title: str) -> dict:
    """Return a dict of output path components based on the naming convention."""
    if vol_number:
        dir_name = f"VOL.{vol_number} | {clean_title}"
        images_dir_name = f"VOL.{vol_number} | 图片"
        summary_filename = f"VOL.{vol_number} | {clean_title}.md"
    else:
        dir_name = clean_title
        images_dir_name = "图片"
        summary_filename = f"{clean_title}.md"
    episode_dir = os.path.join(base_dir, dir_name)
    images_dir = os.path.join(episode_dir, images_dir_name)
    summary_path = os.path.join(episode_dir, summary_filename)
    return {
        "dir_name": dir_name,
        "images_dir_name": images_dir_name,
        "summary_filename": summary_filename,
        "episode_dir": episode_dir,
        "images_dir": images_dir,
        "summary_path": summary_path,
    }


# ---------------------------------------------------------------------------
# Network helpers
# ---------------------------------------------------------------------------

def _fetch(url: str, timeout: int = TIMEOUT_SECONDS) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _first_text(element, names):
    for name in names:
        val = element.findtext(name)
        if val:
            return val.strip()
    return ""


# ---------------------------------------------------------------------------
# Image download
# ---------------------------------------------------------------------------

def download_images(content_items: list[dict], images_dir: str) -> None:
    os.makedirs(images_dir, exist_ok=True)
    for ci in content_items:
        for img in ci["images"]:
            try:
                raw_url = img["url"].split("?")[0]
                ext = os.path.splitext(raw_url)[-1] or ".jpg"
                filename = f"img_{img['key']}{ext}"
                dest = os.path.join(images_dir, filename)
                data = _fetch(img["url"])
                with open(dest, "wb") as f:
                    f.write(data)
                img["local_path"] = dest
            except Exception as exc:
                img["local_path"] = None
                img["download_error"] = str(exc)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def _find_item(channel, episode: str | None):
    """Return the <item> matching *episode* (a VOL number), or the first item if None."""
    if episode is None:
        item = channel.find("item")
        if item is None:
            raise ValueError("No episode items found")
        return item
    target = f"VOL.{episode}"
    for item in channel.findall("item"):
        title = _first_text(item, ["title", "itunes:title"])
        if target.lower() in title.lower():
            return item
    raise ValueError(f"Episode {target} not found in RSS feed")


def main() -> int:
    output_dir = DEFAULT_OUTPUT_DIR
    skip_images = False
    episode = None
    args = sys.argv[1:]
    i = 0
    while i < len(args):
        if args[i] in ("--output-dir", "-o") and i + 1 < len(args):
            output_dir = args[i + 1]
            i += 2
        elif args[i] == "--skip-images":
            skip_images = True
            i += 1
        elif args[i].startswith("--episode"):
            if "=" in args[i]:
                episode = args[i].split("=", 1)[1]
            elif i + 1 < len(args):
                episode = args[i + 1]
                i += 1
            i += 1
        else:
            i += 1

    try:
        xml_bytes = _fetch(RSS_URL)
        root = ET.fromstring(xml_bytes)
        channel = root.find("channel")
        if channel is None:
            raise ValueError("RSS channel not found")
        item = _find_item(channel, episode)

        title = _first_text(item, ["title", "itunes:title"])
        pub_date = _first_text(item, ["pubDate"])
        guid = _first_text(item, ["guid"])
        link = _first_text(item, ["link"])

        enc = item.find("enclosure")
        audio_url = enc.get("url", "") if enc is not None else ""

        desc_html = _first_text(item, ["description"])
        parser = HTMLContentExtractor()
        parser.feed(desc_html)
        parser.close()
        content_items = build_content_items(parser.get_parts())

        vol_number, clean_title = parse_title(title)
        paths = build_output_paths(output_dir, vol_number, clean_title)

        if not skip_images:
            download_images(content_items, paths["images_dir"])

        shownotes_lines = [ci["text"] for ci in content_items]

        payload = {
            "podcast": "肥话连篇",
            "source_url": RSS_URL,
            "title": title,
            "vol_number": vol_number,
            "clean_title": clean_title,
            "pub_date": pub_date,
            "guid": guid,
            "link": link,
            "audio_url": audio_url,
            "paths": paths,
            "content_items": content_items,
            "shownotes_lines": shownotes_lines,
        }
        json.dump(payload, sys.stdout, ensure_ascii=False, indent=2)
        sys.stdout.write("\n")
        return 0
    except Exception as exc:
        json.dump({"error": str(exc), "source_url": RSS_URL}, sys.stderr, ensure_ascii=False)
        sys.stderr.write("\n")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())