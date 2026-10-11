from __future__ import annotations

import re

# JustWatch's standardWebURL is already a deep link for most services. A few
# services point at a detail/landing page instead of the player; rewrite those.
_NETFLIX_TITLE = re.compile(
    r"^(?P<base>https?://[^/]*netflix\.com)(?:/[a-z]{2}(?:-[a-z]{2})?)?/title/(?P<id>\d+)",
    re.IGNORECASE,
)


def play_url(provider: str, url: str) -> str:
    """Return a best-effort URL that opens the player directly, if known."""
    if not url:
        return url
    if provider == "netflix":
        match = _NETFLIX_TITLE.match(url)
        if match:
            return f"{match.group('base')}/watch/{match.group('id')}"
    return url
