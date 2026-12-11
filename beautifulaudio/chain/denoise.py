# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Shor hatana - par sirf tab jab source sach me ghatiya ho.

Ye jaan boojhkar sakht shart par hai, aur iski wajah samajhni zaruri hai.

afftdn har gaane par lagane se awaaz "plastic" jaisi ho jati hai. Wo shor
aur baareek awaaz me farak nahi kar pata - jhanjh ki dum, kamre ki goonj,
saans - sab use shor jaisa lagta hai aur sab kat jata hai. Nateeja: saaf
par bejaan.

Isliye hum pehle poochhte hain: kya source sach me ghatiya hai? Iska sabse
pakka suboot bandwidth hai. 128 kbps se kam wali file 15 kHz par hi kat
jati hai - uske upar kuch hota hi nahi. Jiski bandwidth poori hai, usme
shor hatane ki zarurat nahi.
"""

from __future__ import annotations

from ..settings import DEFAULT, Config
from ..types import Measurement
from ..ffmpeg.graph import Graph
from ..ffmpeg import detect

# Isse upar bandwidth matlab source theek hai - haath mat lagao
BANDWIDTH_HAD_HZ = 15000.0


def chahiye_kya(m: Measurement) -> bool:
    return m.spectrum.bandwidth_hz <= BANDWIDTH_HAD_HZ


def lagao(
    g: Graph,
    m: Measurement,
    config: Config = DEFAULT,
    *,
    faisla: bool | None = None,
) -> Graph:
    """faisla diya ho to wahi maanenge, warna khud tay karenge.

    Khud ka tarika sirf bandwidth dekhta hai. Profile ka faisla source ke
    poore darje par hota hai (clipping, crest, DC bhi) - isliye jab wo
    maujood ho, wo zyada jaanta hai.
    """
    if faisla is False:
        return g
    if faisla is None and not chahiye_kya(m):
        return g

    if not detect.hai("afftdn"):
        return g

    # nr=6 dB - halka. Asli shor hatane wale 20-30 dB tak jate hain, par
    # wo studio ka kaam hai jahan koi sun kar tay karta hai. Yahan koi
    # nahi sun raha, isliye kam galti wali taraf rehna behtar hai.
    #
    # nf=-45 - wo star jiske niche ki awaaz ko shor maana jata hai.
    # tn=1 - shor ka andaza samay ke saath badalta rehta hai (track noise),
    #        kyunki gaane me chuppi aur awaaz dono aate hain.
    g.add(
        "afftdn=nr=6:nf=-45:tn=1",
        why=(
            f"halka denoise (source {m.spectrum.bandwidth_hz/1000:.1f} kHz par "
            f"kat gaya hai - ghatiya bitrate)"
        ),
    )
    return g
