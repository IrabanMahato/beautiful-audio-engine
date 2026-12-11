# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Gaana bhaari hai ya chamakdaar - aur uska sub kitna bharpoor hai.

Yahi naap adaptive sub-kick ko chalati hai. Purane engine me kick har gaane
par lagbhag ek jaisa lagta tha. Theek nahi hai: jis gaane me pehle se
bharpoor bass hai usme aur bass daalne se wo gaadha aur ghut-ta hua lagta
hai, aur jisme bilkul nahi hai use thoda zyada chahiye.

Yahan hum pehle dekh lete hain ki kiske paas kya hai, phir utna hi dete hain.
"""

from __future__ import annotations

import numpy as np

from ..errors import AnalysisFailed
from ..settings import DEFAULT, Config
from ..types import Spectrum
from ..ffmpeg.run import read_pcm

# 60 Hz se niche "sub" - wo jo sunai kam deta hai, mehsoos zyada hota hai
SUB_HI_HZ = 60.0
# 10 kHz se upar "hawa" - khulapan, chubhan nahi
AIR_LO_HZ = 10000.0


async def naapo(
    source: str,
    *,
    config: Config = DEFAULT,
    seconds: float | None = None,
    timeout: float | None = None,
) -> Spectrum:
    """Gaane ka rang - kahan wazan hai, kitna sub hai, kitni hawa."""
    window = seconds if seconds is not None else 60.0
    sr = config.analysis.sample_rate
    raw = await read_pcm(
        source,
        sample_rate=sr,
        mono=True,
        seconds=window,
        timeout=timeout or config.analysis.timeout_s,
    )
    x = np.frombuffer(raw, dtype=np.float32)
    if x.size < sr:
        raise AnalysisFailed("spectrum ke liye audio bahut chhota hai")
    return _se_naapo(x, sr)


def _se_naapo(x: np.ndarray, sr: int) -> Spectrum:
    x = x[np.isfinite(x)]
    if x.size < 1024:
        raise AnalysisFailed("spectrum ke liye audio bahut chhota hai")

    # Poore gaane ka ek hi FFT lena galat hota hai - khamoshi aur shor sab
    # mil jate hain. Isliye tukdon me todkar unka ausat lete hain.
    n_fft = 4096
    hop = n_fft // 2
    win = np.hanning(n_fft).astype(np.float32)

    frames = []
    for start in range(0, x.size - n_fft, hop):
        frames.append(x[start:start + n_fft] * win)
        if len(frames) >= 600:        # itne se bharosemand ausat mil jata hai
            break
    if not frames:
        raise AnalysisFailed("spectrum ke liye audio bahut chhota hai")

    mags = np.abs(np.fft.rfft(np.stack(frames), axis=1))
    avg = mags.mean(axis=0)
    freqs = np.fft.rfftfreq(n_fft, 1.0 / sr)

    total = float(avg.sum())
    if total <= 0:
        raise AnalysisFailed("audio bilkul khamosh hai")

    # Centroid - awaaz ka "wazan ka kendra". Kam = bhaari, zyada = chamakdaar.
    centroid = float((freqs * avg).sum() / total)

    sub = float(avg[freqs < SUB_HI_HZ].sum() / total)
    air = float(avg[freqs > AIR_LO_HZ].sum() / total)

    # Bandwidth: source me asli awaaz kahan tak jati hai. Ghatiya bitrate
    # wali file 15-16 kHz par hi kat jati hai, uske upar kuch hota hi nahi.
    # Ye jaanna zaruri hai - nahi to hum us khali jagah ko chamkane ki
    # koshish karte rahenge aur sirf shor uthega.
    cum = np.cumsum(avg) / total
    idx = int(np.searchsorted(cum, 0.995))
    bandwidth = float(freqs[min(idx, freqs.size - 1)])

    return Spectrum(
        centroid_hz=round(centroid, 1),
        sub_energy=round(sub, 4),
        air_energy=round(air, 5),
        bandwidth_hz=round(bandwidth, 1),
    )


def kick_kitna(sp: Spectrum, config: Config = DEFAULT) -> float:
    """Sub-kick kitne dB lagana hai - gaane ke apne sub ko dekh kar.

    Jiske paas pehle se bahut sub hai use kuch nahi. Jiske paas kam hai
    use poora. Beech walon ko beech ka.
    """
    cap = config.bass.kick_max_db

    # 0.02 se upar matlab bharpoor sub pehle se maujood hai
    if sp.sub_energy >= 0.020:
        return 0.0
    # 0.004 se niche matlab lagbhag kuch bhi nahi - poora do
    if sp.sub_energy <= 0.004:
        return cap

    # Beech me seedhi dhalaan
    span = 0.020 - 0.004
    share = (0.020 - sp.sub_energy) / span
    return round(cap * share, 2)


def air_kitna(sp: Spectrum, config: Config = DEFAULT) -> float:
    """Upar ki "hawa" kitni badhani hai.

    Zaruri shart: agar source hi 16 kHz par kat gaya hai, to uske upar
    chadhane ka matlab sirf shor uthana hai. Aise me kuch nahi karte.
    """
    s = config.softness
    if sp.bandwidth_hz < s.air_hz + 1500.0:
        return 0.0

    cap = s.air_max_db
    if sp.air_energy >= 0.0020:        # pehle se chamakdaar
        return 0.0
    if sp.air_energy <= 0.0002:        # bilkul band
        return cap

    span = 0.0020 - 0.0002
    share = (0.0020 - sp.air_energy) / span
    return round(cap * share, 2)
