# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Pehle se fati hui awaaz sudharna.

YouTube par bahut se gaane pehle hi clipped aate hain - ya to unka master
hi aisa bana hai (loudness war ka asar), ya upload karte waqt fat gaye.

Un par seedha mastering lagane ka matlab hai fati hui awaaz ko aur saaf-saaf
fata hua sunana. Compressor aur limiter us kati hui choti ko bhi utna hi
sambhal kar aage bhejte hain.

adeclip kaam kaise karta hai: jahan awaaz chhat par chipak gayi hai, wahan
aas-paas ke sample dekh kar andaza lagata hai ki asli choti kahan hoti aur
us hisse ko dobara bana deta hai. Jaadu nahi hai - 5% clipping wali file
phir bhi kharab hi rahegi - par 0.5% tak saaf farak padta hai.
"""

from __future__ import annotations

from ..settings import DEFAULT, Config
from ..types import Measurement
from ..ffmpeg.graph import Graph
from ..ffmpeg import detect

# Isse kam par aksar ek-aadh sample hota hai jo kisi ko sunai nahi deta.
# adeclip apne aap me thoda dhundhlapan laata hai, isliye bina zarurat
# lagana theek nahi.
HAD_PCT = 0.02


def chahiye_kya(m: Measurement) -> bool:
    """Sudhaar lagana hai ya nahi."""
    return m.dynamics.clipped_pct >= HAD_PCT


def lagao(g: Graph, m: Measurement, config: Config = DEFAULT) -> Graph:
    if not chahiye_kya(m):
        return g

    if not detect.hai("adeclip"):
        g._notes.append("adeclip is ffmpeg me nahi hai - fati awaaz waisi hi rahegi")
        return g

    # window=55 ms, overlap=75% - ffmpeg ke apne default ke aas-paas.
    # Bahut bada window lene par awaaz par halki si dhundh aa jati hai.
    # arorder=8 - andaza lagane wale model ka star. Isse zyada par kharcha
    # badhta hai aur fayda lagbhag utna hi rehta hai.
    g.add(
        "adeclip=window=55:overlap=75:arorder=8:threshold=10:hsize=1000:method=s",
        why=f"declip ({m.dynamics.clipped_pct:.2f}% sample chhat par the)",
    )
    return g
