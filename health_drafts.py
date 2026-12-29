#!/usr/bin/env python3
"""
Health video drafts (replaces the old 5-a-day health bot)
==========================================================
Each morning:
  1. Finds 1-2 fresh health videos on YouTube (health_video_finder).
  2. Gets each transcript from TubeOnAI's new API (free when captions exist;
     videos without captions are skipped, so no credits are spent).
  3. Claude writes a LinkedIn post that credits the video and leaves
     [brackets] for Sahawat's own take. Nothing is invented.
  4. Saves it as a DRAFT in Zernio (LinkedIn only). Nothing posts by itself.

Sahawat reads the drafts in Zernio, fills the brackets, and schedules the
ones he likes.

Usage:
    python3 health_drafts.py                 # 2 drafts from fresh videos
    python3 health_drafts.py --count 1
    python3 health_drafts.py --url https://www.youtube.com/watch?v=...
    python3 health_drafts.py --dry-run       # print only, save nothing
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import sys
import time
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from ai_client_factory import get_ai_client
from credited_writing import CREDIT_RULES, source_header
from tubeonai_client import TubeonAIClient, TubeonAIError

LINKEDIN_ID = "690940455f6fbb9ef8323070"
LOG_DIR = Path("logs")
MAX_SOURCE_CHARS = 12000

POST_BRIEF = """Write one LinkedIn post from the source below.

- Open with one plain, specific line about the idea (not "I watched..." as the very first words, and never "Here's", "Key", "In this").
- Credit the video and its creator in the first two or three lines.
- 80-220 words, short paragraphs, no bullet lists.
- One to three [bracket] placeholders where Sahawat's own take goes.
- End with one simple question, then #CrosswalkWisdom and one or two more hashtags.
- Output only the post text."""


def write_post(provider, client, source: str) -> str:
    user = f"{POST_BRIEF}\n\n{source}"
    if provider == "claude":
        resp = client.messages.create(
            model="claude-haiku-4-5-20251001", max_tokens=700,
            system=CREDIT_RULES, messages=[{"role": "user", "content": user}])
    else:
        resp = client.create(messages=[{"role": "user", "content": user}],
                             system=CREDIT_RULES, max_tokens=700)
    return resp.content[0].text.strip()


def save_draft(text: str, title: str) -> str:
    """Save a LinkedIn draft in Zernio. Returns the post id."""
    from zernio_client import ZernioClient
    tomorrow_noon = (datetime.date.today() + datetime.timedelta(days=1)).isoformat() + "T12:00:00"
    resp = ZernioClient().schedule_post(
        content=text,
        scheduled_for=tomorrow_noon,          # only a suggestion; isDraft wins
        timezone="America/Toronto",
        platforms=[{"platform": "linkedin", "accountId": LINKEDIN_ID,
                    "customContent": text}],
        title=title[:90],
        is_draft=True,
    )
    post = resp.get("post", resp) if isinstance(resp, dict) else {}
    return post.get("_id") or post.get("id") or ""


def pick_videos(args) -> list[dict]:
    if args.url:
        return [{"title": "", "url": u, "channel": ""} for u in args.url]
    from health_video_finder import get_fresh_videos
    return get_fresh_videos(args.count)


def main() -> None:
    ap = argparse.ArgumentParser(description="Credited health video drafts for review.")
    ap.add_argument("--count", type=int, default=2, help="How many drafts (default 2).")
    ap.add_argument("--url", action="append", help="A specific video URL (repeatable).")
    ap.add_argument("--dry-run", action="store_true", help="Print drafts, save nothing.")
    args = ap.parse_args()

    LOG_DIR.mkdir(exist_ok=True)
    today = datetime.date.today()
    print(f"\n=== Health video drafts  {today} ===")

    try:
        tube = TubeonAIClient()
    except TubeonAIError as e:
        sys.exit(f"Error: {e}")
    if not args.dry_run and not os.getenv("ZERNIO_API_KEY"):
        sys.exit("Error: ZERNIO_API_KEY not set")

    provider, ai = get_ai_client()
    videos = pick_videos(args)
    if not videos:
        sys.exit("No new videos found.")

    log = {"date": str(today), "results": []}
    for v in videos:
        print(f"\n• {v.get('title') or v['url']}")
        result = {"url": v["url"], "title": v.get("title", ""), "saved": False}
        try:
            t = tube.get_transcript(v["url"])
            title = v.get("title") or t["title"]
            source = source_header(title, t["url"], v.get("channel", "")) + \
                "\nTRANSCRIPT:\n" + t["text"][:MAX_SOURCE_CHARS]
            post = write_post(provider, ai, source)
            post = f"{post}\n\nVideo: {t['url']}"
            result.update(title=title, post=post)
            print("-" * 60 + f"\n{post}\n" + "-" * 60)
            if not args.dry_run:
                result["zernio_id"] = save_draft(post, title)
                result["saved"] = True
                print("  ✓ Saved as a draft in Zernio (not scheduled)")
        except TubeonAIError as e:
            result["error"] = f"{e.code}: {e}" if e.code else str(e)
            print(f"  ✗ Skipped: {result['error']}")
        except Exception as e:
            result["error"] = str(e)
            print(f"  ✗ Error: {e}")
        log["results"].append(result)
        time.sleep(2)

    (LOG_DIR / f"health_drafts_{today}.json").write_text(json.dumps(log, indent=2))
    saved = sum(r["saved"] for r in log["results"])
    print(f"\nDone: {saved} draft(s) saved for review.")


if __name__ == "__main__":
    main()
