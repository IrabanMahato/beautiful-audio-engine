# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Stereo asli hai ya naam ka - aur kahin ulti phase me to nahi.

Teen cheezein pakadni hain:

  1. NAKLI STEREO - dono taraf bilkul ek jaisi awaaz. Bahut se YouTube
     uploads aise hi hote hain. Aise me stereo widening lagane ka koi
     matlab nahi, kyunki chaudi karne ko kuch hai hi nahi.

  2. ULTI PHASE - dono taraf ki awaaz ek dusre ki ulti. Headphone par
     ajeeb lagti hai, aur phone ke mono speaker par GAYAB ho jati hai.
     Telegram voice chat me log aksar phone par hi sunte hain.

  3. KITNI CHAUDI - pehle se chaudi awaaz ko aur chaudi karne par wo
     khokhli lagne lagti hai.
"""

from __future__ import annotations

import numpy as np

from ..errors import AnalysisFailed
from ..settings import DEFAULT, Config
from ..types import StereoInfo
from ..ffmpeg.run import read_pcm


async def naapo(
    source: str,
    *,
    config: Config = DEFAULT,
    seconds: float | None = None,
    timeout: float | None = None,
) -> StereoInfo:
    window = seconds if seconds is not None else 60.0
    raw = await read_pcm(
        source,
        sample_rate=config.analysis.sample_rate,
        mono=False,                       # yahan to dono channel chahiye hi
        seconds=window,
        timeout=timeout or config.analysis.timeout_s,
    )
    x = np.frombuffer(raw, dtype=np.float32)
    if x.size < 2:
        raise AnalysisFailed("stereo ke liye audio nahi mila")

    # f32le me dono channel baari-baari aate hain: L R L R L R...
    if x.size % 2:
        x = x[:-1]
    pairs = x.reshape(-1, 2)
    return _se_naapo(pairs[:, 0], pairs[:, 1])


def _se_naapo(left: np.ndarray, right: np.ndarray) -> StereoInfo:
    n = min(left.size, right.size)
    left, right = left[:n], right[:n]
    good = np.isfinite(left) & np.isfinite(right)
    left, right = left[good], right[good]
    if left.size < 1024:
        raise AnalysisFailed("stereo ke liye audio bahut chhota hai")

    l = left.astype(np.float64)
    r = right.astype(np.float64)

    # Nakli stereo: dono bilkul ek jaise. Thodi si chhoot deni padti hai
    # kyunki encode-decode ke baad halka sa farak aa hi jata hai.
    diff = float(np.abs(l - r).mean())
    level = float(np.abs(l).mean() + np.abs(r).mean()) / 2.0
    is_fake = level > 1e-7 and (diff / level) < 0.001

    # Correlation: +1 matlab dono ek jaise, 0 matlab bilkul alag,
    # -1 matlab ek dusre ki ulti (yahi khatra hai).
    ls = float(np.std(l))
    rs = float(np.std(r))
    if ls < 1e-9 or rs < 1e-9:
        corr = 1.0
    else:
        corr = float(np.mean((l - l.mean()) * (r - r.mean())) / (ls * rs))
        corr = max(-1.0, min(1.0, corr))

    # Mid/Side: mid wo jo beech me hai, side wo jo failaa hua hai.
    # Inka anupat batata hai ki awaaz kitni chaudi hai.
    mid = (l + r) * 0.5
    side = (l - r) * 0.5
    mid_rms = float(np.sqrt(np.mean(mid * mid)))
    side_rms = float(np.sqrt(np.mean(side * side)))
    width = 0.0 if mid_rms < 1e-9 else side_rms / mid_rms

    return StereoInfo(
        correlation=round(corr, 4),
        width=round(width, 4),
        is_fake_stereo=bool(is_fake),
    )


def kya_phase_kharab(st: StereoInfo) -> bool:
    """Mono me bajte hi awaaz mar jayegi?

    Correlation 0 se niche matlab dono taraf ek dusre ko kaat rahi hain.
    Phone ka speaker mono hota hai - wahan dono jud kar lagbhag shunya ho
    jayengi. Isliye aise me side ko dabana padta hai.
    """
    return st.correlation < 0.0


def chaudai_kitni_badhani(st: StereoInfo) -> float:
    """Stereo kitna chauda karna hai - 0 matlab bilkul nahi.

    Teen haalat me haath nahi lagana:
      - nakli stereo (chaudi karne ko kuch hai hi nahi)
      - phase pehle se kharab (aur bigad jayegi)
      - pehle se kaafi chaudi (khokhli lagne lagegi)
    """
    if st.is_fake_stereo or st.correlation < 0.15:
        return 0.0
    if st.width >= 0.55:
        return 0.0
    # Jitni sankri, utni chaudi - par 1.35 se zyada kabhi nahi
    kami = (0.55 - st.width) / 0.55
    return round(1.0 + 0.35 * kami, 3)
