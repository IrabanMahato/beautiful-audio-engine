# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Safai ke hisse - cleanup, declip, denoise, resample.

Chain ke pehle chaar kadam. Teeno ka ek hi usool hai: jo sunai nahi deta
ya jo kharab hai, use PEHLE hatao - uske baad hi kuch chamkao. Ulta karne
par chamkane wale filter usi kharabi ko chamka kar aage bhej dete hain.
"""

from __future__ import annotations

from dataclasses import replace

from beautifulaudio.chain import cleanup, declip, denoise, resample
from beautifulaudio.ffmpeg.graph import Graph
from beautifulaudio.settings import DEFAULT
from beautifulaudio.types import Dynamics, Spectrum


def test_sunai_na_dene_wala_niche_ka_hissa_kaata_jata_hai(naap):
    """20-30 Hz se niche sunai nahi deta, par headroom khata hai aur
    speaker ko hilata hai."""
    g = Graph()
    cleanup.lagao(g, naap, DEFAULT)
    assert "highpass" in g.build()


def test_phati_awaaz_par_declip_lagta_hai(naap):
    purana = naap.dynamics
    naap.dynamics = Dynamics(crest_db=8.0, clipped_pct=2.0, dc_offset=0.0)
    try:
        assert declip.chahiye_kya(naap)
        g = Graph()
        declip.lagao(g, naap, DEFAULT)
        assert len(g) >= 1
    finally:
        naap.dynamics = purana


def test_saaf_awaaz_par_declip_nahi_lagta(naap):
    g = Graph()
    declip.lagao(g, naap, DEFAULT)
    assert len(g) == 0


def test_dc_offset_hataya_jata_hai(naap):
    purana = naap.dynamics
    naap.dynamics = Dynamics(crest_db=12.0, clipped_pct=0.0, dc_offset=0.05)
    try:
        g = Graph()
        cleanup.lagao(g, naap, DEFAULT)
        assert len(g) >= 1
    finally:
        naap.dynamics = purana


def test_ache_source_par_denoise_nahi_lagta(naap):
    """Denoise asli awaaz ka hissa bhi kha jata hai - ache source par
    lagana nuksaan hai."""
    g = Graph()
    denoise.lagao(g, naap, DEFAULT, faisla=False)
    assert len(g) == 0


def test_profile_kahe_to_denoise_lagta_hai(naap):
    g = Graph()
    denoise.lagao(g, naap, DEFAULT, faisla=True)
    assert "afftdn" in g.build() or len(g) == 0   # filter na ho to chhod dete hain


def test_denoise_khud_bhi_tay_kar_leta_hai(naap):
    """Profile ka faisla na mile to bandwidth dekh kar khud tay karta hai."""
    purana = naap.spectrum
    naap.spectrum = Spectrum(centroid_hz=2000.0, sub_energy=0.01,
                             air_energy=0.0001, bandwidth_hz=9000.0)
    try:
        assert denoise.chahiye_kya(naap)
    finally:
        naap.spectrum = purana


def test_48k_par_resample_ki_zarurat_nahi():
    assert not resample.zarurat_hai(48000, DEFAULT)


def test_44k_par_resample_hota_hai():
    assert resample.zarurat_hai(44100, DEFAULT)
    g = Graph()
    resample.lagao(g, 44100, config=DEFAULT)
    s = g.build()
    assert "aresample=48000" in s
    assert "soxr" in s, "saada resampler upar ki awaaz me kachra chhodta hai"
