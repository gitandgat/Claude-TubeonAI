#!/usr/bin/env python3
"""
Retired (Dec 29, 2026).

This bot used to post 5 health videos a day straight to LinkedIn, Instagram,
Facebook and TikTok, written as if the ideas were Sahawat's own experience,
using TubeOnAI's old API (closing Jan 15, 2027).

It now runs health_drafts.py instead: 2 credited LinkedIn drafts a day, saved
in Zernio for review. Nothing posts by itself. The old code is in git history.
"""
from health_drafts import main

if __name__ == "__main__":
    main()
