# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Awaaz kitni tez hai - loudness.

Sabse zaruri naap. Iske bina kuch nahi ho sakta, aur isi par poori chain
ka gain tika hai.

Jaanch ka tarika khaas hai: hamari naap ko ffmpeg ki APNI ebur128 naap se
milate hain. Agar dono me farak aaya, to hamari parsing me kuch galat hai.
Bina is jaanch ke sirf "koi number aa gaya" dekhne ko milta, aur galat
number bhi number hi dikhta hai.
"""

from __future__ import annotations

import shutil
import subprocess

import pytest

from beautifulaudio.analysis import loudness
from beautifulaudio.settings import DEFAULT
from beautifulaudio.types import Loudness

ffmpeg_hai = shutil.which("ffmpeg") is not None


def ffmpeg_ki_apni_naap(path: str) -> dict:
    r = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", path,
         "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    got = {}
    for line in r.stderr.splitlines():
        if "I:" in line and "LUFS" in line:
            got["I"] = float(line.split("I:")[1].split("LUFS")[0])
        if "Peak:" in line and "dBFS" in line:
            got["TP"] = float(line.split("Peak:")[1].split("dBFS")[0])
    return got


@pytest.mark.skipif(not ffmpeg_hai, reason="ffmpeg nahi mila")
async def test_hamari_naap_ffmpeg_se_milti_hai(gaana):
    hamari = await loudness.poora_naap(gaana, timeout=30.0)
    unki = ffmpeg_ki_apni_naap(gaana)
    assert abs(hamari.integrated - unki["I"]) < 0.3
    assert abs(hamari.true_peak - unki["TP"]) < 0.5


@pytest.mark.skipif(not ffmpeg_hai, reason="ffmpeg nahi mila")
async def test_jhalak_poori_naap_se_milti_hai(gaana):
    """Jhalak chhoti naap hai - sirf shuruaat se.

    Wo poori naap jitni theek nahi hoti, par ek-do dB ke andar honi
    chahiye. Isse zyada farak matlab wo kisi kaam ki nahi.
    """
    jhalak = await loudness.jhalak(gaana, seconds=10.0)
    poori = await loudness.poora_naap(gaana, timeout=30.0)
    assert abs(jhalak.integrated - poori.integrated) < 3.0


def test_dheeme_gaane_ko_uthaya_jata_hai():
    l = Loudness(integrated=-30.0, true_peak=-15.0, lra=4.0)
    assert loudness.kitna_uthana(l, DEFAULT) > 10.0


def test_tez_gaane_ko_giraya_jata_hai():
    l = Loudness(integrated=-8.0, true_peak=-0.5, lra=4.0)
    assert loudness.kitna_uthana(l, DEFAULT) < 0.0


def test_nishane_par_pade_gaane_ko_chhua_nahi_jata():
    l = Loudness(integrated=DEFAULT.targets.integrated_lufs, true_peak=-3.0, lra=4.0)
    assert abs(loudness.kitna_uthana(l, DEFAULT)) < 0.3


def test_gain_ki_had_lagti_hai():
    """Bahut dheeme gaane par behad gain dena galat hai - uske saath shor
    bhi uthta hai. Us haal me thoda dheema rehne dena behtar hai."""
    l = Loudness(integrated=-60.0, true_peak=-40.0, lra=2.0)
    assert loudness.kitna_uthana(l, DEFAULT) <= DEFAULT.targets.max_gain_db
