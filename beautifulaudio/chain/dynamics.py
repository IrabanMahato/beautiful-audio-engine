# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Glue compressor - gaane ko jodne wala.

"Glue" naam isliye ki iska kaam gaane ke tukdon ko ek saath bandhna hai,
unhe kuchlna nahi. Dhire attack, halka ratio, dheere release.

Yahi wo jagah hai jahan zyadatar bot galti karte hain. Wo tez attack aur
bhaari ratio lagate hain, jisse gaana "tez" to ho jata hai par uski chot
(transient) mar jati hai - kick ka thump chala jata hai aur gaana sapaat
sunai dene lagta hai.

Hum ulta karte hain. 28 ms ka attack kick ko poora nikal jaane deta hai,
phir compressor baad me aata hai.
"""

from __future__ import annotations

from ..settings import DEFAULT, Config
from ..types import Measurement, Profile
from ..ffmpeg.graph import Graph
from ..ffmpeg import detect


def glue(g: Graph, m: Measurement, p: Profile, config: Config = DEFAULT) -> Graph:
    """Halka sa jodne wala compressor."""
    if not detect.hai("acompressor"):
        return g

    s = config.softness
    ratio = s.comp_ratio
    attack = s.comp_attack_ms
    thresh_db = -18.0

    # Pehle se kuchla hua gaana - use aur kuchlne ka koi fayda nahi, sirf
    # nuksaan. Ratio lagbhag band kar dete hain.
    if m.is_squashed:
        ratio = 1.4
        thresh_db = -12.0
        g._notes.append(
            f"compressor halka rakha (crest {m.dynamics.crest_db:.1f} dB - pehle se kuchla hua)"
        )
    # Bahut khula hua gaana (classical, acoustic) - thoda zyada baandhna
    # theek hai, par phir bhi narmi se
    elif m.dynamics.crest_db > 18.0:
        ratio = 2.6
        thresh_db = -20.0

    # Kamzor source par compressor ko kam kaam karne dete hain. Wajah ye
    # hai ki compressor dheeme hisson ko upar uthata hai - aur kamzor
    # source me dheeme hisson me asli awaaz kam, shor zyada hota hai.
    # Poora ratio lagane par wahi shor saaf sunai dene lagta hai, aur
    # beech-beech me "pump" bhi karta hai.
    if p.compress_guna < 1.0:
        naya = 1.0 + (ratio - 1.0) * p.compress_guna
        g._notes.append(
            f"compressor ratio {ratio:g} se {naya:.2f} par laya "
            f"(source ka darja {p.quality:.0f}/100 - warna uska shor ubharta)"
        )
        ratio = naya

    # ffmpeg ka acompressor threshold ko ratio me leta hai, dB me nahi.
    # 10^(dB/20) se badalte hain.
    thresh = 10 ** (thresh_db / 20.0)

    g.add(
        f"acompressor="
        f"threshold={thresh:.6f}:"
        f"ratio={ratio:g}:"
        f"attack={attack:g}:"
        f"release={s.comp_release_ms:g}:"
        f"makeup=1:"
        f"knee=6:"            # gol mod - achanak shuru hone par 'pump' sunai deta hai
        f"detection=rms:"     # peak par chalane se transient par jhatka lagta hai
        f"link=average",      # dono channel ek saath - warna stereo ghoomne lagta hai
        why=f"glue compressor (ratio {ratio:g}, attack {attack:g} ms - chot bachane ke liye)",
    )
    return g
