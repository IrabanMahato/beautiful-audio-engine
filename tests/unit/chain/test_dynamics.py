# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Glue compressor - chain/dynamics.

Narmi ka aadha kaam yahan hota hai. Do number sabse zyada mayne rakhte
hain:

  attack 28 ms - itna dheema ki gaane ki "chot" (transient) bachi rahe.
  Tez attack har kick aur snare ka sira kaat deta hai, aur awaaz "chapti"
  lagne lagti hai.

  knee 6 - gol mod. Achanak shuru hone wala compressor "pump" karta hai,
  jo saaf sunai deta hai.
"""

from __future__ import annotations

import re

from beautifulaudio.chain import dynamics
from beautifulaudio.ffmpeg.graph import Graph
from beautifulaudio.settings import DEFAULT
from beautifulaudio.types import Dynamics, Profile


def ratio(s: str) -> float:
    m = re.search(r"acompressor=.*?ratio=(\d+\.?\d*)", s)
    return float(m.group(1)) if m else 0.0


def test_compressor_lagta_hai(naap):
    g = Graph()
    dynamics.glue(g, naap, Profile(), DEFAULT)
    assert "acompressor" in g.build()


def test_attack_dheema_hai(naap):
    g = Graph()
    dynamics.glue(g, naap, Profile(), DEFAULT)
    m = re.search(r"attack=(\d+\.?\d*)", g.build())
    assert float(m.group(1)) >= 20.0, "tez attack chot ko kuchal deta hai"


def test_knee_gol_hai(naap):
    g = Graph()
    dynamics.glue(g, naap, Profile(), DEFAULT)
    assert "knee=" in g.build()


def test_dono_channel_ek_saath_dabte_hain(naap):
    """link=average ke bina stereo ghoomne lagta hai - ek taraf dabti hai
    aur dusri nahi."""
    g = Graph()
    dynamics.glue(g, naap, Profile(), DEFAULT)
    assert "link=average" in g.build()


def test_peak_ki_jagah_rms_par_chalta_hai(naap):
    """Peak par chalane se har transient par jhatka lagta hai."""
    g = Graph()
    dynamics.glue(g, naap, Profile(), DEFAULT)
    assert "detection=rms" in g.build()


def test_pehle_se_kuchle_gaane_par_compressor_halka(naap):
    purana = naap.dynamics
    naap.dynamics = Dynamics(crest_db=6.0, clipped_pct=0.0, dc_offset=0.0)
    try:
        g = Graph()
        dynamics.glue(g, naap, Profile(), DEFAULT)
        assert ratio(g.build()) < 2.0
    finally:
        naap.dynamics = purana


def test_kamzor_source_par_compressor_halka(naap):
    """Compressor dheeme hisson ko upar uthata hai - aur kamzor source ke
    dheeme hisson me asli awaaz kam, shor zyada hota hai."""
    poora = Graph()
    dynamics.glue(poora, naap, Profile(compress_guna=1.0, quality=100.0), DEFAULT)
    kam = Graph()
    dynamics.glue(kam, naap, Profile(compress_guna=0.5, quality=40.0), DEFAULT)
    assert ratio(kam.build()) < ratio(poora.build())
    assert any("darja" in n for n in kam.notes)
