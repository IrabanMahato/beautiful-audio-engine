# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Terminal se engine chalane wala hissa.

    python -m beautifulaudio jaanch              # ffmpeg me kya hai
    python -m beautifulaudio napo gaana.mp3      # naap dekho
    python -m beautifulaudio banao gaana.mp3 -o naya.opus --check
    python -m beautifulaudio effects             # saare effect

Bot ko iski zarurat nahi hai - wo seedha Engine istemal karta hai. Ye
jaanch ke liye hai: naya VPS set karne ke baad 'jaanch', aur jab kisi
gaane me kuch ajeeb lage to usi file par 'napo'.
"""

from __future__ import annotations

from .__main__ import main

__all__ = ["main"]
