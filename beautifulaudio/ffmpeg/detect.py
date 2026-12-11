# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""ffmpeg me kaun-kaun se filter hain, ye ek baar dekh lena.

Har distro ka ffmpeg alag tarah se bana hota hai. Ubuntu wale me lagbhag sab
hota hai, par kahin-kahin asubboost ya rubberband gayab milta hai.

Engine ko peechhe hatna aata hai - par uske liye pehle jaanna padta hai ki
kya maujood hai. Ye jaanch shuru me ek baar hoti hai, phir yaad rakhi jati
hai. Har gaane par ffmpeg se poochhna bewakoofi hogi.
"""

from __future__ import annotations

import asyncio
import re

from ..errors import BeautifulAudioError
from .graph import yaad_rakho
from .run import run, which

# Engine inhi par tika hai. Pehla hissa wo jo bina nahi chalega.
ZARURI = (
    "loudnorm", "alimiter", "acompressor", "equalizer",
    "highpass", "lowpass", "volume", "aformat", "ebur128",
)

# Ye na ho to kaam chal jata hai, bas kuch feature kam ho jate hain.
ACHCHA_HO_TO = (
    "asubboost",        # asli sub-bass paida karna
    "stereotools",      # chaudai aur karaoke
    "apulsator",        # DJ pumping
    "aphaser", "flanger",
    "aecho",
    "adeclip",          # fati hui awaaz sudharna
    "afftdn",           # shor hatana
    "asetrate", "atempo", "rubberband",   # nightcore / slowed
    "sidechaincompress",
    "asendcmd",         # DJ Special ke sweep
    "dynaudnorm",       # sthir karna
    "pan", "adelay", "aresample", "acrossfade",
)

_jaanch_ho_chuki = False
_lock = asyncio.Lock()
_mile: set[str] = set()


async def jaancho(force: bool = False) -> set[str]:
    """ffmpeg se poochho ki uske paas kya hai.

    Ek baar chalti hai. Dubara bulane par yaad kiya hua lauta deti hai.
    """
    global _jaanch_ho_chuki

    async with _lock:
        if _jaanch_ho_chuki and not force:
            return set(_mile)

        which("ffmpeg")          # na ho to yahin saaf galti

        _code, out, _err = await run(["-filters"], timeout=15.0)
        text = out.decode("utf-8", "replace")

        # Har line aisi hoti hai:
        #  " T.C highpass   A->A   Apply a high-pass filter..."
        # Pehla hissa jhande hain, uske baad naam.
        found: set[str] = set()
        for line in text.splitlines():
            m = re.match(r"^\s*[A-Z.]{1,4}\s+([A-Za-z0-9_]+)\s+[AVN|]+->", line)
            if m:
                found.add(m.group(1))

        _mile.clear()
        _mile.update(found)
        for name in ZARURI + ACHCHA_HO_TO:
            yaad_rakho(name, name in found)

        _jaanch_ho_chuki = True
        return set(found)


async def kami_batao() -> list[str]:
    """Zaruri filter me se kya-kya nahi mila."""
    mile = await jaancho()
    return [f for f in ZARURI if f not in mile]


def hai(name: str) -> bool:
    """Jaanch ke baad - ye filter maujood hai ya nahi.

    Jaanch se pehle True lauta deta hai. Wajah: engine ko shuruaat me rokna
    nahi chahiye. Jo filter sach me nahi hoga, ffmpeg wahin saaf galti dega.
    """
    if not _jaanch_ho_chuki:
        return True
    return name in _mile


# ffmpeg ka version. Ye ek baar poochha jata hai aur yaad rakha jata hai -
# banner me dikhane ke liye, aur jab koi bataye ki "mere yahan ye filter
# nahi chal raha" to pehla sawal yahi hota hai ki kaun sa build hai.
_version: str | None = None


async def ffmpeg_version() -> str:
    """ffmpeg ka version, jaise "7.1.2". Pata na chale to "unknown"."""
    global _version
    if _version is not None:
        return _version

    try:
        _code, out, err = await run(["-version"], timeout=10.0)
    except BeautifulAudioError:
        _version = "unknown"
        return _version

    # Pehli line aisi hoti hai:
    #   ffmpeg version 7.1.2-1ubuntu1 Copyright (c) 2000-2025 ...
    # Distro apna hissa jod dete hain (-1ubuntu1), isliye sirf shuruaati
    # number uthate hain.
    text = (out or err).decode("utf-8", "replace")
    m = re.search(r"ffmpeg version (\S+)", text)
    if not m:
        _version = "unknown"
        return _version

    kachcha = m.group(1)
    saaf = re.match(r"n?(\d+(?:\.\d+)*)", kachcha)
    _version = saaf.group(1) if saaf else kachcha
    return _version
