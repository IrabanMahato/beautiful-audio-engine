# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""ffprobe - gaane ki buniyadi jaankari.

Lambai, sample rate, channel. Ye naapein nahi hain, sirf file ke apne bare
me likhi hui baatein - isliye ffprobe se seedha mil jati hain, bina poora
gaana padhe.
"""

from __future__ import annotations

import json

from ..errors import AnalysisFailed
from .run import run


async def duration_aur_format(
    source: str,
    *,
    timeout: float | None = None,
) -> dict:
    """Lambai, sample rate, channel aur codec."""
    args = [
        "-print_format", "json",
        "-show_entries", "format=duration,bit_rate:stream=codec_name,sample_rate,channels,bit_rate",
        "-select_streams", "a:0",
        source,
    ]
    code, out, err = await run(args, timeout=timeout, binary="ffprobe")
    if code != 0:
        tail = "\n".join(err.decode("utf-8", "replace").strip().splitlines()[-4:])
        raise AnalysisFailed(f"ffprobe se jaankari nahi mili:\n{tail}")

    try:
        raw = json.loads(out.decode("utf-8", "replace") or "{}")
    except json.JSONDecodeError as e:
        raise AnalysisFailed(f"ffprobe ka jawab padha nahi gaya: {e}") from e

    fmt = raw.get("format") or {}
    streams = raw.get("streams") or [{}]
    s = streams[0] if streams else {}

    # Live stream par duration nahi hota - 0 theek hai, galti nahi
    try:
        dur = float(fmt.get("duration") or 0.0)
    except (TypeError, ValueError):
        dur = 0.0

    return {
        "duration": round(dur, 3),
        "sample_rate": _int(s.get("sample_rate"), 48000),
        "channels": _int(s.get("channels"), 2),
        "codec": s.get("codec_name") or "unknown",
        "bit_rate": _int(s.get("bit_rate") or fmt.get("bit_rate"), 0),
    }


def _int(v, default: int) -> int:
    try:
        return int(v)
    except (TypeError, ValueError):
        return default
