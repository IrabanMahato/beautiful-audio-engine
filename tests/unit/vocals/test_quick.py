# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Tez karaoke - vocals/quick.

Purana karaoke poore gaane se "beech ka hissa" ghata deta tha. Gayak
beech me hota hai, to wo kam ho jata tha - par uske saath kick, snare aur
bass bhi chale jate the, kyunki wo bhi beech me hote hain. Nateeja: gaana
khokhla, patla, aur sunne layak nahi.

Yahan audio ko 160 Hz par do hisson me baanta jata hai: niche ka hissa
chhua hi nahi jata (wahan gayak hota hi nahi), aur sirf upar ke hisse se
beech ka hissa ghataya jata hai. Isi se bass bacha rehta hai.

Baantne wale filter EK-POLE hone chahiye - do-pole par jod ke waqt gaddha
ban jata hai (chain/test_crossover.py me poori baat likhi hai).
"""

from __future__ import annotations

from beautifulaudio.settings import DEFAULT
from beautifulaudio.types import StereoInfo
from beautifulaudio.vocals import quick


def naap_badlo(m, **kw):
    purana = m.stereo
    m.stereo = StereoInfo(**{**{"correlation": purana.correlation,
                               "width": purana.width,
                               "is_fake_stereo": purana.is_fake_stereo}, **kw})
    return purana


def test_nakli_stereo_par_karaoke_nahi_ho_sakta(naap):
    """Dono channel ek jaise hon to "beech ka hissa" poora gaana hai -
    ghatane par kuch bachta hi nahi."""
    purana = naap_badlo(naap, correlation=1.0, width=0.0, is_fake_stereo=True)
    try:
        ho_sakta, wajah = quick.ho_sakta_hai(naap)
        assert not ho_sakta
        assert wajah
    finally:
        naap.stereo = purana


def test_asli_stereo_par_ho_sakta_hai(naap):
    purana = naap_badlo(naap, correlation=0.5, width=0.4, is_fake_stereo=False)
    try:
        ho_sakta, _wajah = quick.ho_sakta_hai(naap)
        assert ho_sakta
    finally:
        naap.stereo = purana


def asli_stereo(naap):
    """Test gaana lagbhag mono hai, isliye karaoke ke liye use asli stereo
    banana padta hai - warna ho_sakta_hai() theek hi mana kar deta hai."""
    return naap_badlo(naap, correlation=0.5, width=0.4, is_fake_stereo=False)


def test_bass_bachane_ke_liye_do_hisse_bante_hain(naap):
    purana = asli_stereo(naap)
    try:
        f = quick.filter_banao(naap, DEFAULT)
    finally:
        naap.stereo = purana
    assert "asplit" in f
    assert "amix" in f


def test_niche_ka_hissa_chhua_nahi_jata(naap):
    """160 Hz se niche gayak hota hi nahi - wahan chhedchhad ka matlab
    sirf bass kharab karna hai."""
    purana = asli_stereo(naap)
    try:
        f = quick.filter_banao(naap, DEFAULT)
    finally:
        naap.stereo = purana
    cut = DEFAULT.karaoke.split_hz
    assert f"lowpass=f={cut:g}" in f


def test_baantne_wale_filter_ek_pole_hain(naap):
    """Do-pole par jod ke waqt gaddha ban jata hai."""
    purana = asli_stereo(naap)
    try:
        f = quick.filter_banao(naap, DEFAULT)
    finally:
        naap.stereo = purana
    cut = DEFAULT.karaoke.split_hz
    assert f"lowpass=f={cut:g}:p=1" in f
    assert f"highpass=f={cut:g}:p=1" in f


def test_taakat_filter_badalti_hai(naap):
    purana = asli_stereo(naap)
    try:
        aadha = quick.filter_banao(naap, DEFAULT, taakat=0.5)
        poora = quick.filter_banao(naap, DEFAULT, taakat=1.0)
    finally:
        naap.stereo = purana
    assert aadha != poora


def test_sirf_gayak_wala_ulta_kaam_karta_hai(naap):
    """Acapella - gayak rakho, baaki hatao."""
    purana = asli_stereo(naap)
    try:
        f = quick.sirf_gayak(naap, DEFAULT)
        assert f
        assert f != quick.filter_banao(naap, DEFAULT)
    finally:
        naap.stereo = purana


def test_nakli_stereo_par_filter_banane_se_hi_rukta_hai(naap):
    """Pehle hi saaf mana karna behtar hai - warna gaana bajta hai aur
    usme awaaz hi nahi hoti."""
    import pytest
    from beautifulaudio.errors import BeautifulAudioError

    purana = naap_badlo(naap, correlation=1.0, width=0.0, is_fake_stereo=True)
    try:
        with pytest.raises(BeautifulAudioError):
            quick.filter_banao(naap, DEFAULT)
    finally:
        naap.stereo = purana
