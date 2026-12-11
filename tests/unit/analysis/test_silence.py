# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Shuru-ant ki chuppi - silence.

YouTube ke bahut se gaane das-bees second ki chuppi ya logo se shuru hote
hain. Bot usme kuch nahi karta, aur group me baitha banda samajhta hai ki
bot atak gaya - /skip maar deta hai. Gaana kharab nahi tha, shuruaat
kharab thi.
"""

from __future__ import annotations

import shutil

import pytest

from beautifulaudio.analysis import silence

ffmpeg_hai = shutil.which("ffmpeg") is not None


def test_chhoti_chuppi_nahi_kaati_jati():
    """Gaane ke beech saans lene jaisi chuppi hoti hai - wo kaatni nahi."""
    aage, peeche = silence.kaatna_hai(0.2, 0.2)
    assert aage == 0.0 and peeche == 0.0


def test_thodi_chuppi_chhodi_jati_hai():
    """Bilkul kaat dene par gaana jhatke se shuru hota hai, jaise kisi ne
    beech me se chala diya ho."""
    aage, _ = silence.kaatna_hai(12.0, 0.0)
    assert 11.0 < aage < 12.0
    assert aage < 12.0


def test_bahut_lambi_chuppi_par_had_lagti_hai():
    """Naap galat ho jaye to gaane ka asli hissa kat sakta hai - aur aisi
    galti sudharne ka mauka nahi milta."""
    aage, _ = silence.kaatna_hai(300.0, 0.0)
    assert aage <= silence.KAAT_HAD_S


def test_filter_do_baar_lagane_par_dohra_nahi_kaatta():
    """Faisla ek baar hota hai, filter har baar banta hai.

    Dono ko ek hi function me rakhne par faisla dobara lagta tha - 12
    second ki chuppi me se pehle 11.75 kata, phir usi ka 11.5 - aur gaana
    sach me kat jata tha.
    """
    aage, peeche = silence.kaatna_hai(12.0, 6.0)
    a = silence.kaat_filter(aage, peeche, 34.0)
    b = silence.kaat_filter(aage, peeche, 34.0)
    assert a == b
    assert f"{aage:.3f}" in a


def test_kuch_kaatna_na_ho_to_filter_nahi_banta():
    assert silence.kaat_filter(0.0, 0.0, 180.0) is None


def test_filter_me_asetpts_hamesha_hota_hai():
    """atrim ke baad asetpts ZARURI hai.

    Bina uske kata hua gaana apne purane waqt par rehta hai - yani 12
    second par shuru hota hai - aur aage ka filter us khali 12 second ko
    chuppi samajh kar bajata hai. Poori mehnat bekaar.
    """
    f = silence.kaat_filter(11.75, 0.0, 34.0)
    assert "asetpts" in f


@pytest.mark.skipif(not ffmpeg_hai, reason="ffmpeg nahi mila")
async def test_asli_chuppi_pakdi_jati_hai(chup_wala):
    lead, tail = await silence.naapo(chup_wala, timeout=30.0)
    assert 11.5 < lead < 12.5
    assert 5.5 < tail < 6.5


@pytest.mark.skipif(not ffmpeg_hai, reason="ffmpeg nahi mila")
async def test_kaatne_ke_baad_gaana_awaaz_se_shuru_hota_hai(chup_wala, ghar, chalao):
    lead, tail = await silence.naapo(chup_wala, timeout=30.0)
    aage, peeche = silence.kaatna_hai(lead, tail)
    from beautifulaudio.ffmpeg.probe import duration_aur_format
    info = await duration_aur_format(chup_wala, timeout=20.0)

    out = str(ghar / "kata.wav")
    assert chalao(chup_wala, out, af=silence.kaat_filter(aage, peeche, info["duration"]))

    l2, _t2 = await silence.naapo(out, timeout=30.0)
    assert l2 < 0.4, "kaatne ke baad bhi shuru me chuppi bachi hai"


@pytest.mark.skipif(not ffmpeg_hai, reason="ffmpeg nahi mila")
async def test_bina_chuppi_wale_gaane_par_kuch_nahi_kaatta(gaana):
    lead, tail = await silence.naapo(gaana, timeout=30.0)
    aage, peeche = silence.kaatna_hai(lead, tail)
    assert aage == 0.0
