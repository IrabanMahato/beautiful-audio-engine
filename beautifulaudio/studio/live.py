# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Bajte-bajte effect badalna.

Ye ek aisi cheez hai jiske bare me soch kar aksar galat raasta chuna jata
hai, isliye pehle saaf kar dena zaruri hai ki kya mumkin hai aur kya nahi.

JO MUMKIN NAHI HAI:
ffmpeg ka filter graph ek baar ban jaane ke baad badla nahi ja sakta.
Filter jodna ya hatana matlab naya graph, aur naya graph matlab stream
dobara shuru. Isliye "chalte gaane me Reverb jod do" seedhe nahi ho sakta.

JO MUMKIN HAI:
Jin filter ko command bheji ja sakti hai (jinke option par 'T' ka nishan
hai), unki setting badli ja sakti hai - graph wahi rehta hai. Jaise
volume, equalizer ka gain, highpass ki frequency.

ISLIYE HAMARA TARIKA:
Saare effect pehle se graph me rakh dete hain, par 0 par - yani lage hue
par bemtlab. User jab koi effect chalu kare, to hum uska gain 0 se uthate
hain. Graph nahi badalta, gaana nahi rukta.

Iski ek keemat hai: 17 effect hamesha graph me rahenge, chahe koi chalu
ho ya na ho. Isliye ye sirf un effect par chalta hai jo sasta hain (EQ
wale). Jo mehnge hain (speed badalna, 8D, DJ Special) wo is tarah nahi
jod sakte - unke liye stream dobara shuru karna hi padega.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..errors import InvalidPreset
from .rack import lo

# Ye effect bajte-bajte badle ja sakte hain - inme sirf gain badalta hai
JEEVIT = ("bass", "bass_strong", "bass_monster", "crisp", "vocal")

# Ye nahi - inme awaaz ki banavat hi badalti hai
RUKNA_PADEGA = ("nightcore", "slowed", "vaporwave", "8d", "dj_special",
                "dj_party", "wide", "reverb", "hall", "echo",
                "telephone", "lofi")


@dataclass(slots=True)
class LiveSlot:
    """Graph me ek jagah jahan effect baitha hai, chalu ya band."""

    naam: str
    filter_naam: str          # ffmpeg me iska label, jaise 'equalizer@live_bass'
    chalu: bool = False
    taakat: float = 1.0


def jeevit_hai(naam: str) -> bool:
    """Ye effect bajte-bajte badla ja sakta hai?"""
    return naam.lower().strip() in JEEVIT


def kyun_nahi(naam: str) -> str | None:
    """Agar nahi badal sakte to wajah - user ko batane ke liye."""
    n = naam.lower().strip()
    if n in JEEVIT:
        return None
    if n in RUKNA_PADEGA:
        e = lo(n)
        return (
            f"{e.dikhao} bajte-bajte nahi lag sakta - iske liye gaana "
            f"dobara shuru karna padega"
        )
    return None


def command(slot: LiveSlot, naya_gain_db: float) -> str:
    """Ek command jo chalte graph ko bheji ja sakti hai.

    py-tgcalls ya ffmpeg ke command interface se bheji jati hai. Shakal
    wahi hai jo asendcmd me hoti hai, par bina samay ke - kyunki ye abhi
    chalni hai.

    DHYAN: nishana POORA roop hona chahiye (equalizer@live_bass), sirf
    label nahi. Ye jaanch kar pata chala tha - sirf label dene par ffmpeg
    use dhoondh hi nahi pata, aur chupchap kuch nahi karta.
    """
    return f"{slot.filter_naam} gain {naya_gain_db:.2f}"


def graph_hissa(naam: str) -> str:
    """Graph me wo jagah banao jahan baad me effect aa sakta hai.

    Gain 0 par - yani filter laga hua hai par kuch kar nahi raha. Baad me
    command bhej kar ise uthaya ja sakta hai.
    """
    n = naam.lower().strip()
    if n not in JEEVIT:
        raise InvalidPreset(f"{n} ke liye live slot nahi ban sakta")

    freq = {
        "bass": 50.0, "bass_strong": 50.0, "bass_monster": 50.0,
        "crisp": 11500.0, "vocal": 1800.0,
    }[n]
    q = {"bass": 0.9, "bass_strong": 0.9, "bass_monster": 0.9,
         "crisp": 0.7, "vocal": 1.4}[n]

    return f"equalizer@live_{n}=f={freq:g}:t=q:w={q:g}:g=0"


def slot_banao(naam: str) -> LiveSlot:
    n = naam.lower().strip()
    return LiveSlot(naam=n, filter_naam=f"equalizer@live_{n}")
