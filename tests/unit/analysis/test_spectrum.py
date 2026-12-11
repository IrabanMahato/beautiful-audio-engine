# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Gaana bhaari hai ya chamakdaar - spectrum.

Yahi naap "adaptive sub-kick" chalati hai, aur wahi is engine ki ek asli
alag baat hai: jiske paas pehle se bharpoor bass hai use aur bass dena
usse gadhla kar deta hai, aur jiske paas nahi hai use poora chahiye.

Bandwidth bhi yahin nikalti hai - aur usi par ye faisla tika hai ki upar
"hawa" badhani hai ya nahi. 11 kHz par kate hue source par hawa badhane
ka matlab sirf shor uthana hai.
"""

from __future__ import annotations

import shutil

import numpy as np
import pytest

from beautifulaudio.analysis import spectrum
from beautifulaudio.settings import DEFAULT
from beautifulaudio.types import Spectrum

ffmpeg_hai = shutil.which("ffmpeg") is not None
SR = 48000


def tone(freq: float, sec: float = 2.0, amp: float = 0.3) -> np.ndarray:
    t = np.arange(int(SR * sec), dtype=np.float32) / SR
    return (np.sin(2 * np.pi * freq * t) * amp).astype(np.float32)


def test_bhaari_awaaz_ka_centroid_niche_aata_hai():
    niche = spectrum._se_naapo(tone(80.0), SR)
    upar = spectrum._se_naapo(tone(6000.0), SR)
    assert niche.centroid_hz < upar.centroid_hz
    assert niche.centroid_hz < 500.0


def test_sub_wali_awaaz_me_sub_energy_zyada():
    sub = spectrum._se_naapo(tone(40.0), SR)
    bina = spectrum._se_naapo(tone(2000.0), SR)
    assert sub.sub_energy > 0.3
    assert bina.sub_energy < 0.01


def test_bandwidth_kate_hue_source_ko_pakadti_hai():
    rng = np.random.default_rng(2)
    bhara = rng.normal(0, 0.1, SR * 2).astype(np.float32)
    kata = np.convolve(bhara, np.ones(40, dtype=np.float32) / 40.0,
                       mode="same").astype(np.float32)
    a = spectrum._se_naapo(bhara, SR)
    b = spectrum._se_naapo(kata, SR)
    assert b.bandwidth_hz < a.bandwidth_hz


def sp(sub: float, air: float = 0.001, bw: float = 20000.0) -> Spectrum:
    return Spectrum(centroid_hz=2000.0, sub_energy=sub, air_energy=air,
                    bandwidth_hz=bw)


def test_bharpoor_bass_par_kick_nahi_lagta():
    """Yahi "adaptive" ka matlab hai. Purane engine me kick har gaane par
    ek jaisa lagta tha, aur bass wale gaane gadhle ho jate the."""
    assert spectrum.kick_kitna(sp(sub=0.05), DEFAULT) == 0.0


def test_bina_bass_wale_gaane_ko_poora_kick():
    assert spectrum.kick_kitna(sp(sub=0.001), DEFAULT) == DEFAULT.bass.kick_max_db


def test_beech_wale_gaane_ko_beech_ka_kick():
    bich = spectrum.kick_kitna(sp(sub=0.012), DEFAULT)
    assert 0.0 < bich < DEFAULT.bass.kick_max_db


def test_kate_hue_source_par_hawa_nahi_badhti():
    """Source 11 kHz par kat gaya hai - uske upar chamkane ke liye kuch
    hai hi nahi, sirf shor uthega."""
    assert spectrum.air_kitna(sp(sub=0.01, air=0.0001, bw=11000.0), DEFAULT) == 0.0


def test_band_gaane_par_hawa_badhti_hai():
    assert spectrum.air_kitna(sp(sub=0.01, air=0.0001, bw=20000.0), DEFAULT) > 0.0


def test_pehle_se_chamakdaar_par_hawa_nahi_badhti():
    assert spectrum.air_kitna(sp(sub=0.01, air=0.01, bw=20000.0), DEFAULT) == 0.0


@pytest.mark.skipif(not ffmpeg_hai, reason="ffmpeg nahi mila")
async def test_asli_gaane_par_naap_samajh_me_aane_wali_hai(gaana):
    s = await spectrum.naapo(gaana, timeout=30.0)
    assert 100.0 < s.centroid_hz < 20000.0
    assert 0.0 <= s.sub_energy <= 1.0
    assert s.bandwidth_hz > 10000.0
