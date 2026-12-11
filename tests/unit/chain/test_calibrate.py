# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Chain apni hi awaaz kitni badal deti hai - calibrate.

Yahi wo kadam hai jo -17.3 ko -16.0 banata hai, aur yahan do asli keede
pakde ja chuke hain:

  1. Do raaste, do naap. Streaming wali seedhi maala ('-af') me wo hisse
     nahi chalte jo awaaz baantte hain. Ek hi naap dono par lagane se
     streaming 1.5 dB dheemi reh jati thi - yani wahi purani shikayat, ki
     download kar ke bajane par awaaz acchi aati thi aur seedha stream
     karne par nahi.

  2. Chain ki pehchan. Jama naap us chain ki hoti hai jo us waqt chal rahi
     thi. Effect lagane par, ya limiter ki chhat badalne par, wo naap
     jhoothi ho jati hai. Ek baar aisa hua tha: 'nightcore + bass' ki naap
     jama hui aur usi gaane par 'Party' preset chalane par wahi purani
     naap uth gayi - nateeja -12.7 LUFS, poore 3.3 dB tez.
"""

from __future__ import annotations

import shutil
from dataclasses import replace

import pytest

from beautifulaudio.chain import calibrate
from beautifulaudio.settings import DEFAULT

ffmpeg_hai = shutil.which("ffmpeg") is not None


def test_pehchan_chain_ke_text_par_banti_hai(naap, faisla):
    _fc, a = calibrate.chain_pehchan(naap, faisla)
    _fc, b = calibrate.chain_pehchan(naap, faisla)
    assert a == b
    assert len(a) == 12


def test_dono_raaston_ki_pehchan_alag_hai(naap, faisla):
    _fc, fc_id = calibrate.chain_pehchan(naap, faisla, seedha=False)
    _af, af_id = calibrate.chain_pehchan(naap, faisla, seedha=True)
    assert fc_id != af_id


def test_chhat_badalne_par_pehchan_badal_jati_hai(naap, faisla):
    """Ek baar limiter ki chhat ek dB niche ki thi aur jama hui purani
    calibration waisi hi padi rah gayi thi."""
    _fc, pehle = calibrate.chain_pehchan(naap, faisla)
    cfg = replace(DEFAULT, targets=replace(DEFAULT.targets, codec_headroom_db=3.0))
    _fc, baad = calibrate.chain_pehchan(naap, faisla, config=cfg)
    assert pehle != baad


def test_effect_lagne_par_pehchan_badal_jati_hai(naap, faisla):
    _fc, bina = calibrate.chain_pehchan(naap, faisla)
    _fc, saath = calibrate.chain_pehchan(naap, faisla, extra=["volume=6dB"])
    assert bina != saath


def test_gain_ka_hisaab_bina_ffmpeg_hota_hai(faisla):
    """Naap haath me ho to hisaab me ffmpeg nahi chalna chahiye."""
    p = calibrate.gain_se_hisaab(replace(faisla, notes=[]), -28.0, -12.0)
    assert abs(p.gain_db - 12.0) < 0.2
    assert p.notes


def test_limiter_se_zyada_kaam_nahi_karwate(faisla):
    """Behad gain dene par limiter ko itna dabana padta hai ki awaaz dab
    jati hai - aur hamari narmi wali baat wahin tootti hai."""
    p = calibrate.gain_se_hisaab(replace(faisla, notes=[]), -40.0, -2.0)
    chhat = DEFAULT.targets.true_peak_dbtp - DEFAULT.targets.codec_headroom_db
    limiter_ka_kaam = (-2.0 + p.gain_db) - chhat
    assert limiter_ka_kaam <= 6.5


def test_gain_ki_had_lagti_hai(faisla):
    p = calibrate.gain_se_hisaab(replace(faisla, notes=[]), -80.0, -70.0)
    assert p.gain_db <= DEFAULT.targets.max_gain_db


@pytest.mark.skipif(not ffmpeg_hai, reason="ffmpeg nahi mila")
async def test_calibration_ke_baad_naap_jama_hoti_hai(gaana, naap, faisla):
    m = replace(naap, chain_lufs=None, chain_peak=None, chain_id=None)
    p = await calibrate.gain_theek_karo(gaana, m, replace(faisla, notes=[]))
    assert m.chain_lufs is not None
    assert m.chain_id is not None
    assert "naap kar" in p.notes[0]


@pytest.mark.skipif(not ffmpeg_hai, reason="ffmpeg nahi mila")
async def test_jama_naap_se_dobara_ffmpeg_nahi_chalta(gaana, naap, faisla, monkeypatch):
    m = replace(naap, chain_lufs=None, chain_peak=None, chain_id=None)
    await calibrate.gain_theek_karo(gaana, m, replace(faisla, notes=[]))

    async def mat_chalao(*a, **kw):
        raise AssertionError("jama naap hone par bhi ffmpeg chala")

    monkeypatch.setattr(calibrate, "naapo_chain_ka_asar", mat_chalao)
    p = await calibrate.gain_theek_karo(gaana, m, replace(faisla, notes=[]))
    assert "yaad me padi" in p.notes[0]


@pytest.mark.skipif(not ffmpeg_hai, reason="ffmpeg nahi mila")
async def test_effect_wali_chain_ki_naap_jama_nahi_hoti(gaana, naap, faisla):
    """Wo sirf us ek baar ke liye sach hoti hai."""
    m = replace(naap, chain_lufs=None, chain_peak=None, chain_id=None)
    await calibrate.gain_theek_karo(
        gaana, m, replace(faisla, notes=[]), extra=["volume=6dB"], jama=False
    )
    assert m.chain_lufs is None


@pytest.mark.skipif(not ffmpeg_hai, reason="ffmpeg nahi mila")
async def test_dono_raaston_ki_naap_alag_jama_hoti_hai(gaana, naap, faisla):
    m = replace(naap, chain_lufs=None, chain_peak=None, chain_id=None,
                seedha_lufs=None, seedha_peak=None, seedha_id=None)
    await calibrate.gain_theek_karo(gaana, m, replace(faisla, notes=[]), seedha=False)
    await calibrate.gain_theek_karo(gaana, m, replace(faisla, notes=[]), seedha=True)
    assert m.chain_lufs is not None and m.seedha_lufs is not None
    assert m.chain_id != m.seedha_id
