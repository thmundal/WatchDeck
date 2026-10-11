from __future__ import annotations

import re
from urllib.parse import quote_plus

import httpx2

from app.config import get_settings
from app.models import Trailer

_VIDEO_ID = re.compile(r'"videoId":"([\w-]{11})"')
_SEARCH_URL = "https://www.youtube.com/results?search_query={query}"
_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}


class YouTubeTrailerSource:
    name = "youtube"

    def search(self, title: str, year: int | None = None) -> Trailer | None:
        if not title:
            return None
        query = f"{title} {year} official trailer".strip()
        try:
            resp = httpx2.get(
                _SEARCH_URL.format(query=quote_plus(query)),
                headers=_HEADERS,
                timeout=get_settings().http_timeout_seconds,
                follow_redirects=True,
            )
            resp.raise_for_status()
        except Exception:
            return None

        seen: set[str] = set()
        for video_id in _VIDEO_ID.findall(resp.text):
            if video_id in seen:
                continue
            seen.add(video_id)
            return Trailer(
                video_id=video_id,
                embed_url=f"https://www.youtube.com/embed/{video_id}",
                watch_url=f"https://www.youtube.com/watch?v={video_id}",
            )
        return None
