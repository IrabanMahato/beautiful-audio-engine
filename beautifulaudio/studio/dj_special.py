# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""DJ Special - wo jo asli DJ karta hai.

DJ Party Mode lagatar chalta hai - ek hi dhadkan poore gaane me. Ye alag
hai: ismein CHEEZEN HOTI HAIN. Build-up aata hai, drop girta hai, filter
ghoomta hai.

Asli DJ ke paas ek knob hota hai jo awaaz ko dhire-dhire patla karta jata
hai - sirf upar ki awaaz bachti hai, bass gayab ho jata hai. Bheed ka
intezar badhta hai. Phir ek jhatke me wo knob wapas - aur poori awaaz
ek saath lautti hai. Wahi "drop" hai.

ffmpeg me filter ki setting bajte-bajte badalna seedha nahi hota. Par
asendcmd se hota hai: ek list banao ki kis second par kya badalna hai,
aur ffmpeg use samay par chala deta hai.

Chakra gaane ki apni dhadkan par chalta hai - 16 beat ka build-up, phir
drop. 16 beat isliye ki lagbhag har dance gaana 4 bar ke tukdon me bana
hota hai, aur wahi kaan ko swabhavik lagta hai.
"""

from __future__ import annotations

from ..settings import DEFAULT, Config
from ..types import Measurement
from ..ffmpeg import detect
from .rack import register

DEFAULT_BPM = 120.0

# Ek chakra kitni beat ka - 16 beat = 4 bar
BEAT_PER_CHAKRA = 16

# Kitne chakra banane hain. Har chakra ke liye alag command chahiye,
# isliye ye seedha gaane ki lambai se juda hai.
MAX_CHAKRA = 40


@register(
    "dj_special",
    "DJ Special",
    "🔊",
    "filter sweep, build-up aur drop - jaise asli DJ bajata hai",
    takrav=("dj_party",),
    kram=61,
)
def banao(m: Measurement, config: Config = DEFAULT, taakat: float = 1.0) -> str | None:
    if not detect.hai("asendcmd"):
        return None

    bpm = m.bpm or DEFAULT_BPM
    beat = 60.0 / bpm
    chakra = beat * BEAT_PER_CHAKRA           # ek poore chakra ka samay

    # Gaana kitna lamba hai, utne chakra
    lambai = m.duration if m.duration > 0 else 240.0
    kitne = min(MAX_CHAKRA, max(1, int(lambai / chakra)))

    # Pehla chakra chhod dete hain. Gaane ke shuru me hi sweep lagane par
    # sunne wale ko lagta hai kuch toot gaya - use pehle gaana pehchanne
    # ka mauka chahiye.
    cmds: list[str] = []
    for i in range(1, kitne):
        shuru = i * chakra

        # --- build-up: 12 beat me dhire-dhire bass kaatna ---
        # highpass ki frequency 20 Hz se 900 Hz tak uthati hai. Awaaz
        # patli hoti jaati hai, bheed ka intezar banta hai.
        kadam = 6
        for k in range(kadam):
            t = shuru + (k / kadam) * beat * 12
            # Seedhi rekha me nahi - aakhir me tez. Asli DJ aise hi ghumata hai.
            hissa = (k / kadam) ** 1.8
            f = 20.0 + (900.0 - 20.0) * hissa * taakat
            cmds.append(f"{t:.3f} highpass@hp frequency {f:.0f}")

        # --- drop: ek jhatke me poori awaaz wapas ---
        drop = shuru + beat * 12
        cmds.append(f"{drop:.3f} highpass@hp frequency 20")

        # Drop par ek pal ke liye bass bhaari - yahi wo dhakka hai jo
        # mehsoos hota hai
        cmds.append(f"{drop:.3f} equalizer@dropeq gain {4.5 * taakat:.1f}")
        cmds.append(f"{drop + beat * 2:.3f} equalizer@dropeq gain 0")

    if not cmds:
        return None

    # asendcmd commands ko ';' se jodta hai, '|' se nahi.
    #
    # Par ';' filter_complex me poori chain alag karne ka chihn bhi hai.
    # Isliye use '\;' likhna padta hai - warna graph beech se toot jata
    # hai aur ffmpeg ki galti padhkar wajah samajh nahi aati.
    script = r"\;".join(cmds)

    # DHYAN - ye do baatein jaanch kar pata chalin, aur inke bina
    # asendcmd chupchap kuch nahi karta (koi galti bhi nahi deta):
    #
    #   1. Nishana POORA roop hona chahiye - 'highpass@hp', sirf 'hp'
    #      nahi. Sirf label dene par ffmpeg use dhoondh hi nahi pata.
    #
    #   2. asendcmd hamesha un filter se PEHLE aana chahiye jinhe wo
    #      command bhejta hai.
    #
    # Label dene ka fayda ye hai ki chain me baaki highpass (jaise
    # subsonic wala) achhute rehte hain - sirf yahi wala badalta hai.
    return (
        f"asendcmd=c='{script}',"
        f"highpass@hp=f=20:p=1,"
        f"equalizer@dropeq=f=55:t=q:w=1.0:g=0"
    )
