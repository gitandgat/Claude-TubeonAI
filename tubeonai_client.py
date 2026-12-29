"""
TubeOnAI client for the new REST API (/v1/ai/*).

The old developer API (/api/developer/v1/...) turns off on January 15, 2027.
The new API gives transcripts, saved sources, Overviews and the credit balance.
It has no "prompts" or "repurpose" endpoints, so the writing step now happens
here with Claude (see health_drafts.py and repurpose_local.py).

Key: TubeOnAI > Settings > AI & developer tools > API > Create key.
New keys start with "toa_live_". Put it in .env as TUBEONAI_API_KEY.
"""
import os
import time

import requests

BASE_URL = os.getenv("TUBEONAI_API_URL", "https://app.tubeonai.com").rstrip("/")


class TubeonAIError(RuntimeError):
    """A TubeOnAI call failed. .code holds the API's error code when given."""

    def __init__(self, message: str, code: str | None = None):
        super().__init__(message)
        self.code = code


class TubeonAIClient:
    def __init__(self, api_key: str | None = None, base_url: str = BASE_URL,
                 timeout: int = 20):
        self.api_key = api_key or os.getenv("TUBEONAI_API_KEY", "")
        if not self.api_key:
            raise TubeonAIError("TUBEONAI_API_KEY is not set.")
        if not self.api_key.startswith("toa_live_"):
            print("  Note: new TubeOnAI keys start with toa_live_. "
                  "An old key stops working on January 15, 2027.")
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        })

    # ── low level ────────────────────────────────────────────────────────────
    def _call(self, method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
        resp = self.session.request(method, f"{self.base_url}{path}",
                                    json=body, timeout=self.timeout)
        try:
            data = resp.json()
        except ValueError:
            data = {}
        if resp.status_code >= 400:
            err = data.get("error", {}) if isinstance(data, dict) else {}
            raise TubeonAIError(
                f"TubeOnAI {resp.status_code}: {err.get('message') or resp.text[:200]}",
                code=err.get("code"),
            )
        return resp.status_code, data

    # ── account ──────────────────────────────────────────────────────────────
    def account(self) -> dict:
        """Plan, credits left and free transcripts left today. Spends nothing."""
        return self._call("GET", "/v1/ai/account")[1]

    # ── transcripts ──────────────────────────────────────────────────────────
    def get_transcript(self, url: str, max_wait: int = 600,
                       allow_paid: bool = False) -> dict:
        """Fetch a full transcript for a YouTube video, article or public PDF.

        allow_paid=False (default) means a video without captions is skipped
        instead of being transcribed from audio for credits.

        Returns {id, title, url, kind, text, library_url}.
        """
        status, data = self._call("POST", "/v1/ai/transcript",
                                  {"url": url, "allow_paid_transcription": allow_paid})
        item_id = data.get("id")
        waited = 0
        while status == 202:
            if data.get("status") == "waiting":
                raise TubeonAIError(
                    f"Transcript not available yet ({data.get('reason') or data.get('stage')}).",
                    code="WAITING")
            pause = int(data.get("retry_after_sec") or 5)
            if waited + pause > max_wait:
                raise TubeonAIError("Transcript still processing; try again later.",
                                    code="TIMEOUT")
            time.sleep(pause)
            waited += pause
            status, data = self._call("POST", "/v1/ai/transcript",
                                      {"id": item_id, "poll_only": True})

        source = data.get("source") or {}
        pages = [data.get("content") or ""]
        cursor = data.get("next_cursor")
        while cursor:
            _, page = self._call("POST", "/v1/ai/transcript",
                                 {"id": data["id"], "cursor": cursor})
            pages.append(page.get("content") or "")
            cursor = page.get("next_cursor")

        return {
            "id": data.get("id"),
            "title": source.get("title", ""),
            "url": source.get("url", url),
            "kind": source.get("kind", ""),
            "text": "\n".join(p for p in pages if p),
            "library_url": data.get("library_url", ""),
        }

    # ── old API (closed) ─────────────────────────────────────────────────────
    def _closed(self, *_, **__):
        raise TubeonAIError(
            "The old TubeOnAI summary/prompt/repurpose API closes on January 15, 2027. "
            "Use get_transcript() and write with Claude (health_drafts.py, repurpose_local.py).",
            code="OLD_API_CLOSED")

    create_summary = wait_for_summary = get_summary = _closed
    create_prompt = list_prompts = create_repurpose = wait_for_repurpose = _closed
