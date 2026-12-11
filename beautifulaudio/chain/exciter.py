# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Chamak laana - par EQ chadhaye bina.

Ye hamari "soft" wali soch ka sabse sundar hissa hai.

Jab gaana dabba-band lage, to aam tarika hai upar ki awaaz chadha dena.
Par usme do dikkat hain:

  1. Jo awaaz source me hai hi nahi, use chadhane se sirf shor uthta hai.
     Ghatiya bitrate wali file me 16 kHz ke upar kuch hota hi nahi.

  2. 2-5 kHz chadhane par chamak to aati hai, par chubhan ke saath.

Exciter alag kaam karta hai: wo upar ki awaaz chadhata nahi, BANATA hai.
Maujooda awaaz se uske upari sur (harmonics) paida karta hai aur unhe
halke se milata hai. Kaan unhe "khulapan" samajhta hai, aur kyunki wo
asli awaaz se hi bane hain, wo bemel nahi lagte.

Tape aur valve wale zamane me yahi apne aap hota tha - unhi ki "warmth"
ki baat log aaj tak karte hain.
"""

from __future__ import annotations

from ..settings import DEFAULT, Config
from ..types import Measurement, Profile
from ..ffmpeg.graph import Graph
from ..ffmpeg import detect


def chahiye_kya(m: Measurement) -> bool:
    """Exciter tabhi lagana jab gaana sach me band lage.

    Teen shart:
      - upar ki urja kam ho
      - source me upar jagah bachi ho (warna shor banega)
      - gaana pehle se chamakdaar na ho
    """
    if m.spectrum.air_energy > 0.0015:
        return False                        # pehle se khula hai
    if m.spectrum.bandwidth_hz < 13000.0:
        return False                        # source me jagah hi nahi
    if m.spectrum.centroid_hz > 3000.0:
        return False                        # pehle se chamakdaar
    return True


def lagao(g: Graph, m: Measurement, p: Profile, config: Config = DEFAULT) -> Graph:
    """Halka sa exciter - upari sur paida karke milana."""
    if not chahiye_kya(m):
        return g
    if not p.allow_exciter:
        # Source ka darja kam hai. Exciter maujood awaaz par naye upari sur
        # banata hai - aur jab maujood awaaz me shor aur encoding ki gadbad
        # hai, to wo naye sur usi gadbad ke bante hain.
        g._notes.append(
            f"exciter nahi lagaya (source ka darja {p.quality:.0f}/100 - "
            f"usse sirf uska shor chamakta)"
        )
        return g
    if not detect.hai("aexciter"):
        # aexciter har build me nahi hota. Uske bina halki si saturation
        # se bhi kuch upari sur bante hain - utna sundar nahi, par kaam
        # chal jata hai.
        g.add("aeval=val(ch)+0.045*val(ch)*val(ch)*val(ch):c=same",
              why="halki saturation se upari sur (aexciter nahi hai)")
        return g

    # level_in/out 1 - awaaz ka star nahi badalna
    # amount 1.2 - kitne upari sur banane hain. 3 se upar par gaana
    #              "sasta" aur dhaatu jaisa lagne lagta hai.
    # blend 0 - beech ka rasta, na bahut garam na bahut thanda
    # freq 7500 - isse upar ke sur banenge
    g.add(
        "aexciter=level_in=1:level_out=1:amount=1.2:drive=7:blend=0:freq=7500:ceil=15000:listen=0",
        why="exciter - upari sur banakar khulapan laya (EQ chadhaye bina)",
    )
    return g
