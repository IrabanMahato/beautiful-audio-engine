# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Upar-niche jaate gaane ko barabar karna.

Kuch gaane aise hote hain - shuruaat dheemi, beech me achanak tez, phir
wapas dheemi. Sunne wale ko baar-baar volume chhuna padta hai. Group me
baj raha ho to aur bura, kyunki har kisi ka speaker alag hai.

Iska ilaj compressor NAHI hai, aur yahi sabse aam galti hai.

Compressor pal-bhar ki awaaz dekhta hai - milliseconds ki. Use upar-niche
jaate gaane par lagane se wo har pal jhatke marta hai, aur gaane ki saans
nikal deta hai.

Chahiye ek LEVELER - jo minuton ke paimane par dekhe. Jaise koi insaan
mixer ke paas baitha ho aur dhire-dhire fader upar-niche kar raha ho.
Awaaz barabar ho jati hai, par gaana zinda rehta hai.

dynaudnorm ka lamba window thik yahi karta hai.
"""

from __future__ import annotations

from ..settings import DEFAULT, Config
from ..types import Measurement, Profile
from ..ffmpeg.graph import Graph
from ..ffmpeg import detect

# EBU kehta hai ki prasaaran ke liye LRA 8 se niche rehna chahiye. Usse
# upar wale gaane sunne wale ko pareshan karte hain.
LRA_HAD = 8.0


def chahiye_kya(m: Measurement) -> bool:
    return m.loudness.lra > LRA_HAD


def lagao(g: Graph, m: Measurement, p: Profile, config: Config = DEFAULT) -> Graph:
    if not p.needs_stabilize:
        return g

    if not detect.hai("dynaudnorm"):
        g._notes.append("dynaudnorm nahi hai - gaana upar-niche hi rahega")
        return g

    # f=500   - ek frame aadha second ka
    # g=31    - 31 frame ka window = lagbhag 15 second
    #
    # Yahi lamba window ise compressor se alag banata hai. Wo gaane ke
    # dhanche ko chhuta nahi, sirf lambe daur ki awaaz barabar karta hai.
    #
    # m=4     - ek baar me 4 guna se zyada nahi badhayega. Bina iski seema
    #           ke khamoshi wale hisson me shor uth aata hai - aur wahi
    #           sabse pehli cheez hai jo log pakadte hain.
    # s=12    - compress karne ki halki seema
    # p=0.92  - target peak, thoda niche taki aage jagah bache
    g.add(
        "dynaudnorm=f=500:g=31:p=0.92:m=4:r=0.0:n=1:c=1:b=1:s=12",
        why=f"sthir kiya (LRA {m.loudness.lra:.1f} tha, {LRA_HAD:g} se upar)",
    )
    return g
