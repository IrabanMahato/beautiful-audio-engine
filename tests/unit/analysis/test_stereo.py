# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Stereo asli hai ya naam ka - stereo.

Teen haalat pehchanni hoti hain, aur teeno ka ilaaj alag hai:

  nakli stereo   - dono channel bilkul ek jaise. Chaudai badhane ka koi
                   matlab nahi, kyunki badhane layak kuch hai hi nahi.
  asli stereo    - chaudai badhai ja sakti hai, sambhal kar.
  ulti phase     - dono channel ek dusre ko kaat rahe hain. Phone ke mono
                   speaker par aisi awaaz lagbhag gayab ho jati hai, aur
                   log kehte hain "bot ki awaaz dheemi aa rahi hai".
"""

from __future__ import annotations

import shutil

import numpy as np
import pytest

from beautifulaudio.analysis import stereo
from beautifulaudio.types import StereoInfo

ffmpeg_hai = shutil.which("ffmpeg") is not None
SR = 48000


def do_taraf(freq: float = 440.0, sec: float = 2.0):
    t = np.arange(int(SR * sec), dtype=np.float32) / SR
    return (np.sin(2 * np.pi * freq * t) * 0.3).astype(np.float32)


def test_bilkul_ek_jaise_channel_nakli_stereo_hain():
    x = do_taraf()
    st = stereo._se_naapo(x, x.copy())
    assert st.is_fake_stereo
    assert st.correlation > 0.99
    assert stereo.chaudai_kitni_badhani(st) <= 1.0


def test_ulti_phase_pakdi_jati_hai():
    """Ye sabse khatarnak haalat hai - mono me awaaz mar jati hai."""
    x = do_taraf()
    st = stereo._se_naapo(x, -x)
    assert st.correlation < -0.9
    assert stereo.kya_phase_kharab(st)


def test_alag_alag_awaaz_asli_stereo_hai():
    l = do_taraf(440.0)
    r = do_taraf(660.0)
    st = stereo._se_naapo(l, r)
    assert not st.is_fake_stereo
    assert not stereo.kya_phase_kharab(st)
    assert st.width > 0.1


def test_sakri_stereo_ko_chaudai_milti_hai():
    sakri = StereoInfo(correlation=0.95, width=0.05, is_fake_stereo=False)
    assert stereo.chaudai_kitni_badhani(sakri) > 1.0


def test_pehle_se_chaudi_ko_haath_nahi_lagate():
    chaudi = StereoInfo(correlation=0.3, width=0.8, is_fake_stereo=False)
    assert stereo.chaudai_kitni_badhani(chaudi) <= 1.0


def test_chaudai_ki_had_lagti_hai():
    """1.35 se zyada par awaaz khokhli lagne lagti hai aur mono me bass
    gayab hone lagta hai."""
    bahut_sakri = StereoInfo(correlation=0.999, width=0.001, is_fake_stereo=False)
    assert stereo.chaudai_kitni_badhani(bahut_sakri) <= 1.35


@pytest.mark.skipif(not ffmpeg_hai, reason="ffmpeg nahi mila")
async def test_asli_stereo_gaane_par(naap_stereo):
    assert not naap_stereo.stereo.is_fake_stereo
    assert naap_stereo.stereo.width > 0.02


@pytest.mark.skipif(not ffmpeg_hai, reason="ffmpeg nahi mila")
async def test_lagbhag_mono_gaane_par(naap):
    """Aam test gaana lagbhag mono hai - uski chaudai kam honi chahiye."""
    assert naap.stereo.width < 0.2
