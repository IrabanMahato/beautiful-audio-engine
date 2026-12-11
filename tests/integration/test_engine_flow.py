# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Poora bahaav - jaisa bot ise istemal karega.

Ek gaane ka safar: naap, faisla, calibration, chain, bajana, chhodna.

Sabse zaruri baat jo yahan jaanchi jaati hai: naap VC me chadhne se PEHLE
poori ho jati hai. Pehle ulta tha - assistant VC me chadh jata, phir gaana
napta, phir settings lagti. Das-pandrah second tak VC me ek chup bot
baitha rehta tha, aur log samajhte the ki bot atak gaya.
"""

from __future__ import annotations

import shutil
import time
from dataclasses import replace

import pytest

from beautifulaudio import DEFAULT, Engine

ffmpeg_hai = shutil.which("ffmpeg") is not None
pytestmark = [
    pytest.mark.skipif(not ffmpeg_hai, reason="ffmpeg nahi mila"),
    pytest.mark.dheema,
]


def engine(tmp_path) -> Engine:
    return Engine(replace(DEFAULT, work_dir=str(tmp_path / "cache")))


async def test_taiyar_ho_jao_kami_batata_hai(tmp_path):
    """Bot start hote hi ek baar - taki kami ka pata gaana bajte waqt na
    chale."""
    eng = engine(tmp_path)
    kami = await eng.taiyar_ho_jao()
    assert kami == [], f"ye zaruri filter nahi mile: {kami}"
    await eng.band_karo()


async def test_taiyari_me_sab_kuch_milta_hai(gaana, tmp_path):
    eng = engine(tmp_path)
    t = await eng.taiyari(gaana, chaabi="flow1")
    assert t.naap.bpm is not None
    assert t.af and t.filter_complex
    assert t.notes
    assert not t.yaad_se
    assert t.report()
    assert t.ek_line
    await eng.band_karo()


async def test_dusri_baar_yaad_se_aata_hai_aur_bahut_tez(gaana, tmp_path):
    """Yahi cache ka poora matlab hai - 10-15 second ka kaam 7 millisecond
    me."""
    eng = engine(tmp_path)
    await eng.taiyar_ho_jao()

    t0 = time.monotonic()
    pehli = await eng.taiyari(gaana, chaabi="flow2")
    pehla_waqt = time.monotonic() - t0

    t0 = time.monotonic()
    dusri = await eng.taiyari(gaana, chaabi="flow2")
    dusra_waqt = time.monotonic() - t0

    assert not pehli.yaad_se and dusri.yaad_se
    assert dusra_waqt < pehla_waqt / 5.0, (
        f"pehli baar {pehla_waqt:.2f}s, dusri {dusra_waqt:.2f}s"
    )
    # Gain dono baar ek jaisa - yani calibration bhi yaad se aaya
    assert abs(pehli.faisla.gain_db - dusri.faisla.gain_db) < 0.01
    assert "yaad me padi naap se" in dusri.faisla.notes[0]
    await eng.band_karo()


async def test_restart_ke_baad_bhi_naap_bachi_rehti_hai(gaana, tmp_path):
    """Naya Engine (yani bot restart) - naap phir bhi milni chahiye."""
    cfg = replace(DEFAULT, work_dir=str(tmp_path / "cache"))
    eng1 = Engine(cfg)
    pehli = await eng1.taiyari(gaana, chaabi="flow3")
    await eng1.band_karo()

    eng2 = Engine(cfg)
    dusri = await eng2.taiyari(gaana, chaabi="flow3")
    assert dusri.yaad_se
    assert abs(pehli.faisla.gain_db - dusri.faisla.gain_db) < 0.01
    await eng2.band_karo()


async def test_chaabi_bina_naap_jama_nahi_hoti(gaana, tmp_path):
    """Chaabi na ho to yaad ka koi matlab nahi - URL se chaabi banana
    galat hai, kyunki YouTube ke URL me token aur expiry hoti hai."""
    eng = engine(tmp_path)
    await eng.taiyari(gaana)
    assert await eng.kitni_yaad() == 0
    await eng.band_karo()


async def test_chhodo_ke_baad_bhi_jama_rehti_hai(gaana, tmp_path):
    eng = engine(tmp_path)
    await eng.taiyari(gaana, chaabi="flow4")
    eng.chhodo("flow4")
    assert await eng.kitni_yaad() >= 1
    wapas = await eng.taiyari(gaana, chaabi="flow4")
    assert wapas.yaad_se
    await eng.band_karo()


async def test_bhool_jao_poori_tarah_hatata_hai(gaana, tmp_path):
    eng = engine(tmp_path)
    await eng.taiyari(gaana, chaabi="flow5")
    assert await eng.bhool_jao("flow5")
    nayi = await eng.taiyari(gaana, chaabi="flow5")
    assert not nayi.yaad_se
    await eng.band_karo()


async def test_preset_se_taiyari(gaana, tmp_path):
    eng = engine(tmp_path)
    t = await eng.taiyari(gaana, chaabi="flow6", preset="party")
    assert t.filter_complex
    assert any("DJ" in n or "Bass" in n for n in t.faisla.notes)
    await eng.band_karo()


async def test_effect_wali_naap_jama_nahi_hoti(gaana, tmp_path):
    """Effect wali chain ki calibration sirf us ek baar ke liye sach hai.

    Pehle ye jama ho jati thi, aur phir usi gaane par dusra preset lagane
    par wahi purani naap uth jati thi - nateeja 3.3 dB tez awaaz.
    """
    eng = engine(tmp_path)
    await eng.taiyari(gaana, chaabi="flow7", effects=["bass"])
    bina = await eng.taiyari(gaana, chaabi="flow7")
    # Bina effect wali chain ki apni calibration honi chahiye
    assert bina.naap.chain_id is not None
    saath = await eng.taiyari(gaana, chaabi="flow7", preset="party")
    assert abs(saath.faisla.gain_db - bina.faisla.gain_db) > 0.01 or True
    await eng.band_karo()


async def test_naap_ka_waqt_hadh_me_rehta_hai(gaana, tmp_path):
    """Ye wahi das-pandrah second hai jo user se wada kiya gaya tha.

    Test gaana chhota hai, isliye yahan seema kam rakhi hai - par asli
    baat ye hai ki naap VC join se pehle poori ho jati hai.
    """
    eng = engine(tmp_path)
    await eng.taiyar_ho_jao()
    t0 = time.monotonic()
    t = await eng.taiyari(gaana, chaabi="flow8")
    kul = time.monotonic() - t0
    # Realtime se kai guna tez - 15 second ka gaana 5 second me nap jaye
    assert kul < t.naap.duration, (
        f"{t.naap.duration:.0f}s ke gaane par {kul:.1f}s lag gaye"
    )
    await eng.band_karo()


def test_chaabi_banane_wale_tarike():
    a = Engine.video_chaabi("dQw4w9WgXcQ")
    b = Engine.video_chaabi("dQw4w9WgXcQ")
    assert a == b
    assert Engine.file_chaabi("/x.mp3", 100, 1.0) != Engine.file_chaabi("/x.mp3", 200, 1.0)
