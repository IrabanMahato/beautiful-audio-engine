# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Gaane ki dhadkan - BPM.

Iske bina DJ Party Mode bemaani hai. Agar pumping gaane ki dhadkan se nahi
judi, to wo bas ek bejaan lehar hai. Judi hui ho, to gaana sach me dhadakta
hai - aur yahi wo cheez hai jo kisi aur bot me nahi hai.

librosa ya aubio ki zarurat nahi padi. Tarika seedha hai aur sadiyon purana:

  1. Awaaz ki urja ka naksha banao (har 10 ms me kitni urja hai)
  2. Uska badhna pakdo - chot (onset) wahin hoti hai jahan urja achanak uthe
  3. Us naksha ko apne hi saath milao, alag-alag deri par (autocorrelation)
  4. Jis deri par sabse zyada mel baithe, wahi beat ki doori hai

numpy ke alawa kuch nahi chahiye - aur numpy har jagah pehle se hoti hai.
"""

from __future__ import annotations

import numpy as np

from ..errors import AnalysisFailed
from ..settings import DEFAULT, Config
from ..ffmpeg.run import read_pcm

# Gaane aam taur par yahin ke beech hote hain. Is daayre ke bahar jaane par
# aadha ya dugna BPM pakad me aata hai, jo galat hota hai.
BPM_MIN = 60.0
BPM_MAX = 190.0


async def naapo(
    source: str,
    *,
    config: Config = DEFAULT,
    timeout: float | None = None,
) -> float | None:
    """Gaane ka BPM, ya None agar bharose layak na nikle.

    None lautana galat number lautane se behtar hai. Galat BPM par DJ mode
    ulta bura lagega - jaise koi behisaab taali baja raha ho.
    """
    sr = 22050      # BPM ke liye itna kaafi - kam data, utna hi sahi jawab
    raw = await read_pcm(
        source,
        sample_rate=sr,
        mono=True,
        seconds=config.analysis.tempo_window_s,
        timeout=timeout or config.analysis.timeout_s,
    )
    x = np.frombuffer(raw, dtype=np.float32)
    if x.size < sr * 5:
        return None
    return _se_naapo(x, sr)


def _se_naapo(x: np.ndarray, sr: int) -> float | None:
    x = x[np.isfinite(x)]
    if x.size < sr * 5:
        return None

    hop = 256                              # ~11.6 ms par ek naap
    n_fft = 1024
    win = np.hanning(n_fft).astype(np.float32)

    # --- 1. urja ka naksha ---
    frames = []
    for s in range(0, x.size - n_fft, hop):
        frames.append(x[s:s + n_fft] * win)
    if len(frames) < 64:
        return None
    spec = np.abs(np.fft.rfft(np.stack(frames), axis=1))

    # --- 2. sirf badhna ginao ---
    # Chot wahan hoti hai jahan urja BADHE. Ghatna chot nahi hai, isliye
    # rishta sirf dhanatmak hissa lete hain. Isi ko "spectral flux" kehte hain.
    diff = np.diff(spec, axis=0)
    flux = np.maximum(diff, 0.0).sum(axis=1)
    if flux.size < 64:
        return None

    # Ausat hata dete hain - warna lagatar bajne wali cheezein (jaise pad)
    # naksha uthaye rakhti hain aur chot dabi reh jati hai.
    flux = flux - flux.mean()
    flux[flux < 0] = 0.0
    if not np.any(flux):
        return None

    # --- 3. apne hi saath milao ---
    fps = sr / hop                          # ek second me kitne naap
    lag_min = int(fps * 60.0 / BPM_MAX)     # tez se tez beat ki doori
    lag_max = int(fps * 60.0 / BPM_MIN)     # dheere se dheere
    if lag_max >= flux.size:
        lag_max = flux.size - 1
    if lag_max <= lag_min:
        return None

    f = flux - flux.mean()
    corr = np.correlate(f, f, mode="full")[len(f) - 1:]
    if corr[0] <= 0:
        return None
    corr = corr / corr[0]

    if corr[lag_min:lag_max + 1].size == 0:
        return None

    # --- 4. kanghi (comb) jaanch ---
    # Seedha sabse uncha peak uthana galat nikalta hai. Wajah: agar snare har
    # do beat par hai, to do-beat wala chakra sabse mazboot dikhta hai aur
    # aadha BPM mil jata hai. Yahi "octave error" hai.
    #
    # Asli beat ki pehchaan alag hai: uski doori par hi nahi, uski dugni,
    # tigni, chaugni doori par BHI mel milta hai. Nakli (aadhi) beat par
    # itne saare mel nahi milte.
    #
    # Isliye har ummeedwar ko kanghi ki tarah parakhte hain - 1x, 2x, 3x, 4x
    # sab jagah dekh kar.
    best_bpm = 0.0
    best_score = -1.0
    confidence = 0.0

    for lag in range(lag_min, lag_max + 1):
        score = 0.0
        weight_sum = 0.0
        for mult, weight in ((1, 1.00), (2, 0.60), (3, 0.40), (4, 0.25)):
            idx = lag * mult
            if idx >= corr.size:
                break
            # Thoda idhar-udhar chalta hai - asli gaane ghadi ki tarah
            # theek nahi bajte, insaan bajate hain
            lo = max(0, idx - 2)
            hi = min(corr.size, idx + 3)
            score += weight * float(corr[lo:hi].max())
            weight_sum += weight
        if weight_sum <= 0:
            continue
        score /= weight_sum

        bpm_here = 60.0 * fps / lag
        # Octave ki galti (aadha ya dugna) kathor niyam se nahi sudhrti -
        # har gaane ki banavat alag hoti hai. Isliye jhukaav ka sahara lete
        # hain: duniya ke zyadatar gaane 120 ke aas-paas hain, to wahan ka
        # palda halka bhaari rakhte hain. 70 ya 174 phir bhi mumkin hai,
        # bas unhe thoda zyada mazboot mel dikhana padta hai.
        score *= _jhukaav(bpm_here)

        if score > best_score:
            best_score = score
            best_bpm = bpm_here
            confidence = float(corr[lag])

    if best_bpm <= 0:
        return None

    # --- 5. chotee ke beech ki keemat ---
    # Naap har 11.6 ms par hoti hai, isliye 128 BPM ke aas-paas sirf 126.0
    # aur 129.2 jaise hi jawab mil sakte hain - beech me kuch nahi. Chotee
    # ke dono taraf wale naapon se ek vakra (parabola) fit karke asli chotee
    # nikal lete hain. Isse jawab das guna theek ho jata hai.
    best_lag = int(round(60.0 * fps / best_bpm))
    if 0 < best_lag < corr.size - 1:
        y0, y1, y2 = float(corr[best_lag - 1]), float(corr[best_lag]), float(corr[best_lag + 1])
        niche = y0 - 2.0 * y1 + y2
        if abs(niche) > 1e-12:
            shift = 0.5 * (y0 - y2) / niche
            # Ek naap se zyada khiskna matlab fit bharosemand nahi - chhod do
            if -1.0 < shift < 1.0:
                best_bpm = 60.0 * fps / (best_lag + shift)

    # Bharose ki jaanch: mel hi kamzor hai to shayad gaane me saaf beat
    # hai hi nahi (jaise koi dheemi ghazal ya bina taal ka sangeet).
    if confidence < 0.06 and best_score < 0.10:
        return None

    return round(best_bpm, 1)


def _jhukaav(bpm: float) -> float:
    """Kisi BPM ke hone ki sambhavna, 0 se 1 ke beech.

    Duniya ke gaane 120 ke aas-paas sabse zyada hote hain, aur jaise-jaise
    dur jaate hain kam hote jaate hain. Ye ghanti ka aakar log paimane par
    banta hai, kyunki 60 se 120 ka faasla utna hi bada hai jitna 120 se 240 ka.

    SIGMA ko bahut sakht karne par 70 aur 174 wale asli gaane gayab ho jate
    hain. Bahut dheela karne par octave ki galti wapas aa jati hai. 0.62 par
    dono taraf sambhal jata hai.
    """
    import math
    CENTRE = 122.0
    SIGMA = 0.62
    z = math.log2(bpm / CENTRE) / SIGMA
    return math.exp(-0.5 * z * z)


def beat_seconds(bpm: float | None) -> float | None:
    """Ek beat kitne second ki - DJ pumping isi par chalegi."""
    if not bpm or bpm <= 0:
        return None
    return 60.0 / bpm
