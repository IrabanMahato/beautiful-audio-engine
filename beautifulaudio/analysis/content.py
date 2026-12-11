# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Ye sangeet hai ya koi bol raha hai - aur isse kitna farak padta hai.

Bot par sirf gaane nahi chalte. Log podcast daalte hain, voice note daalte
hain, Quran aur bhajan daalte hain, kabhi puraani radio recording.

Dikkat ye hai ki sangeet ke liye bani chain baat par ulti padti hai:

  - bass boost: sangeet me jaan daalta hai, baat me awaaz gadhle kar deta hai
  - stereo widening: sangeet chaudi karta hai, baat ko do taraf se aati hui
    awaaz bana deta hai, jo sunne me ajeeb lagta hai
  - de-essing: gaane me halki chahiye, baat me zyada (bolte waqt "sa" aur
    "sha" bahut chubhte hain)
  - sthir karna (stabilize): baat me iski zarurat sangeet se zyada hoti hai,
    kyunki bolne wala kabhi mic ke paas, kabhi door hota hai

Isliye pehle jaan lete hain ki kya baj raha hai.

KAISE PATA LAGTA HAI:
Teen cheezein dekhte hain, aur teeno ka alag matlab hai.

  1. ZCR (zero crossing rate) - awaaz ki lehar kitni baar shunya paar
     karti hai. Baat me "s", "sh", "f" jaisi awaazein shor jaisi hoti hain
     aur bahut baar paar karti hain. Sangeet me sur hote hain, jo kam baar
     paar karte hain.

  2. Chuppi ka hissa - bolne wala saans leta hai, ruk-ruk kar bolta hai.
     Baat me lagbhag 20-40% waqt chup hota hai. Sangeet lagatar bajta hai,
     usme 5% se bhi kam chuppi hoti hai.

  3. Niche kitna hai - sangeet me bass, kick, drum hote hain. Aadmi ki
     awaaz 85 Hz se shuru hoti hai aur usme kick jaisa kuch nahi hota, to
     100 Hz se niche lagbhag khali rehta hai.

