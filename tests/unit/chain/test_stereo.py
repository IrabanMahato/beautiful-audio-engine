# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Chaudai aur phase - chain/stereo.

Ek shart par hi chaudai badhai jati hai: mono me awaaz bachi rahe.

Wajah asli hai - bahut se log phone ke mono speaker par sunte hain. Jo
chaudai side wale hisse ko bahut badha deti hai, wo mono me gayab ho jati
hai, aur log kehte hain "bot ki awaaz dheemi aa rahi hai". Awaaz dheemi
nahi hoti, ja hi nahi rahi hoti.
"""

from __future__ import annotations

from beautifulaudio.chain import stereo
from beautifulaudio.ffmpeg.graph import Graph
from beautifulaudio.settings import DEFAULT
from beautifulaudio.types import StereoInfo


def naap_badlo(m, **kw):
    purana = m.stereo
    m.stereo = StereoInfo(**{**{"correlation": purana.correlation,
                               "width": purana.width,
                               "is_fake_stereo": purana.is_fake_stereo}, **kw})
    return purana


def test_sakri_stereo_par_chaudai_lagti_hai(naap):
    purana = naap_badlo(naap, correlation=0.95, width=0.05, is_fake_stereo=False)
    try:
        g = Graph()
        stereo.lagao(g, naap, DEFAULT)
        assert "stereotools" in g.build()
    finally:
        naap.stereo = purana


def test_nakli_stereo_par_chaudai_nahi_lagti(naap):
    purana = naap_badlo(naap, correlation=1.0, width=0.0, is_fake_stereo=True)
    try:
        g = Graph()
        stereo.lagao(g, naap, DEFAULT)
        assert "stereotools" not in g.build()
        assert any("nakli" in n for n in g.notes)
    finally:
        naap.stereo = purana


def test_ijazat_na_ho_to_kuch_nahi_lagta(naap):
    """Profile se aata hai - kamzor source par, ya baat par."""
    purana = naap_badlo(naap, correlation=0.95, width=0.05, is_fake_stereo=False)
    try:
        g = Graph()
        stereo.lagao(g, naap, DEFAULT, ijazat=False)
        assert len(g) == 0
    finally:
        naap.stereo = purana


def test_ulti_phase_par_side_dabaya_jata_hai(naap):
    """Chaudi lekin gayab se sankri lekin maujood behtar hai."""
    purana = naap_badlo(naap, correlation=-0.8, width=0.9, is_fake_stereo=False)
    try:
        g = Graph()
        stereo.phase_bachao(g, naap, DEFAULT)
        s = g.build()
        assert "stereotools" in s
        assert "slev=" in s
        assert g.notes
    finally:
        naap.stereo = purana


def test_theek_phase_par_kuch_nahi_hota(naap):
    purana = naap_badlo(naap, correlation=0.8, width=0.3, is_fake_stereo=False)
    try:
        g = Graph()
        stereo.phase_bachao(g, naap, DEFAULT)
        assert len(g) == 0
    finally:
        naap.stereo = purana
