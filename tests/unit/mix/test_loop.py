# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Beat dohrana, hakla, ulti awaaz - mix/loop.

Sab kuch BPM par tika hai. Agar tukda beat par nahi kata, to dohrane par
taal toot jati hai aur gaana bikhra hua lagta hai. Hamare paas BPM hai,
isliye ho sakta hai - aur isi wajah se zyadatar bot me ye cheez nahi hai.
"""

from __future__ import annotations

import pytest

from beautifulaudio.errors import GalatSetting
from beautifulaudio.mix import loop


def test_sample_per_beat_ka_hisaab():
    """128 BPM par 48 kHz me ek beat 22500 sample ka hota hai."""
    assert loop.sample_per_beat(128.0, 48000) == 22500
    assert loop.sample_per_beat(120.0, 48000) == 24000


def test_beat_ka_waqt():
    assert abs(loop.beat_ka_waqt(120.0) - 0.5) < 1e-9


def test_shunya_bpm_par_saaf_galti():
    with pytest.raises(GalatSetting):
        loop.sample_per_beat(0.0)
    with pytest.raises(GalatSetting):
        loop.beat_ka_waqt(-5.0)


def test_waqt_beat_par_khisak_jata_hai():
    """Pachaas second par shayad beat na ho. Thoda khiska kar beat par le
    aate hain - farak aadhe beat se kam hota hai, kaan ko pata hi nahi
    chalta, par taal bachi rehti hai."""
    ek = loop.beat_ka_waqt(120.0)
    par = loop.beat_par_lao(5.07, 120.0)
    assert abs(par / ek - round(par / ek)) < 1e-9
    assert abs(par - 5.07) < ek


def test_dohrao_filter_banata_hai():
    f = loop.dohrao(120.0, kahan_se=2.0, kitni_beat=2, kitni_baar=3)
    assert "aloop=loop=3" in f
    assert f"size={24000 * 2}" in f


def test_bade_tukde_par_had_lagti_hai():
    """aloop poora tukda memory me rakhta hai, aur aath beat se bada tukda
    dohrav jaisa nahi lagta - gaana ruk gaya lagta hai."""
    with pytest.raises(GalatSetting):
        loop.dohrao(120.0, kitni_beat=99)


def test_hakla_beat_ke_hisse_par_hota_hai():
    f = loop.aadha_dohrao(120.0, hissa=4, kitni_baar=7)
    assert "aloop=loop=7" in f
    assert f"size={24000 // 4}" in f


def test_adhoora_hissa_mana_hai():
    """Beat ke poore hisse hi chalte hain - teen par taal toot jati hai."""
    with pytest.raises(GalatSetting):
        loop.aadha_dohrao(120.0, hissa=3)


def test_ulta_tukda_beat_par_kata_jata_hai():
    f = loop.ulta(2.0, 1.0, bpm=120.0)
    assert "areverse" in f
    assert "asetpts" in f, "atrim ke baad asetpts ke bina tukda chup gina jata hai"


def test_ulta_bina_bpm_bhi_chalta_hai():
    f = loop.ulta(2.0, 1.0)
    assert "areverse" in f


def test_shunya_lambai_wala_tukda_mana_hai():
    with pytest.raises(GalatSetting):
        loop.ulta(2.0, 0.0)


def test_filter_banao_naam_se_chalta_hai():
    for kaisa in ("dohrao", "hakla", "tez_hakla", "ulta"):
        f, wajah = loop.filter_banao(128.0, kaisa=kaisa, kahan_se=1.0)
        assert f and wajah


def test_anjaan_khel_par_saaf_galti():
    with pytest.raises(GalatSetting):
        loop.filter_banao(128.0, kaisa="jhatka")


def test_wajah_me_waqt_likha_hota_hai():
    _f, wajah = loop.filter_banao(128.0, kaisa="dohrao", kitni_beat=1)
    assert "ms" in wajah
    assert "128" in wajah
