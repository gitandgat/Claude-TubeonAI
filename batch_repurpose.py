#!/usr/bin/env python3
"""
Batch Content Repurposer (new TubeOnAI API)
===========================================
For a video or article you love:
  1. TubeOnAI's new API fetches the transcript (videos without captions are
     skipped so no credits are spent).
  2. Claude writes credited drafts for each platform (repurpose_local.py),
     with [brackets] for your own take. Nothing is invented.
  3. Saves output/YYYY-MM-DD/<title>.txt, and with --drafts also saves the
     LinkedIn and Facebook text as DRAFTS in Zernio. Nothing posts by itself.

Usage:
    python3 batch_repurpose.py https://www.youtube.com/watch?v=...
    python3 batch_repurpose.py URL1 URL2 --drafts
    python3 batch_repurpose.py URL --platforms linkedin,facebook --drafts

Old tubeonai.com/summaries/... links came from the closed API; use the
original YouTube link instead.
"""
from __future__ import annotations

import argparse
import datetime
import re
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from credited_writing import source_header
from repurpose_local import format_output, repurpose
from tubeonai_client import TubeonAIClient, TubeonAIError

ACCOUNTS = {"linkedin": "690940455f6fbb9ef8323070", "facebook": "6909409a5f6fbb9ef8323074"}
OUTPUT_DIR = Path("output") / datetime.date.today().isoformat()
MAX_SOURCE_CHARS = 12000


def safe_name(title: str) -> str:
    return re.sub(r"[^\w\- ]+", "", title).strip()[:80] or "repurposed"


def save_drafts(title: str, sections: dict, platforms: list[str]) -> list[str]:
    from zernio_client import ZernioClient
    z = ZernioClient()
    when = (datetime.date.today() + datetime.timedelta(days=1)).isoformat() + "T12:00:00"
    ids = []
    for key in ("linkedin", "facebook"):
        if key not in platforms or key not in sections:
            continue
        text = sections[key]
        resp = z.schedule_post(
            content=text, scheduled_for=when, timezone="America/Toronto",
            platforms=[{"platform": key, "accountId": ACCOUNTS[key], "customContent": text}],
            title=title[:90], is_draft=True)
        post = resp.get("post", resp) if isinstance(resp, dict) else {}
        ids.append(f"{key}:{post.get('_id') or post.get('id') or '?'}")
    return ids


def main() -> None:
    ap = argparse.ArgumentParser(description="Credited drafts from a video or article.")
    ap.add_argument("urls", nargs="+", help="YouTube video, article or public PDF links.")
    ap.add_argument("--platforms", help="Comma-separated subset (default: all).")
    ap.add_argument("--drafts", action="store_true",
                    help="Also save LinkedIn/Facebook text as Zernio drafts.")
    args = ap.parse_args()

    from prompts import PLATFORMS
    platforms = args.platforms.split(",") if args.platforms else list(PLATFORMS)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    tube = TubeonAIClient()
    failed = []

    for url in args.urls:
        if "tubeonai.com/summaries/" in url:
            print(f"\n✗ {url}\n  Old summary link from the closed API. Use the original video link.")
            failed.append(url)
            continue
        print(f"\n• {url}")
        try:
            t = tube.get_transcript(url)
            title = t["title"] or url
            source = source_header(title, t["url"]) + "\nTRANSCRIPT:\n" + t["text"][:MAX_SOURCE_CHARS]
            out = repurpose(source, title=title, platforms=platforms)
            labels = {PLATFORMS[k]["label"]: k for k in PLATFORMS}
            by_key = {labels[label]: text for label, text in out["sections"]}
            path = OUTPUT_DIR / f"{safe_name(title)}.txt"
            path.write_text(format_output(title, out["sections"]))
            print(f"  ✓ Saved {path}")
            if args.drafts:
                print(f"  ✓ Zernio drafts: {', '.join(save_drafts(title, by_key, platforms))}")
        except TubeonAIError as e:
            print(f"  ✗ Skipped: {e}")
            failed.append(url)
        except Exception as e:
            print(f"  ✗ Error: {e}")
            failed.append(url)

    if failed:
        print(f"\n{len(failed)} link(s) skipped: " + ", ".join(failed))


if __name__ == "__main__":
    main()
