# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Galtiyan - sabki ek hi jad honi chahiye.

Wajah saaf hai: bot me engine ko bulane wali jagah ek try/except me
BeautifulAudioError pakad kar kaam chala sakti hai. Agar koi galti is jad
se bahar nikal gayi, to wo bot ko gira degi - aur wahi sabse bura nateeja
hai, kyunki tab poora bot band ho jata hai, sirf ek gaana nahi.
"""

from __future__ import annotations

import inspect

import pytest

from beautifulaudio import errors


def test_sab_ek_jad_se():
    for naam, cls in vars(errors).items():
        if inspect.isclass(cls) and issubclass(cls, Exception) and naam != "Exception":
            assert issubclass(cls, errors.BeautifulAudioError), naam


def test_timeout_bhi_analysis_ki_galti_hai():
    """AnalysisTimeout ko AnalysisFailed pakad lena chahiye.

    Bulane wala aksar sirf AnalysisFailed pakadta hai - timeout bhi usme
    aana chahiye, warna wo chhoot jata hai.
    """
    assert issubclass(errors.AnalysisTimeout, errors.AnalysisFailed)


def test_filter_missing_naam_yaad_rakhta_hai():
    e = errors.FilterMissing("asubboost")
    assert e.name == "asubboost"
    assert "asubboost" in str(e)


def test_galat_setting_pakdi_jati_hai():
    with pytest.raises(errors.BeautifulAudioError):
        raise errors.GalatSetting("test")
