# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Poori maala jodne wala - builder. Engine ka dil.

Do baatein khaas jaanchi jaati hain:

  KRAM: ek hi filter alag jagah rakhne se nateeja poori tarah badal jata
  hai. Declip sabse pehle hona chahiye (fati awaaz par EQ lagana matlab
  fatan ko chamka kar aage bhejna), sthir karna compressor se PEHLE
  (ulta karne par compressor jhatke marta hai), aur exciter sabse aakhir
  me (pehle lagane par compressor use daba deta hai).

  SEEDHI MAALA: py-tgcalls ke MediaStream me filter_complex nahi diya ja
  sakta - sirf '-af' chalta hai, aur '-af' me label nahi chalte. Yahan ek
  asli keeda tha: seedhi maala me '[bae0];[bae0]...' aa jate the aur
  ffmpeg use seedha thukra deta tha.
"""

from __future__ import annotations

import shutil

import pytest

from beautifulaudio.chain import builder

ffmpeg_hai = shutil.which("ffmpeg") is not None


def kram(s: str, a: str, b: str) -> bool:
    """a, b se pehle aata hai?"""
    return s.index(a) < s.index(b)


def test_poora_graph_input_se_output_tak_jata_hai(naap, faisla):
    fc, notes = builder.banao(naap, faisla)
    assert fc.startswith("[0:a]")
    assert fc.endswith("[out]")
    assert notes


def test_seedhi_maala_me_koi_label_nahi(naap, faisla):
    """Yahi wo keeda tha. '-af' label nahi leta."""
    af, _notes = builder.seedhi_maala(naap, faisla)
    assert "[" not in af and "]" not in af
    assert ";" not in af


def test_seedhi_maala_me_baantne_wale_hisse_nahi_aate(naap, faisla):
    af, notes = builder.seedhi_maala(naap, faisla)
    assert "asplit" not in af
    assert "amix" not in af
    assert any("chhod" in n for n in notes)


def test_dono_raaste_me_mastering_rehti_hai(naap, faisla):
    """Streaming me kuch hisse chhoot jate hain, par mastering nahi -
    warna wahi purani shikayat wapas aati hai ki stream par awaaz acchi
    nahi lagti."""
    af, _ = builder.seedhi_maala(naap, faisla)
    assert "alimiter" in af
    assert "acompressor" in af
    assert "aformat" in af


def test_declip_sabse_pehle_aata_hai(naap, faisla):
    from beautifulaudio.types import Dynamics

    naap2 = naap
    purana = naap2.dynamics
    naap2.dynamics = Dynamics(crest_db=8.0, clipped_pct=2.0, dc_offset=0.0)
    try:
        p = __import__("beautifulaudio.analysis.profile", fromlist=["x"]).faisla(naap2)
        fc, _ = builder.banao(naap2, p)
        if "adeclip" in fc and "acompressor" in fc:
            assert kram(fc, "adeclip", "acompressor")
    finally:
        naap2.dynamics = purana


def test_exciter_compressor_ke_baad_aata_hai(naap, faisla):
    fc, _ = builder.banao(naap, faisla)
    if "aexciter" in fc:
        assert kram(fc, "acompressor", "aexciter")


def test_limiter_sabse_aakhir_me(naap, faisla):
    fc, _ = builder.banao(naap, faisla)
    baad_me = fc[fc.index("alimiter"):]
    # Limiter ke baad sirf resample, fade aur format bache
    for f in ("acompressor", "aexciter", "equalizer", "stereotools"):
        assert f not in baad_me, f"{f} limiter ke BAAD laga hai"


def test_gain_limiter_se_pehle_lagta_hai(naap, faisla):
    """Ulta karne par gain limiter ke kaam ko bekaar kar deta hai."""
    fc, _ = builder.banao(naap, faisla)
    if "volume=" in fc:
        assert kram(fc, "volume=", "alimiter")


def test_mono_low_band_karne_par_pan_nahi_aata(naap, faisla):
    fc, _ = builder.banao(naap, faisla, mono_low=False)
    assert "c0=0.5*c0" not in fc


def test_advanced_band_karne_par_mehnge_hisse_nahi_aate(naap, faisla):
    sasta, _ = builder.banao(naap, faisla, advanced=False)
    mehnga, _ = builder.banao(naap, faisla, advanced=True)
    assert len(sasta) < len(mehnga)
    assert "sidechaincompress" not in sasta


def test_user_ke_effect_limiter_se_pehle_lagte_hain(naap, faisla):
    """User ka effect chhat ke andar rehna chahiye - warna 8D ya bass
    lagane par awaaz phat jati hai."""
    fc, _ = builder.banao(naap, faisla, extra=["volume=6dB"])
    assert "volume=6dB" in fc
    assert kram(fc, "volume=6dB", "alimiter")


def test_paas_paas_wale_seedhe_hisse_ek_me_mil_jate_hain(naap, faisla):
    """Bekar ke label graph ko padhne me mushkil banate hain, aur seedhi
    maala ko todte hain."""
    fc, _ = builder.banao(naap, faisla, mono_low=False, advanced=False)
    assert fc.count("[bae") == 0, "bina zarurat label bane hain"


@pytest.mark.skipif(not ffmpeg_hai, reason="ffmpeg nahi mila")
def test_poora_graph_ffmpeg_me_chalta_hai(naap, faisla, gaana, ghar, chalao):
    fc, _ = builder.banao(naap, faisla)
    out = str(ghar / "chain_fc.wav")
    assert chalao(gaana, out, fc=fc)


@pytest.mark.skipif(not ffmpeg_hai, reason="ffmpeg nahi mila")
def test_seedhi_maala_ffmpeg_me_chalti_hai(naap, faisla, gaana, ghar, chalao):
    af, _ = builder.seedhi_maala(naap, faisla)
    out = str(ghar / "chain_af.wav")
    assert chalao(gaana, out, af=af)