Teeno me se do bhi haan kahein to bharosa kar lete hain. Ek par bharosa
karna galat hai - dheemi guitar ka tukda bhi baat jaisa lag sakta hai.
"""

from __future__ import annotations

import numpy as np

from ..errors import AnalysisFailed
from ..settings import DEFAULT, Config
from ..ffmpeg.run import read_pcm

# Baat me ZCR isse upar jata hai. Gaane me lagbhag 0.04-0.09 rehta hai.
ZCR_HAD = 0.11

# Baat me itna waqt chup hota hai (saans aur ruknay ke beech)
CHUP_HISSA_HAD = 0.16

# Niche (100 Hz se kam) ka hissa. Sangeet me isse zyada hota hai.
NEECHE_HAD = 0.035

MUSIC = "music"
SPEECH = "speech"
MIXED = "mixed"


async def naapo(
    source: str,
    *,
    config: Config = DEFAULT,
    seconds: float | None = None,
    timeout: float | None = None,
) -> str:
    """music / speech / mixed."""
    kaisa, _ = await vistaar(source, config=config, seconds=seconds, timeout=timeout)
    return kaisa


async def vistaar(
    source: str,
    *,
    config: Config = DEFAULT,
    seconds: float | None = None,
    timeout: float | None = None,
) -> tuple[str, dict[str, float]]:
    """Jawab ke saath teeno naap bhi - report aur jaanch ke liye."""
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
        raise AnalysisFailed("content pehchanne ke liye audio bahut chhota hai")
    return _se_naapo(x, sr)


# Kitne-kitne second ke tukde me jaanch karni hai. 6 second me do-teen
# shabd aa jate hain aur sangeet ka ek-do bar - yani faisla lene layak
# awaaz hoti hai, par itna bada bhi nahi ki baat aur sangeet dono usi ek
# tukde me mil jayein.
TUKDA_S = 6.0

# Itne tukde baat ke nikle to poori file baat hai
BAAT_HISSA = 0.65
# Itne se kam nikle to poori file sangeet hai
SANGEET_HISSA = 0.20


def _gawah(naap: dict[str, float]) -> int:
    """Teen gawah - kitne baat ke haq me hain.

    Ek gawah par bharosa karna galat hai. Dheemi guitar ka tukda bhi
    "baat" jaisa lag sakta hai (ZCR upar, bass kam), aur tez bolne wala
    "sangeet" jaisa (chuppi kam). Teen me se do maangne par ye dono
    galtiyan bach jaati hain.
    """
    n = 0
    if naap["zcr"] > ZCR_HAD:
        n += 1
    if naap["chup_hissa"] > CHUP_HISSA_HAD:
        n += 1
    if naap["neeche_hissa"] < NEECHE_HAD:
        n += 1
    return n


def _se_naapo(x: np.ndarray, sr: int) -> tuple[str, dict[str, float]]:
    x = x[np.isfinite(x)]
    if x.size < sr // 2:
        raise AnalysisFailed("content pehchanne ke liye audio bahut chhota hai")

    poora = {
        "zcr": _zcr(x),
        "chup_hissa": _chup_hissa(x, sr),
        "neeche_hissa": _neeche_hissa(x, sr),
    }

    # Poori file ka ek hi faisla lena kaafi nahi hai. Podcast me beech me
    # sangeet hota hai, gaane me rap ka tukda, aur bahut si file aadhi
    # baat aadhi sangeet hoti hai. Poore ka ausat lene par aisi file me
    # dono ek dusre ko dhak dete hain - jaanch me saaf aadhi-aadhi file
    # "sangeet" nikal rahi thi.
    #
    # Isliye tukdon me jaanch karte hain aur phir ginte hain ki kitne
    # tukde baat ke nikle.
    tukda = int(sr * TUKDA_S)
    baat_tukde = 0
    kul_tukde = 0
    if x.size >= tukda * 2:
        for start in range(0, x.size - tukda + 1, tukda):
            hissa = x[start:start + tukda]
            # Lagbhag khaali tukda chhod dete hain - usme naap ka matlab
            # nahi, aur wo gin liya jaye to chuppi wala gawah jhootha
            # "baat" bol deta hai.
            if float(np.abs(hissa).max()) < 0.005:
                continue
            kul_tukde += 1
            if _gawah({
                "zcr": _zcr(hissa),
                "chup_hissa": _chup_hissa(hissa, sr),
                "neeche_hissa": _neeche_hissa(hissa, sr),
            }) >= 2:
                baat_tukde += 1

    if kul_tukde >= 2:
        hissa = baat_tukde / kul_tukde
        if hissa >= BAAT_HISSA:
            kaisa = SPEECH
        elif hissa <= SANGEET_HISSA:
            kaisa = MUSIC
        else:
            # Na poori baat na poora sangeet. Aise me na sangeet wali chain
            # theek hai na baat wali, isliye beech ka raasta - MIXED par
            # chain narm setting leti hai.
            kaisa = MIXED
        poora["baat_tukde"] = float(baat_tukde)
        poora["kul_tukde"] = float(kul_tukde)
        poora["baat_hissa"] = round(hissa, 3)
        poora["baat_ke_gawah"] = float(_gawah(poora))
        return kaisa, poora

    # File itni chhoti hai ki tukde nahi bante - poore par hi faisla
    gawah = _gawah(poora)
    poora["baat_ke_gawah"] = float(gawah)
    poora["baat_hissa"] = 1.0 if gawah >= 2 else 0.0
    if gawah >= 2:
        return SPEECH, poora
    if gawah == 1:
        return MIXED, poora
    return MUSIC, poora


def _zcr(x: np.ndarray) -> float:
    """Lehar kitni baar shunya paar karti hai - 0 se 1 me.

    Bilkul chup hisse chhod dete hain. Wahan lehar shor ki wajah se
    bar-bar shunya paar karti hai aur ZCR jhootha upar chala jata hai -
    isi galti me pehle chup gaane "baat" gine ja rahe the.
    """
    jaan = np.abs(x) > 0.002
    if jaan.sum() < 1000:
        return 0.0
    y = x[jaan]
    paar = np.count_nonzero(np.diff(np.signbit(y)))
    return round(float(paar) / float(y.size), 5)


def _chup_hissa(x: np.ndarray, sr: int) -> float:
    """Kitna waqt chuppi me beeta - 0 se 1 me.

    20 ms ke tukdon me dekhte hain. Itna hi chhota lena zaruri hai -
    bolne ke beech ki chuppi lagbhag 100-200 ms ki hoti hai, aur bade
    tukde usme awaaz ke saath mil jaate hain.
    """
    tukda = int(sr * 0.02)
    if tukda <= 0 or x.size < tukda:
        return 0.0
    n = x.size // tukda
    blocks = x[: n * tukda].reshape(n, tukda)
    rms = np.sqrt((blocks.astype(np.float64) ** 2).mean(axis=1))

    # Seedha -50 dB rakhne par dheeme gaane me sab kuch chuppi gina jata
    # tha. Isliye had gaane ki apni awaaz se jodte hain - sabse tez tukde
    # se 35 dB niche jo bhi ho, wo chuppi hai.
    sabse = float(rms.max())
    if sabse <= 0:
        return 1.0
    had = max(sabse * (10 ** (-35 / 20)), 1e-5)
    return round(float((rms < had).mean()), 4)


def _neeche_hissa(x: np.ndarray, sr: int) -> float:
    """100 Hz se niche kitni jaan hai - 0 se 1 me."""
    n_fft = 4096
    if x.size < n_fft:
        return 0.0
    win = np.hanning(n_fft).astype(np.float32)
    hop = n_fft

    frames = []
    for start in range(0, x.size - n_fft, hop):
        frames.append(x[start:start + n_fft] * win)
        if len(frames) >= 300:
            break
    if not frames:
        return 0.0

    mag = np.abs(np.fft.rfft(np.stack(frames), axis=1)).mean(axis=0)
    freqs = np.fft.rfftfreq(n_fft, 1.0 / sr)
    total = float(mag.sum())
    if total <= 0:
        return 0.0
    return round(float(mag[freqs < 100.0].sum() / total), 5)


def wajah(kaisa: str, naap: dict[str, float]) -> str:
    """Insaan ke liye - kya laga aur kis gawahi par."""
    base = (
        f"ZCR {naap['zcr']:.3f}, chuppi {naap['chup_hissa'] * 100:.0f}%, "
        f"niche {naap['neeche_hissa'] * 100:.1f}%"
    )
    if "kul_tukde" in naap:
        base += (
            f", {naap['kul_tukde']:.0f} tukdon me se {naap['baat_tukde']:.0f} "
            f"baat ke"
        )
    if kaisa == SPEECH:
        return f"baat lagti hai ({base}) - bass aur widening band, de-essing tez"
    if kaisa == MIXED:
        return f"sangeet aur baat dono ({base}) - narm setting li"
    return f"sangeet hai ({base}) - poori chain chalegi"
