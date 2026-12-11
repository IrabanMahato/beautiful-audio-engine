# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Awaaz baantne wale hisse - multiband, dyneq, deess, stabilize.

Ye wo hisse hain jo audio ko tukdon me baant kar alag-alag sambhalte hain
aur phir jod dete hain. Inhe seedhi maala me rakha hi nahi ja sakta,
isliye builder inhe alag tukde ki tarah jodta hai.

Inka faida asli hai: multiband ke bina kick par poora gaana daba jata hai
("pumping"), aur dynamic de-esser ke bina "sa" ko dabane ka matlab poore
gaane ki chamak kam karna hota hai.
"""

from __future__ import annotations

from beautifulaudio.chain import deess, dyneq, multiband, stabilize
from beautifulaudio.ffmpeg.graph import Graph
from beautifulaudio.settings import DEFAULT
from beautifulaudio.types import Loudness, Profile


def test_multiband_teen_ilakon_me_baantta_hai(naap):
    fc = multiband.filter_banao(naap, DEFAULT)
    if fc is None:
        return
    assert fc.count("acompressor") == 3
    assert "amix=inputs=3" in fc


def test_multiband_do_do_karke_baantta_hai(naap):
    """Teen hisse EK SAATH baantna galat hai, aur yahi keeda tha.

    Ek-pole filter sirf 6 dB/octave girta hai, isliye "niche" wale hisse
    me beech ki awaaz bhi bhari padti hai. Teeno hisse ek saath banakar
    jodne par beech ka ilaka teen jagah se aata hai aur chadh jata hai -
    naap me chubhan ka ilaka +2.3 dB upar chala gaya tha.

    Ilaj: ek baar me do hisse. Isliye do asplit=2 dikhne chahiye, ek
    asplit=3 nahi.
    """
    fc = multiband.filter_banao(naap, DEFAULT)
    if fc is None:
        return
    assert fc.count("asplit=2") == 2, "teen hisse ek saath baante gaye hain"
    assert "asplit=3" not in fc


def test_dyneq_bhi_do_do_karke_baantta_hai(naap):
    """Yahi baat dynamic EQ par bhi laagu hai. Wahan teesri copy sirf key
    ke liye hai - wo jod me nahi jaati, isliye asplit=3 wahan theek hai,
    par mid aur high ek complementary jod se bante hain."""
    fc = dyneq.filter_banao(naap, DEFAULT)
    if fc is None:
        return
    assert "asplit=2[dq_m][dq_h]" in fc
    assert "amix=inputs=3" in fc


def test_multiband_ke_tukde_bina_gaddhe_ke_jurte_hain(naap):
    """Baantne wale filter ek-pole hone chahiye - warna jod par gaddha."""
    fc = multiband.filter_banao(naap, DEFAULT)
    if fc is None:
        return
    assert "lowpass=f=200:p=1" in fc
    assert "highpass=f=200:p=1" in fc
    assert ":p=2" not in fc


def test_har_band_ki_had_uske_apne_star_ke_hisaab_se(naap):
    """Bass sabse tez hota hai, upar ka hissa sabse dheema. Teeno par ek
    jaisi had rakhne ka matlab hai bass ko poora dabana aur upar ko
    bilkul na dabana - yani mix ko teekha kar dena."""
    import re

    fc = multiband.filter_banao(naap, DEFAULT)
    if fc is None:
        return
    hadein = [float(x) for x in re.findall(r"threshold=(\d+\.\d+)", fc)]
    assert len(hadein) == 3
    # niche > beech > upar (dB me ulta, ratio me seedha)
    assert hadein[0] > hadein[1] > hadein[2], f"had ka kram galat: {hadein}"


def test_dyneq_sidechain_par_chalta_hai(naap):
    """Chubhan sirf tab dabani hai jab wo sach me aaye - isliye key
    signal chahiye."""
    fc = dyneq.filter_banao(naap, DEFAULT)
    if fc is None:
        return
    assert "sidechaincompress" in fc


def test_asli_deesser_sirf_upar_ke_hisse_par_chalta_hai(naap):
    fc = deess.asli_filter(naap, DEFAULT)
    if fc is None:
        return
    assert "highpass" in fc and "sidechaincompress" in fc
    assert "amix=inputs=2" in fc


def test_halki_deessing_profile_se_aati_hai(naap):
    g = Graph()
    deess.halka(g, naap, Profile(deess_db=-2.0), DEFAULT)
    assert "equalizer" in g.build()
    khali = Graph()
    deess.halka(khali, naap, Profile(deess_db=0.0), DEFAULT)
    assert len(khali) == 0


def test_sthir_karna_sirf_upar_niche_jate_gaane_par(naap):
    g = Graph()
    stabilize.lagao(g, naap, Profile(needs_stabilize=False), DEFAULT)
    assert len(g) == 0

    purana = naap.loudness
    naap.loudness = Loudness(integrated=-20.0, true_peak=-2.0, lra=14.0)
    try:
        g2 = Graph()
        stabilize.lagao(g2, naap, Profile(needs_stabilize=True), DEFAULT)
        assert len(g2) >= 1
    finally:
        naap.loudness = purana


def test_sthir_karne_wala_compressor_se_pehle_aata_hai(naap, faisla):
    """Ulta karne par compressor ko upar-niche jaati awaaz milti hai aur
    wo baar-baar jhatke marta hai."""
    from beautifulaudio.chain import builder
    from dataclasses import replace

    p = replace(faisla, needs_stabilize=True, notes=[])
    fc, _ = builder.banao(naap, p)
    if "dynaudnorm" in fc and "acompressor" in fc:
        assert fc.index("dynaudnorm") < fc.index("acompressor")
