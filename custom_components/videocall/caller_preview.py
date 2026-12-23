"""Caller preview (fork node, SPEC §14a): decide whether a ringing call carries a
live preview of the caller, and describe where it is.

While a call rings, a caller whose device allows it publishes its camera (video
only) to its own stream on a go2rtc relay; ringing endpoints whose device allows
it watch that stream behind Answer/Decline. The call itself is untouched: no
media flows between the two parties until someone answers.

  in:  data (VideoCallData: .caller_preview_url), caller Endpoint, media str
  out: preview_for_call() -> {"webrtc_url", "stream"} or None
       shows_preview(endpoint) -> bool

The stream is named after the caller's HA area, so the relay can bind each
publishing device to exactly one stream. Which devices may publish at all is
the relay's own access rule (by device address), not this module's; devices
the relay refuses simply show nothing.
"""
from __future__ import annotations

import re

from .models import Endpoint

# the same plain-name rule the relay enforces (lowercase, digits, underscore)
_STREAM_RE = re.compile(r"^[a-z0-9_]+$")


def preview_for_call(data, caller: Endpoint, media: str) -> dict | None:
    """The caller's preview descriptor, or None when this call has none."""
    url = data.caller_preview_url
    if not url or media != "video" or not caller.preview_send:
        return None
    stream = caller.area_id or ""
    if not _STREAM_RE.match(stream):
        return None
    return {"webrtc_url": url, "stream": stream}


def shows_preview(endpoint: Endpoint) -> bool:
    """Does this ringing endpoint want to see a caller's preview?"""
    return bool(endpoint.preview_show)
