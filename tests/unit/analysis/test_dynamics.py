# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Gaana saans le raha hai ya kuchla hua - dynamics.

Crest sabse kaam ka number hai: choti aur ausat ka antar. Kam crest wala
gaana pehle se kuchla hua hai (loudness war wala mastering), aur use aur
kuchlna sirf nuksaan karta hai.
"""

from __future__ import annotations

import shutil

import numpy as np
import pytest

from beautifulaudio.analysis import dynamics
from beautifulaudio.types import Dynamics

ffmpeg_hai = shutil.which("ffmpeg") is not None


def test_sine_ka_crest_teen_dB_ke_paas_hota_hai():
    """Ye kitaabi sach hai: sine wave ka crest factor sqrt(2) = 3.01 dB.

    Isse hamari ginti ki jaanch ho jati hai - agar yahan 3 ke paas nahi
    aaya, to hisaab hi galat hai.
    """
    t = np.arange(48000 * 2, dtype=np.float32) / 48000.0
    x = (np.sin(2 * np.pi * 440.0 * t) * 0.5).astype(np.float32)
    d = dynamics._se_naapo(x)
    assert 2.5 < d.crest_db < 3.6


def test_shor_ka_crest_sine_se_zyada_hota_hai():
    rng = np.random.default_rng(1)
    x = rng.normal(0, 0.1, 48000 * 2).astype(np.float32)
    d = dynamics._se_naapo(x)
    assert d.crest_db > 7.0


def test_phati_hui_awaaz_pakdi_jati_hai():
    t = np.arange(48000, dtype=np.float32) / 48000.0
    x = np.clip(np.sin(2 * np.pi * 220.0 * t) * 3.0, -1.0, 1.0).astype(np.float32)
    d = dynamics._se_naapo(x)
    assert d.clipped_pct > 5.0
    assert dynamics.kya_declip_chahiye(d)


def test_saaf_awaaz_par_declip_nahi_lagta():
    t = np.arange(48000, dtype=np.float32) / 48000.0
    x = (np.sin(2 * np.pi * 220.0 * t) * 0.4).astype(np.float32)
    d = dynamics._se_naapo(x)
    assert d.clipped_pct < 0.01
    assert not dynamics.kya_declip_chahiye(d)


def test_dc_offset_pakda_jata_hai():
    """DC offset headroom khata hai aur ghatiya recording ki nishaani hai."""
    t = np.arange(48000, dtype=np.float32) / 48000.0
    x = (np.sin(2 * np.pi * 220.0 * t) * 0.3 + 0.08).astype(np.float32)
    d = dynamics._se_naapo(x)
    assert d.dc_offset > 0.05
    assert dynamics.kya_dc_hatana(d)


def test_bina_dc_wali_awaaz_par_kuch_nahi():
    t = np.arange(48000, dtype=np.float32) / 48000.0
    x = (np.sin(2 * np.pi * 220.0 * t) * 0.3).astype(np.float32)
    d = dynamics._se_naapo(x)
    assert abs(d.dc_offset) < 0.001
    assert not dynamics.kya_dc_hatana(d)


@pytest.mark.skipif(not ffmpeg_hai, reason="ffmpeg nahi mila")
async def test_asli_gaane_par_naap_samajh_me_aane_wali_hai(gaana):
    d = await dynamics.naapo(gaana, timeout=30.0)
    assert 5.0 < d.crest_db < 30.0
    assert d.clipped_pct < 1.0
