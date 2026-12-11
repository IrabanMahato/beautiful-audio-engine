# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Har effect sach me kuch karta hai - 'chal gaya' se aage ki jaanch.

Ye jaanch isliye hai ki ffmpeg exit code 0 dene ke baad bhi effect bekaar
ho sakta hai. Teen baar aisa hua:

  - Nightcore/Slowed/Vaporwave: asetrate ke saath atempo laga tha. Dono
    ek dusre ko kaat dete the - gaane ki lambai bilkul wahi rehti thi.
  - DJ Special: asendcmd ka target adhoora tha, isliye sweep kabhi chale
    hi nahi. ffmpeg chup raha.
  - 8D/Wide: stereo chaudi hui ya nahi, ye sirf naap se pata chalta hai.

Isliye har effect ke liye yahan likha hai ki uska ASAR kis naap me dikhna
chahiye - lambai me, chaudai me, ya spectrum me.
"""

from __future__ import annotations

import shutil
import subprocess

import pytest

from beautifulaudio.report import compare
from beautifulaudio.settings import DEFAULT
from beautifulaudio.studio import rack

ffmpeg_hai = shutil.which("ffmpeg") is not None
pytestmark = [
    pytest.mark.skipif(not ffmpeg_hai, reason="ffmpeg nahi mila"),
    pytest.mark.dheema,
]

# Kis effect ka asar kahan dikhna chahiye
SPEED = ("nightcore", "slowed", "vaporwave")
CHAUDAI = ("8d", "wide")


def lagao(src: str, out: str, f: str) -> None:
    fc = f"[0:a]{f}[out]"
    r = subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", src,
         "-filter_complex", fc, "-map", "[out]", out],
        capture_output=True, text=True,
    )
    assert r.returncode == 0, r.stderr[-400:]


@pytest.mark.parametrize("naam", [e.naam for e in rack.sab()])
async def test_har_effect_naap_me_dikhta_hai(naam, gaana, naap, ghar, napo_file):
    """Sabse zaruri jaanch: effect lagne ke BAAD naap badalni chahiye."""
    f = rack.lo(naam).banao(naap, DEFAULT, 1.0)
    out = str(ghar / f"fx_{naam}.wav")
    lagao(gaana, out, f)
    baad = await napo_file(out)
    assert compare.kuch_badla(naap, baad), (
        f"{naam} chala par naap me kuch nahi badla - effect toota hua hai"
    )


@pytest.mark.parametrize("naam", SPEED)
async def test_speed_wale_effect_lambai_badalte_hain(naam, gaana, naap, ghar,
                                                     napo_file):
    """Yahi wo jaanch hai jo atempo wala keeda pakadti hai.

    Pehle teeno effect bina galti chalte the aur gaane ki lambai bilkul
    wahi rehti thi - yani kuch hua hi nahi tha.
    """
    f = rack.lo(naam).banao(naap, DEFAULT, 1.0)
    out = str(ghar / f"speed_{naam}.wav")
    lagao(gaana, out, f)
    baad = await napo_file(out)
    farak = baad.duration - naap.duration
    assert abs(farak) > 0.5, (
        f"{naam} ke baad lambai {naap.duration:.2f}s se {baad.duration:.2f}s - "
        f"kuch nahi badla"
    )
    if naam == "nightcore":
        assert farak < 0, "nightcore par gaana chhota hona chahiye"
    else:
        assert farak > 0, f"{naam} par gaana lamba hona chahiye"


@pytest.mark.parametrize("naam", CHAUDAI)
async def test_chaudai_wale_effect_stereo_badalte_hain(naam, gaana_stereo,
                                                       naap_stereo, ghar, napo_file):
    f = rack.lo(naam).banao(naap_stereo, DEFAULT, 1.0)
    out = str(ghar / f"wide_{naam}.wav")
    lagao(gaana_stereo, out, f)
    baad = await napo_file(out)
    assert baad.stereo.width > naap_stereo.stereo.width, (
        f"{naam} ke baad chaudai {naap_stereo.stereo.width:.3f} se "
        f"{baad.stereo.width:.3f} - badhi nahi"
    )


async def test_8d_awaaz_ko_ghumata_hai(gaana_stereo, naap_stereo, ghar, napo_file):
    """8D ka matlab hai awaaz sir ke chaaron taraf ghoomti hai - uski
    pehchan ye hai ki dono channel ka rishta (correlation) toot jata hai."""
    f = rack.lo("8d").banao(naap_stereo, DEFAULT, 1.0)
    out = str(ghar / "fx_8d_corr.wav")
    lagao(gaana_stereo, out, f)
    baad = await napo_file(out)
    assert baad.stereo.correlation < naap_stereo.stereo.correlation - 0.1


async def test_dj_special_ke_sweep_sach_me_chalte_hain(gaana, naap, ghar):
    """asendcmd ka target poora 'filter@label' hona chahiye.

    Bare label par ffmpeg chup-chaap kuch nahi karta - aur sweep kabhi
    chale hi nahi the. Jaanch ka tarika: gaane ke do hisson ka spectrum
    alag hona chahiye, kyunki sweep waqt ke saath badalta hai.
    """
    import wave

    import numpy as np

    f = rack.lo("dj_special").banao(naap, DEFAULT, 1.0)
    out = str(ghar / "fx_sweep.wav")
    lagao(gaana, out, f)

    with wave.open(out) as w:
        sr = w.getframerate()
        ch = w.getnchannels()
        raw = w.readframes(w.getnframes())
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float64)
    if ch == 2:
        x = x.reshape(-1, 2).mean(axis=1)

    def centroid(y):
        n = 8192
        if y.size < n:
            return 0.0
        mag = np.abs(np.fft.rfft(y[:n] * np.hanning(n)))
        freqs = np.fft.rfftfreq(n, 1.0 / sr)
        return float((freqs * mag).sum() / max(mag.sum(), 1e-9))

    teesra = x.size // 3
    a = centroid(x[:teesra])
    b = centroid(x[teesra * 2:])
    assert abs(a - b) > 150.0, (
        f"sweep ka koi asar nahi - dono hisson ka wazan {a:.0f} aur {b:.0f} Hz"
    )
