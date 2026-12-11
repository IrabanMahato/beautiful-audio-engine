# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Crossover ka gaddha - wo keeda jo sunai nahi deta tha.

Ye jaanch sabse zyada kaam ki hai is poore folder me, kyunki ye us galti
ko pakadti hai jo "chal gaya" dekhne par bilkul theek lagti thi.

Baat ye hai: audio ko do hisson me baantna ho to lowpass aur highpass ek
hi frequency par lagate hain, aur phir dono jod dete hain. Do-pole
(12 dB/octave) filter us frequency par 180 degree ulte ho jate hain -
yani jodne par ek dusre ko kaat dete hain aur wahin gaddha ban jata hai.

Ek-pole (6 dB/octave) filter wahan 90 degree par hote hain aur seedhe jud
jate hain.

Jaanch ka tarika: asli ffmpeg se dono tarah ke crossover chala kar
115 Hz par urja naapte hain.
"""

from __future__ import annotations

import shutil
import subprocess

import numpy as np
import pytest

ffmpeg_hai = shutil.which("ffmpeg") is not None
pytestmark = pytest.mark.skipif(not ffmpeg_hai, reason="ffmpeg nahi mila")

CUT = 115.0


def urja_115_hz(path: str) -> float:
    """115 Hz ke aas-paas kitni urja hai."""
    import wave

    with wave.open(path) as w:
        sr = w.getframerate()
        raw = w.readframes(w.getnframes())
        ch = w.getnchannels()
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float64)
    if ch == 2:
        x = x.reshape(-1, 2).mean(axis=1)
    n = 16384
    if x.size < n:
        return 0.0
    win = np.hanning(n)
    mag = np.zeros(n // 2 + 1)
    frames = 0
    for s in range(0, x.size - n, n // 2):
        mag += np.abs(np.fft.rfft(x[s:s + n] * win))
        frames += 1
    mag /= max(frames, 1)
    freqs = np.fft.rfftfreq(n, 1.0 / sr)
    band = (freqs > CUT - 25) & (freqs < CUT + 25)
    return float(mag[band].sum())


def chalao(src: str, out: str, fc: str) -> None:
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", src,
         "-filter_complex", fc, "-map", "[out]", out],
        check=True, capture_output=True,
    )


def test_do_pole_crossover_gaddha_banata_hai(ghar):
    """Pehle yahi laga hua tha - aur isi se bass ka pet kat gaya tha."""
    src = str(ghar / "cross_src.wav")
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
         "-f", "lavfi", "-i", "anoisesrc=d=5:c=pink:r=48000:a=0.3",
         "-ac", "2", src],
        check=True, capture_output=True,
    )
    out = str(ghar / "cross_p2.wav")
    chalao(src, out,
           f"[0:a]asplit=2[a][b];"
           f"[a]lowpass=f={CUT}:p=2[lo];[b]highpass=f={CUT}:p=2[hi];"
           f"[lo][hi]amix=inputs=2:normalize=0[out]")
    pehle, baad = urja_115_hz(src), urja_115_hz(out)
    gira = (baad - pehle) / pehle * 100.0
    assert gira < -5.0, f"do-pole par gaddha dikhna chahiye tha, mila {gira:+.2f}%"


def test_ek_pole_crossover_sapaat_rehta_hai(ghar):
    """Ilaj - dono taraf p=1."""
    src = str(ghar / "cross_src.wav")
    out = str(ghar / "cross_p1.wav")
    chalao(src, out,
           f"[0:a]asplit=2[a][b];"
           f"[a]lowpass=f={CUT}:p=1[lo];[b]highpass=f={CUT}:p=1[hi];"
           f"[lo][hi]amix=inputs=2:normalize=0[out]")
    pehle, baad = urja_115_hz(src), urja_115_hz(out)
    farak = (baad - pehle) / pehle * 100.0
    assert farak > -3.0, f"ek-pole par bhi gaddha mila: {farak:+.2f}%"


def test_engine_ki_chain_me_ek_pole_hi_lagta_hai(naap, faisla):
    """Code me jaanch - kahin dobara p=2 na likh diya jaye."""
    from beautifulaudio.chain import builder

    fc, _ = builder.banao(naap, faisla, mono_low=True)
    if "c0=0.5*c0" in fc:
        hissa = fc[fc.index("asplit=2[lo_in]"):fc.index("c0=0.5*c0") + 200]
        assert f"lowpass=f={CUT:g}:p=1" in hissa
        assert f"highpass=f={CUT:g}:p=1" in hissa


def test_bass_mono_karne_par_niche_ki_urja_girti_nahi(naap, faisla, gaana, ghar):
    """Poori chain par asli jaanch - 60-250 Hz girna nahi chahiye."""
    from beautifulaudio.chain import builder
    from dataclasses import replace

    p0 = replace(faisla, gain_db=0.0, air_db=0.0, kick_db=0.0, notes=[])
    bina, _ = builder.banao(naap, p0, mono_low=False, advanced=False)
    saath, _ = builder.banao(naap, p0, mono_low=True, advanced=False)

    a = str(ghar / "mono_bina.wav")
    b = str(ghar / "mono_saath.wav")
    chalao(gaana, a, bina)
    chalao(gaana, b, saath)
    farak = (urja_115_hz(b) - urja_115_hz(a)) / urja_115_hz(a) * 100.0
    assert farak > -3.0, f"bass mono karne par 115 Hz {farak:+.2f}% gir gaya"
