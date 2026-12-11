# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Awaaz ko kisi aur zamane ya kisi aur cheez jaisa banane wale effect.

Ye wo effect hain jo awaaz ko BIGADTE hain - par jaan boojhkar, ek khaas
shakal dene ke liye. Telephone, purana radio, vinyl record, lo-fi.

In sab ka usool ek hi hai: asli awaaz ka kuch hissa chheen lo. Telephone
me sirf beech ka hissa bachta hai. Vinyl me upar aur niche dono kat jate
hain, aur thodi khar-khar jud jati hai.

Yahan "soft" wala usool laagu nahi hota - yahan to bigaadna hi maqsad hai.
Par phir bhi ek seema hai: itna mat bigado ki gaana pehchana hi na jaye.
"""

from __future__ import annotations

from ..settings import DEFAULT, Config
from ..types import Measurement
from ..ffmpeg import detect
from .rack import register


@register(
    "telephone",
    "Telephone",
    "📻",
    "purane phone ya radio jaisi awaaz",
    takrav=("lofi",),
    kram=45,
)
def telephone(m: Measurement, config: Config = DEFAULT, taakat: float = 1.0) -> str | None:
    """Sirf beech ka hissa - jaise asli phone me.

    Purana telephone 300 Hz se 3400 Hz tak hi bhejta tha. Yahi uski
    pehchan hai. Un do seemaon ke beech sab kuch, bahar kuch nahi.

    taakat kam karne par seemayein thodi khulti hain - yani asar halka.
    """
    lo = 300.0 + 200.0 * (1 - taakat)
    hi = 3400.0 - 900.0 * (taakat - 1) if taakat < 1 else 3400.0

    hisse = [
        f"highpass=f={lo:.0f}:p=2",
        f"lowpass=f={hi:.0f}:p=2",
        # Beech me halka sa ubhaar - phone ki awaaz "nasal" lagti hai
        "equalizer=f=1800:t=q:w=1.2:g=3.0",
        # Thodi si saturation - purane upkaran saaf nahi hote the
        "aeval=tanh(2.2*val(ch))/1.785:c=same",
    ]
    return ",".join(hisse)


@register(
    "lofi",
    "Lo-Fi",
    "📼",
    "vinyl aur purane tape jaisi garam, dhundhli awaaz",
    takrav=("telephone", "crisp"),
    kram=46,
)
def lofi(m: Measurement, config: Config = DEFAULT, taakat: float = 1.0) -> str | None:
    """Vinyl aur tape wala rang.

    Char cheezein milti hain:
      1. upar ka hissa kam - purane upkaran 10 kHz se upar kuch nahi dete
      2. niche ka hissa bhi kam - chhote speaker bass nahi dete the
      3. beech bhaari - yahi "garam" ehsas deta hai
      4. halki saturation - tape ka apna rang
    """
    hi = 10500.0 - 2500.0 * taakat
    lo = 60.0 + 40.0 * taakat

    hisse = [
        f"lowpass=f={hi:.0f}:p=1",
        f"highpass=f={lo:.0f}:p=1",
        f"equalizer=f=500:t=q:w=0.9:g={2.2 * taakat:.2f}",
        f"equalizer=f=3000:t=q:w=1.3:g={-1.5 * taakat:.2f}",
        # Tape saturation - gol, garam
        f"aeval=tanh({1.0 + 0.8 * taakat:.2f}*val(ch))/{_tanh(1.0 + 0.8 * taakat):.4f}:c=same",
    ]

    # Halka sa mono - purane record me stereo utna chauda nahi tha
    if detect.hai("stereotools"):
        hisse.append(f"stereotools=mlev=1:slev={1.0 - 0.3 * taakat:.2f}:sbal=0:mpan=0:phase=0")

    return ",".join(hisse)


def _tanh(x: float) -> float:
    import math
    return math.tanh(x)
