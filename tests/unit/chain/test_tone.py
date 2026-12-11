# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Sudhaar EQ - tone. Yahi "soft" wali baat ka asli ghar hai.

Ek niyam poore engine me sabse zyada mayne rakhta hai: 2-5 kHz ko KABHI
NAHI badhana. Yahi wo ilaka hai jahan kaan sabse zyada chubhan mehsoos
karta hai, aur zyadatar bot gaane ko "tez" karne ke chakkar me yahi
chadha dete hain.

Khulapan upar se aata hai (11 kHz ki "hawa"), chubhan ke ilake se nahi.
"""

from __future__ import annotations

import re

from beautifulaudio.chain import tone
from beautifulaudio.ffmpeg.graph import Graph
from beautifulaudio.settings import DEFAULT
from beautifulaudio.types import Profile


def eq_list(s: str) -> list[tuple[float, float]]:
    """(frequency, gain) ki list."""
    out = []
    for m in re.finditer(r"equalizer=f=(\d+\.?\d*):t=q:w=[\d.]+:g=(-?\d+\.?\d*)", s):
        out.append((float(m.group(1)), float(m.group(2))))
    return out


def test_chubhan_ka_ilaka_kabhi_nahi_badhta(naap):
    g = Graph()
    tone.lagao(g, naap, Profile(air_db=2.0), DEFAULT)
    for f, gain in eq_list(g.build()):
        if 2000.0 <= f <= 5000.0:
            assert gain <= 0.0, f"{f} Hz par +{gain} dB - yahi chubhan hai"


def test_hawa_upar_se_aati_hai(naap):
    g = Graph()
    tone.lagao(g, naap, Profile(air_db=1.5), DEFAULT)
    badhe = [(f, gain) for f, gain in eq_list(g.build()) if gain > 0]
    assert badhe, "hawa lagni chahiye thi"
    for f, _gain in badhe:
        assert f >= 8000.0, f"khulapan {f} Hz se laya ja raha hai - ye chubhan hai"


def test_gandlahat_ghatai_jati_hai(naap):
    """250-300 Hz ka ilaka - yahan zyada urja awaaz ko gadhla banati hai."""
    g = Graph()
    tone.lagao(g, naap, Profile(), DEFAULT)
    kate = [(f, gain) for f, gain in eq_list(g.build()) if gain < 0]
    assert any(200.0 <= f <= 400.0 for f, _ in kate)


def test_opus_ke_upar_ka_hissa_kaata_jata_hai(naap):
    """Opus 15-16 kHz se upar lagbhag kuch nahi bhejta - wahan bits
    kharch karna bekaar hai."""
    g = Graph()
    tone.lagao(g, naap, Profile(), DEFAULT)
    assert "lowpass" in g.build()


def test_air_shunya_par_hawa_nahi_lagti(naap):
    g = Graph()
    tone.lagao(g, naap, Profile(air_db=0.0), DEFAULT)
    assert not [1 for _f, gain in eq_list(g.build()) if gain > 0]
