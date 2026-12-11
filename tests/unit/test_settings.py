# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Setting ke number - aur unke beech ke rishte.

Har number apni jagah theek ho sakta hai aur phir bhi do number milkar
galat ho sakte hain. Jaise: target LUFS true peak se upar ho jaye, ya
limiter ki chhat codec headroom ke baad shunya se upar nikal jaye. Yahan
wahi rishte jaanche jate hain.
"""

from __future__ import annotations

from dataclasses import replace

from beautifulaudio import settings
from beautifulaudio.settings import DEFAULT


def test_default_poora_hai():
    assert DEFAULT.targets and DEFAULT.analysis and DEFAULT.softness
    assert DEFAULT.bass and DEFAULT.karaoke


def test_mongo_uri_library_me_likha_nahi_hai():
    """Ye jaanch suraksha ki hai, suvidha ki nahi.

    Library me kabhi koi asli URI nahi hona chahiye. Bulane wala apne
    config se deta hai.
    """
    assert DEFAULT.mongo_uri is None


def test_awaaz_ka_nishana_chhat_se_niche_hai():
    t = DEFAULT.targets
    assert t.integrated_lufs < t.true_peak_dbtp


def test_codec_headroom_chhat_ko_shunya_se_niche_rakhta_hai():
    t = DEFAULT.targets
    chhat = t.true_peak_dbtp - t.codec_headroom_db
    assert chhat < 0.0
    assert chhat >= -6.0, "itni niche chhat par awaaz bekaar dheemi ho jayegi"


def test_narmi_wale_number_teekhe_nahi_hain():
    """Softness ka poora matlab yahi hai - 2-5 kHz ko kabhi badhana nahi.

    Zyadatar bot gaane ko "tez" karne ke chakkar me yahi ilaka chadha dete
    hain, aur wahi chubhan paida karta hai.
    """
    s = DEFAULT.softness
    assert s.harsh_cut_db <= 0.0, "chubhan ka ilaka badhaya ja raha hai"
    assert s.comp_attack_ms >= 20.0, "tez attack transient ko kuchal deta hai"
    assert s.air_hz >= 8000.0, "hawa 8 kHz se niche badhana chubhan hai"


def test_setting_badalna_default_ko_nahi_chhuta():
    naya = replace(DEFAULT, mongo_uri="mongodb://koi")
    assert naya.mongo_uri == "mongodb://koi"
    assert DEFAULT.mongo_uri is None


def test_analysis_ka_timeout_waqt_ki_had_rakhta_hai():
    """Gaana der se bajna bura hai, bilkul na bajna usse bahut zyada bura.

    Isliye naap par ek saaf had honi chahiye.
    """
    assert 5.0 <= DEFAULT.analysis.timeout_s <= 60.0
    assert DEFAULT.analysis.sample_rate == 48000, "Telegram 48k par chalta hai"
