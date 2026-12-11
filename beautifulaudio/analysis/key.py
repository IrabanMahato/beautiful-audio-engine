# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Gaana kis sur me hai - A minor, C major, waghairah.

Ye naap sirf mix/harmonic.py ke liye hai. Uske bina sur ke hisaab se gaane
jodne ka koi tarika nahi hai.

KAAM KAISE HOTA HAI:

  1. Gaane ko tukdon me tod kar FFT lete hain
  2. Har FFT bin ki frequency ko uske swar par le jate hain (A, A#, B...)
     - ye seedha hisaab hai: swar = 12 * log2(f / 440)
  3. Saare tukdon ka ausat lete hain - isse barah number milte hain, har
     swar ka wazan. Isi ko "chroma" kehte hain.
  4. Un barah number ko 24 jaane-pehchane dhaanchon se milate hain -
     12 major aur 12 minor. Jo sabse zyada milta hai, wahi sur hai.

CHAUTHA KADAM KAHAN SE AAYA:
Krumhansl aur Kessler ne 1982 me log se poochha ki ek sur sun kar kaun-sa
swar "ghar jaisa" lagta hai. Jo jawab mile wahi ye 24 dhaanche hain. Yani
ye koi anumaan nahi, log ke kaan ka naapa hua nateeja hai. Aaj bhi yahi
tarika sabse saste me sabse theek jawab deta hai.

KAHAN GALAT HO SAKTA HAI:
Sabse aam galti relative major/minor ki hai - A minor ko C major samajh
lena. Dono me swar wahi hote hain, bas ghar alag hota hai. Hamare liye ye
galti bhari nahi padti: Camelot pahiye par 8A aur 8B jodidar hain, isliye
jod phir bhi acha banta hai. Isi wajah se vishwas bhi lautate hain - kam
vishwas ho to harmonic khud aam crossfade par chala jata hai.
"""

from __future__ import annotations

import numpy as np

from ..errors import AnalysisFailed
from ..settings import DEFAULT, Config
from ..ffmpeg.run import read_pcm

SUR = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")

# Krumhansl-Kessler - log ke kaan ka naapa hua wazan, C se shuru
MAJOR = np.array(
    [6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88],
    dtype=np.float64,
)
MINOR = np.array(
    [6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17],
    dtype=np.float64,
)

# Kahan tak dekhein. Niche bass hai - uski frequency itni paas-paas hoti
# hai ki FFT unhe alag hi nahi kar pata (130 Hz par do swar me sirf 8 Hz
# ka farak hota hai). Upar harmonic ka jhund hai, jo asli swar nahi hai.
# Beech ka hissa hi sach bolta hai.
NICHE_HZ = 130.0     # C3
UPAR_HZ = 2100.0     # C7

# Do shart hain, aur dono zaruri hain.
#
# MEL_HAD - jeetne wala dhaancha kitna mila. Asli sangeet par ye 0.65 se
# 0.86 tak aata hai; sirf shor par 0.33 ke aas-paas. Beech me 0.45 rakha
# hai - shor saaf chhan jata hai aur asli gaana bachta hai.
MEL_HAD = 0.45
#
# VISHWAS_HAD - jeetne wale aur doosre ke beech ka faasla. Bahut paas aa
# jayein to jawab tukka hai. 0.05 rakha hai kyunki asli gaane me bhi
# faasla kam ho sakta hai (C major par 0.099 aaya) aur sirf isi par
# bharosa karna sahi jawab ko bhi phenk deta hai.
VISHWAS_HAD = 0.05


async def naapo(
    source: str,
    *,
    config: Config = DEFAULT,
    seconds: float | None = None,
    timeout: float | None = None,
) -> str | None:
    """Gaane ka sur - "A minor" jaisa. Bharosa na ho to None."""
    sur, vishwas, _ = await vistaar(
        source, config=config, seconds=seconds, timeout=timeout
    )
    if vishwas < VISHWAS_HAD:
        return None
    return sur


async def vistaar(
    source: str,
    *,
    config: Config = DEFAULT,
    seconds: float | None = None,
    timeout: float | None = None,
) -> tuple[str, float, np.ndarray]:
    """Sur, vishwas aur poora chroma - jaanch aur report ke liye."""
    window = seconds if seconds is not None else 90.0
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
        raise AnalysisFailed("sur ke liye audio bahut chhota hai")
    return _se_naapo(x, sr)


# Har swar ke saath uske harmonic bhi gine jate hain - aur yahi is file ka
# sabse zaruri faisla hai. Wajah niche HARMONIC_WAZAN ke paas likhi hai.
HARMONIC_WAZAN = (1.0, 0.60, 0.36, 0.22)

# Kitne octave ka asli swar dhoondhna hai - C3 se C6 tak
OCTAVE = 3


def chroma_banao(x: np.ndarray, sr: int) -> np.ndarray:
    """Barah swaron ka wazan - 0 se 1 ke beech, jod kar 1.

    8192 ka FFT jaanbujh kar liya hai. 48 kHz par ye lagbhag 5.9 Hz ka
    farak dekh pata hai - 130 Hz par do swar me 8 Hz ka antar hota hai,
    isliye itna hona zaruri tha. Chhota FFT lene par niche ke swar ek me
    mil jate hain aur sur ka jawab bekaar ho jata hai.

    SEEDHA TARIKA KYUN NAHI CHALA:
    Pehle maine seedha kiya tha - har FFT bin ko uske swar par rakh do,
    jod lo, ho gaya. Jaanch me har baar galat jawab aaya, aur galti har
    baar wahi thi: asli sur ki jagah uska paanchwa swar. C major par G
    major, A minor par E minor.

    Wajah saaf hai. Kisi bhi saaz ka teesra harmonic uske paanchwe swar
    par baithta hai - C bajao to 3f par G sunai deta hai, chahe koi G baja
    hi na raha ho. Seedha jodne par wo G, G ke khaate me chala jata tha.

    HAL:
    Ulta kar dete hain. Har swar ke liye uski apni jagah, aur uske
    harmonic ki jagah - dono dekhte hain, aur dono ka wazan us swar ke
    khaate me daalte hain. Ab C ke teesre harmonic wala G, G ka na rehkar
    C ka ho jata hai - jo sach bhi hai.

    Isi ko harmonic summation kehte hain. HARMONIC_WAZAN ghatta hua hai
    kyunki upar ke harmonic kamzor hote hain, aur unhe poora wazan dene
    par galti ulti disha me chali jaati hai.
    """
    n_fft = 8192
    hop = n_fft // 2
    if x.size < n_fft:
        raise AnalysisFailed("sur ke liye audio bahut chhota hai")

    win = np.hanning(n_fft).astype(np.float32)
    bin_hz = sr / n_fft
    n_bins = n_fft // 2 + 1

    # Saare tukdon ka FFT ek saath - loop me ek-ek karna teen guna dheema
    # padta hai, aur naap VC me jane se pehle hoti hai, isliye waqt mayne
    # rakhta hai.
    tukde = []
    for start in range(0, x.size - n_fft, hop):
        tukde.append(x[start:start + n_fft] * win)
        if len(tukde) >= 500:
            break
    if not tukde:
        raise AnalysisFailed("sur ke liye audio bahut chhota hai")

    mags = np.abs(np.fft.rfft(np.stack(tukde), axis=1))
    # Log lete hain kyunki kaan bhi log me sunta hai - warna sirf sabse
    # tez swar jeet jata hai aur baaki dab jate hain.
    mags = np.log1p(mags * 50.0)

    chroma = np.zeros(12, dtype=np.float64)
    for pc in range(12):
        for oct_no in range(OCTAVE):
            # C3 se shuru - MIDI 48
            midi = 48 + oct_no * 12 + pc
            f0 = 440.0 * 2.0 ** ((midi - 69) / 12.0)
            if f0 < NICHE_HZ or f0 > UPAR_HZ:
                continue
            for h, wazan in enumerate(HARMONIC_WAZAN, start=1):
                f = f0 * h
                if f >= sr / 2 - bin_hz:
                    break
                # Aadhe swar ki khidki - saaz ka sur hamesha theek 440 par
                # nahi hota, thoda idhar-udhar hota hai. Khidki me se sabse
                # unchi choti uthate hain, jod nahi - jod me paas ka shor
                # bhi aa jata hai.
                lo = int(max(0, np.floor(f * 2 ** (-0.5 / 12) / bin_hz)))
                hi = int(min(n_bins, np.ceil(f * 2 ** (0.5 / 12) / bin_hz) + 1))
                if hi <= lo:
                    continue
                chroma[pc] += float(mags[:, lo:hi].max(axis=1).sum()) * wazan

    if chroma.sum() <= 0:
        raise AnalysisFailed("audio bilkul khamosh hai")

    return chroma / chroma.sum()


def _milao(chroma: np.ndarray) -> list[tuple[float, str]]:
    """Chroma ko 24 dhaanchon se milao, sabse milte hue pehle.

    Milane ka tarika Pearson correlation hai - yani "dono ka aakar kitna
    ek jaisa hai", wazan kitna hai usse matlab nahi. Yahi chahiye, kyunki
    ek gaana dheema aur dusra tez ho sakta hai par sur wahi rehta hai.
    """
    c = chroma - chroma.mean()
    c_norm = float(np.sqrt((c * c).sum())) or 1e-12

    ank: list[tuple[float, str]] = []
    for dhaancha, kaisa in ((MAJOR, "major"), (MINOR, "minor")):
        d = dhaancha - dhaancha.mean()
        d_norm = float(np.sqrt((d * d).sum())) or 1e-12
        for ghar in range(12):
            # dhaanche ko ghuma kar har sur par rakhte hain
            r = float((c * np.roll(d, ghar)).sum()) / (c_norm * d_norm)
            ank.append((r, f"{SUR[ghar]} {kaisa}"))

    ank.sort(key=lambda t: t[0], reverse=True)
    return ank


def _se_naapo(x: np.ndarray, sr: int) -> tuple[str, float, np.ndarray]:
    x = x[np.isfinite(x)]
    chroma = chroma_banao(x, sr)
    ank = _milao(chroma)

    sabse, dusra = ank[0], ank[1]

    # Pehli shart: jeetne wala dhaancha sach me mila bhi hai ya nahi. Shor
    # par bhi koi ek dhaancha "sabse zyada" nikal aata hai - par kisi se
    # dhang se milta nahi. Yahi jaanch shor ko rokti hai.
    if sabse[0] < MEL_HAD:
        return sabse[1], 0.0, chroma

    # Doosri shart: jeetne wale aur doosre ke beech kitna faasla hai. Dono
    # lagbhag barabar aaye to jawab tukka hai - aur tukke par jod banane se
    # accha hai jod ko aam rehne dena.
    vishwas = round(max(0.0, sabse[0] - dusra[0]), 4)
    return sabse[1], vishwas, chroma
