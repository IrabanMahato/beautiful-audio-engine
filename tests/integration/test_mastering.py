# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Poori chain, asli ffmpeg, aur nateeje ki naap.

Ye wo jaanch hai jo is engine ke do wade sach sabit karti hai:

  1. Awaaz -16 LUFS par aayegi aur chhat ke andar rahegi.
  2. Nateeja NARM hoga - tez (sharp) nahi.

Doosra wada naapna mushkil lagta hai, par hai nahi. Teekhapan 2-5 kHz ke
ilake me rehta hai, aur "narm" ka matlab hai: us ilake me urja badhni
nahi chahiye, jabki bass aur hawa badh sakti hai.
"""

from __future__ import annotations

import shutil
import subprocess

import numpy as np
import pytest

from beautifulaudio.analysis import profile
from beautifulaudio.chain import builder, calibrate
from beautifulaudio.report import compare
from beautifulaudio.settings import DEFAULT

ffmpeg_hai = shutil.which("ffmpeg") is not None
pytestmark = [
    pytest.mark.skipif(not ffmpeg_hai, reason="ffmpeg nahi mila"),
    pytest.mark.dheema,
]


def band_hissa_db(path: str, lo: float, hi: float) -> float:
    """Diye gaye ilake ka hissa, dB me - poori awaaz ke muqable.

    Hissa liya jata hai, seedhi urja nahi. Wajah: chain awaaz ko 12-17 dB
    uthati hai, isliye har ilaka "badha hua" dikhega. Sawal ye nahi hai ki
    kya badha - sawal ye hai ki JHUKAV (tilt) kis taraf gaya: kaun sa
    ilaka baki sabke muqable upar gaya.

    Urja (|FFT| ka square) par naapte hain, seedhe magnitude par nahi.
    Magnitude ka jod chaude ilakon ko bada dikhata hai (kyunki usme zyada
    bin aate hain), aur usse jawab ilake ki chaudai par nirbhar ho jata
    hai. Urja ka hissa wahi batata hai jo kaan sunta hai.
    """
    import wave

    with wave.open(path) as w:
        sr = w.getframerate()
        ch = w.getnchannels()
        raw = w.readframes(w.getnframes())
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0
    if ch == 2:
        x = x.reshape(-1, 2).mean(axis=1)
    n = 8192
    if x.size < n:
        return 0.0
    win = np.hanning(n)
    urja = np.zeros(n // 2 + 1)
    frames = 0
    for s in range(0, x.size - n, n):
        urja += np.abs(np.fft.rfft(x[s:s + n] * win)) ** 2
        frames += 1
    urja /= max(frames, 1)
    freqs = np.fft.rfftfreq(n, 1.0 / sr)
    band = urja[(freqs >= lo) & (freqs <= hi)].sum()
    kul = urja.sum()
    if band <= 0 or kul <= 0:
        return -200.0
    return 10.0 * np.log10(band / kul)


def jhukav(pehle: str, baad: str, lo: float, hi: float) -> float:
    """Is ilake ka hissa kitne dB badla - dhanatmak matlab upar."""
    return band_hissa_db(baad, lo, hi) - band_hissa_db(pehle, lo, hi)


def naapo_wav(path: str) -> tuple[float, float]:
    r = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", path,
         "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    I = TP = None
    for line in r.stderr.splitlines():
        if "I:" in line and "LUFS" in line:
            I = float(line.split("I:")[1].split("LUFS")[0])
        if "Peak:" in line and "dBFS" in line:
            TP = float(line.split("Peak:")[1].split("dBFS")[0])
    return I, TP


async def master_karo(src: str, out: str, naap, *, bass=None):
    p = profile.faisla(naap)
    p = await calibrate.gain_theek_karo(src, naap, p, bass_level=bass)
    fc, notes = builder.banao(naap, p, bass_level=bass)
    r = subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", src,
         "-filter_complex", fc, "-map", "[out]", out],
        capture_output=True, text=True,
    )
    assert r.returncode == 0, r.stderr[-600:]
    return p, notes


async def test_dheema_gaana_nishane_par_aata_hai(gaana, naap, ghar):
    """-34 LUFS se -16 LUFS tak - aur chhat ke andar."""
    out = str(ghar / "master.wav")
    await master_karo(gaana, out, naap)
    I, TP = naapo_wav(out)
    assert abs(I + 16.0) < 1.5, f"{I} LUFS par aaya"
    chhat = DEFAULT.targets.true_peak_dbtp - DEFAULT.targets.codec_headroom_db
    assert TP <= chhat + 0.3, f"true peak {TP} - chhat {chhat} paar ki"


async def test_nateeja_narm_hai_tez_nahi(gaana, naap, ghar):
    """Asli jaanch: chubhan ka ilaka (2-5 kHz) badhna nahi chahiye."""
    out = str(ghar / "master_narm.wav")
    await master_karo(gaana, out, naap)

    farak = jhukav(gaana, out, 2000.0, 5000.0)
    assert farak < 2.0, f"chubhan ka ilaka {farak:+.2f} dB badh gaya"


async def test_bass_bachta_hai(gaana, naap, ghar):
    """Narmi ka matlab bass kaatna nahi hai.

    Ilaka 40-150 Hz liya hai, 250 tak nahi. Wajah: 250-300 Hz ki katauti
    JAANBUJH KAR lagti hai (wahan zyadatar gaano me ek bhaari si parat
    hoti hai jo awaaz gadhla karti hai). Us katauti ko "bass gir gaya"
    ginna galat hoga - wo sudhaar hai, nuksaan nahi. Asli bass neeche
    hai, aur wo girna nahi chahiye.
    """
    out = str(ghar / "master_bass.wav")
    await master_karo(gaana, out, naap)
    farak = jhukav(gaana, out, 40.0, 150.0)
    assert farak > -1.5, f"bass {farak:+.2f} dB gir gaya"


async def test_gandlahat_ki_katauti_halki_rehti_hai(gaana, naap, ghar):
    """250-300 Hz ki katauti jaanbujh kar hai, par halki honi chahiye -
    zyada kaatne par gaana patla aur khokhla lagta hai."""
    out = str(ghar / "master_mud.wav")
    await master_karo(gaana, out, naap)
    farak = jhukav(gaana, out, 230.0, 300.0)
    assert -4.0 < farak < 1.0, f"gandlahat ka ilaka {farak:+.2f} dB badla"


async def test_nateeja_phata_hua_nahi_hota(gaana, naap, ghar, napo_file):
    out = str(ghar / "master_clip.wav")
    await master_karo(gaana, out, naap)
    baad = await napo_file(out)
    assert baad.dynamics.clipped_pct < 0.01


async def test_nateeja_kuchla_hua_nahi_hota(gaana, naap, ghar, napo_file):
    """Hamara compressor narm hai - crest 5 dB se zyada nahi girna chahiye."""
    out = str(ghar / "master_crest.wav")
    await master_karo(gaana, out, naap)
    baad = await napo_file(out)
    assert baad.dynamics.crest_db > naap.dynamics.crest_db - 5.0


async def test_bass_boost_naam_ke_layak_hai(gaana, naap, ghar):
    """Purane engine me bass boost sirf naam ka tha - +5.5 dB, aur sunne
    me halka lagta tha."""
    bina = str(ghar / "bass_bina.wav")
    saath = str(ghar / "bass_saath.wav")
    await master_karo(gaana, bina, naap)
    await master_karo(gaana, saath, naap, bass="strong")
    farak = jhukav(bina, saath, 40.0, 120.0)
    assert farak > 1.0, f"bass boost se sirf {farak:+.2f} dB badha"


async def test_bass_boost_ke_baad_bhi_chhat_ke_andar(gaana, naap, ghar):
    """Bina limiter ke zyada bass matlab fati awaaz."""
    out = str(ghar / "bass_monster.wav")
    await master_karo(gaana, out, naap, bass="monster")
    _I, TP = naapo_wav(out)
    chhat = DEFAULT.targets.true_peak_dbtp - DEFAULT.targets.codec_headroom_db
    assert TP <= chhat + 0.4, f"monster bass par peak {TP} nikla"


async def test_compare_bhi_sab_theek_kehta_hai(gaana, naap, ghar, napo_file):
    out = str(ghar / "master_cmp.wav")
    await master_karo(gaana, out, naap)
    baad = await napo_file(out)
    n = compare.nishane_par(baad)
    bure = [k for k, v in n.items() if not v]
    assert not bure, f"ye jaanch fail hui: {bure}"
    narm, wajah = compare.narm_hai(naap, baad)
    assert narm, wajah
    assert compare.kuch_badla(naap, baad)
