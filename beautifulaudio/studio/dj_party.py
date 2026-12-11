# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""DJ Party Mode - gaane ki apni dhadkan par dhadakta hua.

Yahi wo effect hai jo kisi aur music bot me nahi hai, aur wajah saaf hai.

Baki jagah "party mode" ka matlab hota hai bass badha do aur thoda reverb
daal do. Wo kaam chalau hai par club jaisa nahi lagta.

Asli club me jo mehsoos hota hai wo PUMPING hai - awaaz har kick par
thodi dab kar wapas uthti hai. Ye apne aap nahi hota; DJ ya producer kick
ko compressor ke sidechain par lagate hain, aur poora gaana kick ke saath
saans leta hai.

Uski asli shart ye hai ki dabne-uthne ki raftaar gaane ki DHADKAN se mile.
Agar wo bemel ho to gaana behisaab lagta hai - jaise koi galat taali baja
raha ho. Isliye ye effect BPM ke bina adhoora hai.

Hamare paas BPM hai (analysis/tempo.py se), isliye hum pumping ko theek
beat par bitha sakte hain.
"""

from __future__ import annotations

from ..settings import DEFAULT, Config
from ..types import Measurement
from ..ffmpeg import detect
from .rack import register

# BPM na mile to itne par chalate hain - lagbhag 120 BPM.
# Bemel pumping se behtar hai ki kam se kam ek aam raftaar par ho.
DEFAULT_BPM = 120.0


@register(
    "dj_party",
    "DJ Party Mode",
    "🎧",
    "gaane ki dhadkan par dhadakti hui awaaz, club jaisi",
    kram=60,
)
def banao(m: Measurement, config: Config = DEFAULT, taakat: float = 1.0) -> str | None:
    bpm = m.bpm or DEFAULT_BPM
    beat_hz = bpm / 60.0          # ek second me kitni beat

    hisse: list[str] = []

    # --- 1. pumping ---
    # apulsator awaaz ko ek lehar ki tarah upar-niche karta hai. Uski
    # raftaar beat par baithane se wo gaane ke saath chalti hai.
    #
    # mode=sine - gol lehar. 'square' par jhatka lagta hai aur kaan ko
    # chubhta hai. Club me bhi dabna gol hi hota hai.
    #
    # amount 0.55 - itna ki mehsoos ho, itna nahi ki gaana gayab hone lage.
    # Isse upar par awaaz "tooti hui" lagne lagti hai.
    #
    # offset_l/r thoda alag - taki pumping sirf beech me na ho, balki
    # thodi failay. Ye chhoti si cheez hai par asli lagti hai.
    if detect.hai("apulsator"):
        amount = min(0.75, 0.55 * taakat)
        hisse.append(
            f"apulsator=mode=sine:hz={beat_hz:.4f}:amount={amount:.3f}:"
            f"offset_l=0:offset_r=0.08:width=1"
        )

    # --- 2. club wali EQ ---
    # Club me niche aur upar dono ubhre hote hain, beech thoda dabaa -
    # ise "smiley curve" kehte hain. Par hum beech ko zyada nahi dabate,
    # kyunki gayak wahin hota hai.
    hisse.append(f"equalizer=f=60:t=q:w=1.0:g={3.2 * taakat:.2f}")
    hisse.append(f"equalizer=f=250:t=q:w=1.1:g={-1.4 * taakat:.2f}")
    hisse.append(f"equalizer=f=9000:t=q:w=0.8:g={1.8 * taakat:.2f}")

    # --- 3. thodi chaudai ---
    # Club ki awaaz chaudi hoti hai. Par yahan bhi seema - mono me
    # gayab hone wali baat yaad rakhni hai.
    if detect.hai("stereotools"):
        hisse.append("stereotools=mlev=1:slev=1.22:sbal=0:mpan=0:phase=0")

    return ",".join(hisse) if hisse else None


def beat_hz(m: Measurement) -> float:
    """Pumping ki raftaar - dusre effect bhi ise istemal kar sakte hain."""
    return (m.bpm or DEFAULT_BPM) / 60.0
