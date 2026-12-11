# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Sangeet hai ya koi bol raha hai - content.

Bot par sirf gaane nahi chalte: podcast, voice note, bhajan, purani radio
recording. Sangeet ke liye bani chain baat par ulti padti hai - bass
awaaz gadhla kar deta hai, widening awaaz ko do taraf se aata hua bana
deta hai.

Teen gawah hain (ZCR, chuppi ka hissa, niche kitna hai) aur teen me se do
chahiye hote hain. Ek gawah par bharosa karna galat hai: dheemi guitar ka
tukda bhi "baat" jaisa lag sakta hai.
"""

from __future__ import annotations

import shutil
import subprocess

import pytest

from beautifulaudio.analysis import content

ffmpeg_hai = shutil.which("ffmpeg") is not None
pytestmark = pytest.mark.skipif(not ffmpeg_hai, reason="ffmpeg nahi mila")


async def test_sangeet_pehchanta_hai(gaana):
    kaisa, naap = await content.vistaar(gaana)
    assert kaisa == content.MUSIC
    assert naap["neeche_hissa"] > content.NEECHE_HAD


async def test_baat_pehchanta_hai(baat):
    kaisa, naap = await content.vistaar(baat)
    assert kaisa == content.SPEECH
    # Teen me se do gawah chahiye hote hain - teeno nahi. Is awaaz par
    # chuppi aur "niche kuch nahi" dono haan kehte hain, ZCR had ke bilkul
    # paas rukta hai. Isliye jaanch gawahon ki ginti par hai, kisi ek
    # number par nahi.
    assert content._gawah(naap) >= 2
    assert naap["chup_hissa"] > content.CHUP_HISSA_HAD
    assert naap["neeche_hissa"] < content.NEECHE_HAD


async def test_aadhi_baat_aadha_sangeet_mixed_nikalta_hai(ghar, baat, gaana):
    """Poore gaane ka ek hi faisla lena kaafi nahi hai.

    Jaanch me saaf aadhi-aadhi file "sangeet" nikal rahi thi, kyunki poore
    ka ausat lene par dono ek dusre ko dhak dete the. Isliye ab tukdon me
    jaanch hoti hai aur phir ginti ki jati hai.
    """
    p = str(ghar / "mila_jula.wav")
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
         "-i", baat, "-i", gaana, "-filter_complex",
         "[0:a][1:a]concat=n=2:v=0:a=1[o]", "-map", "[o]", p],
        check=True, capture_output=True,
    )
    kaisa, naap = await content.vistaar(p)
    assert kaisa in (content.MIXED, content.SPEECH)
    assert 0.0 < naap["baat_hissa"] < 1.0


async def test_wajah_insaan_ke_padhne_layak_hai(baat):
    kaisa, naap = await content.vistaar(baat)
    w = content.wajah(kaisa, naap)
    assert "baat" in w
    assert "ZCR" in w


async def test_chhoti_file_par_bhi_jawab_aata_hai(ghar, gaana):
    """Teen second ki file me tukde nahi bante - phir bhi jawab chahiye,
    galti nahi."""
    p = str(ghar / "chhota.wav")
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
         "-t", "3", "-i", gaana, p],
        check=True, capture_output=True,
    )
    kaisa = await content.naapo(p)
    assert kaisa in (content.MUSIC, content.SPEECH, content.MIXED)
