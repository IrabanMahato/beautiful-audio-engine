# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Gaana saans le raha hai ya pehle se kuchla hua hai.

Ye naap isliye zaruri hai ki ek hi tarah ka sulook sab par nahi chalta.

Jo gaana pehle se kuchla hua aata hai (bahut se modern mastering aise hi hote
hain), use aur kuchlne se sirf nuksaan hota hai - wo sapaat aur thaka hua
sunai dene lagta hai.

Aur jo gaana pehle se fata hua hai (YouTube par bahut milte hain), use pehle
sudhaarna padta hai - warna poori chain us fate hue ko hi chamka degi.
"""

from __future__ import annotations

import math

import numpy as np

from ..errors import AnalysisFailed
from ..settings import DEFAULT, Config
from ..types import Dynamics
from ..ffmpeg.run import read_pcm


async def naapo(
    source: str,
    *,
    config: Config = DEFAULT,
    seconds: float | None = None,
    timeout: float | None = None,
) -> Dynamics:
    """Crest factor, clipping aur DC offset.

    Poora gaana padhne ki zarurat nahi - ye teeno gaane bhar me lagbhag ek
    jaise rehte hain. 90 second kaafi hai, aur waqt bachta hai.
    """
    window = seconds if seconds is not None else 90.0
    raw = await read_pcm(
        source,
        sample_rate=config.analysis.sample_rate,
        mono=True,
        seconds=window,
        timeout=timeout or config.analysis.timeout_s,
    )
    x = np.frombuffer(raw, dtype=np.float32)
    if x.size == 0:
        raise AnalysisFailed("dynamics ke liye koi audio nahi mila")

    return _se_naapo(x)


def _se_naapo(x: np.ndarray) -> Dynamics:
    """Asli ginti - numpy array se. Alag isliye rakha hai ki test seedha
    isi ko bula sake, bina ffmpeg chalaye."""
    # NaN/inf kabhi-kabhi toote hue file se aate hain. Inhe aage jaane dena
    # matlab poori chain ko zehar dena.
    x = x[np.isfinite(x)]
    if x.size == 0:
        raise AnalysisFailed("audio me koi sahi sample hi nahi")

    peak = float(np.abs(x).max())
    rms = float(np.sqrt(np.mean(np.square(x, dtype=np.float64))))

    # Crest factor = choti aur ausat ka antar, dB me.
    #   ~20 dB  = khula hua, saans leta gaana (classical, acoustic)
    #   ~12 dB  = aam pop/rock
    #   < 8 dB  = kuchla hua (loudness war wala master)
    if rms > 1e-9 and peak > 1e-9:
        crest = 20.0 * math.log10(peak / rms)
    else:
        crest = 0.0

    # Clipping: chhat se takrate sample. 0.999 isliye ki asli clipping me
    # value theek 1.0 par baithti hai, par encode-decode ke baad zara si
    # idhar-udhar ho jati hai.
    clipped = int(np.count_nonzero(np.abs(x) >= 0.999))
    clipped_pct = 100.0 * clipped / x.size

    # DC offset: awaaz ka kendra shunya par hona chahiye. Hata hua ho to
    # headroom muft me khatam hota hai aur speaker me halki kat-kat aati hai.
    dc = float(np.mean(x, dtype=np.float64))

    return Dynamics(
        crest_db=round(crest, 2),
        clipped_pct=round(clipped_pct, 4),
        dc_offset=round(dc, 6),
    )


def kya_declip_chahiye(d: Dynamics) -> bool:
    """Sudhaar lagana hai ya nahi.

    0.02% par rukte hain. Isse kam par aksar ek-aadh sample hota hai jo
    kisi ko sunai nahi deta - aur declip apne aap me thoda nuksaan karta
    hai, isliye bina zarurat lagana theek nahi.
    """
    return d.clipped_pct >= 0.02


def kya_dc_hatana(d: Dynamics) -> bool:
    """0.001 se upar ka offset sunai dene lagta hai."""
    return abs(d.dc_offset) > 0.001
