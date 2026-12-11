# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Jagah ka ehsas - goonj, chaudai, aur awaaz ka ghoomna.

Char effect hain. Sab ek hi baat par tike hain: kaan ko kaise pata chalta
hai ki awaaz kahan se aa rahi hai aur kamra kitna bada hai.

Do cheezon se:
  1. DERI - deewar se takra kar aane wali awaaz thodi der baad pahunchti
     hai. Jitni lambi deri, utna bada kamra.
  2. DONO KAAN KA ANTAR - bayen aur dayen kaan me jo farak hai, usse
     disha ka pata chalta hai.

Goonj ke liye ffmpeg me asli reverb nahi hai. Par kai aecho ek saath
lagane se wahi ehsas ban jata hai - aur asal me purane studio me bhi
yahi hota tha, tape ke kai head se.

DHYAN: in sab me mono wali baat yaad rakhni hai. Telegram par log phone
par sunte hain, aur phone ka speaker mono hai. Bahut chaudi awaaz wahan
gayab ho jati hai.
"""

from __future__ import annotations

from ..settings import DEFAULT, Config
from ..types import Measurement
from ..ffmpeg import detect
from .rack import register


@register(
    "reverb",
    "Reverb",
    "🌫",
    "halki goonj, jaise chhote kamre me",
    kram=70,
)
def reverb(m: Measurement, config: Config = DEFAULT, taakat: float = 1.0) -> str | None:
    # Teen deri - 35, 70, 130 ms. Ek deri se "echo" sunai deta hai,
    # teen se "kamra". Yahi farak hai.
    #
    # decay har baar kam - door ki deewar se aane wali awaaz dheemi hoti hai
    d = 0.28 * taakat
    return f"aecho=0.8:0.88:35|70|130:{d:.2f}|{d*0.72:.2f}|{d*0.5:.2f}"


@register(
    "hall",
    "Concert Hall",
    "🏟",
    "bade hall jaisi lambi goonj",
    takrav=("reverb",),
    kram=71,
)
def hall(m: Measurement, config: Config = DEFAULT, taakat: float = 1.0) -> str | None:
    # Bada hall = lambi deri. 90 ms se shuru, 480 tak.
    #
    # Hall me upar ki awaaz pehle marti hai (hawa use kha jati hai),
    # isliye goonj par lowpass lagana zaruri hai - warna goonj dhaatu
    # jaisi lagti hai, hall jaisi nahi.
    d = 0.34 * taakat
    return (
        f"aecho=0.8:0.9:90|190|320|480:"
        f"{d:.2f}|{d*0.75:.2f}|{d*0.55:.2f}|{d*0.38:.2f},"
        f"lowpass=f=7500:p=1"
    )


@register(
    "8d",
    "8D Audio",
    "🌀",
    "awaaz sir ke chaaron taraf ghoomti hui",
    kram=72,
)
def eight_d(m: Measurement, config: Config = DEFAULT, taakat: float = 1.0) -> str | None:
    if not detect.hai("apulsator"):
        return None

    # 8D ka raaz: awaaz ko bayen se dayen aur wapas ghumao, dheere.
    #
    # 0.11 Hz = lagbhag 9 second me ek poora chakkar. Isse tez karne par
    # chakkar aane lagte hain, dheema karne par pata hi nahi chalta.
    #
    # offset_r=0.5 matlab dayen channel aadhe chakkar peechhe hai - yahi
    # wo cheez hai jo awaaz ko ghoomta hua banati hai.
    hz = 0.11 * (0.7 + 0.3 * taakat)
    hisse = [
        f"apulsator=mode=sine:hz={hz:.4f}:amount=0.85:offset_l=0:offset_r=0.5:width=1"
    ]

    # Thodi goonj - bina iske ghoomna nakli lagta hai. Asli jagah me
    # awaaz ghoomti hai to kamra bhi sunai deta hai.
    hisse.append("aecho=0.8:0.85:45|90:0.22|0.16")

    # Chaudai - ghoomne ko jagah chahiye
    if detect.hai("stereotools"):
        hisse.append("stereotools=mlev=1:slev=1.3:sbal=0:mpan=0:phase=0")

    return ",".join(hisse)


@register(
    "wide",
    "Wide Stereo",
    "↔️",
    "awaaz failee hui, par mono me bhi bachi rahe",
    takrav=("8d",),
    kram=73,
)
def wide(m: Measurement, config: Config = DEFAULT, taakat: float = 1.0) -> str | None:
    if not detect.hai("stereotools"):
        return None

    # 1.45 se zyada kabhi nahi. Usse upar awaaz khokhli lagne lagti hai,
    # aur phone ke mono speaker par bass gayab hone lagta hai.
    #
    # Agar gaana pehle se chauda hai to aur kam - warna do baar chaudai
    # badhne par wahi nuksaan hota hai.
    cap = 1.45
    if m.stereo.width > 0.45:
        cap = 1.22
    slev = round(min(cap, 1.0 + 0.45 * taakat), 2)

    hisse = [f"stereotools=mlev=1:slev={slev:g}:sbal=0:mpan=0:phase=0"]

    # Niche ka hissa mono rakhna - ye is effect ka sabse zaruri hissa hai.
    # Bina iske chaudi awaaz phone par apna bass kho deti hai.
    cut = config.bass.bass_mono_below_hz
    if detect.hai("pan"):
        hisse.append(
            f"asplit=2[w_lo][w_hi];"
            f"[w_lo]lowpass=f={cut:g}:p=1,"
            f"pan=stereo|c0=0.5*c0+0.5*c1|c1=0.5*c0+0.5*c1[w_l];"
            f"[w_hi]highpass=f={cut:g}:p=1[w_h];"
            f"[w_l][w_h]amix=inputs=2:normalize=0"
        )
    return ",".join(hisse)
