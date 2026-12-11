# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Insaan ke padhne layak report - report/summary.

Purane engine me sabse badi dikkat ye nahi thi ki wo kuch galat karta tha.
Dikkat ye thi ki jab kuch galat lagta tha, pata karne ka koi rasta nahi
tha. Koi kehta "bass kam hai" - aur jawab me sirf andaza hota tha.
"""

from __future__ import annotations

from beautifulaudio.report import summary
from beautifulaudio.types import Loudness, Profile

from tests.madad import naap_banao


def test_chhoti_report_do_line_ki_hoti_hai():
    s = summary.chhota(naap_banao(), Profile(gain_db=3.0))
    assert s.count("\n") <= 1


def test_chhoti_report_me_kaam_likha_hota_hai():
    s = summary.chhota(naap_banao(), Profile(gain_db=3.0, kick_db=2.0))
    assert "+3.0 dB" in s
    assert "sub" in s


def test_kuch_na_badla_ho_to_wo_bhi_likha_jata_hai():
    s = summary.chhota(naap_banao(), Profile())
    assert "zarurat nahi" in s


def test_poori_report_me_naap_aur_faisle_dono():
    s = summary.poora(naap_banao(), Profile(gain_db=3.0, notes=["kuch kiya"]))
    assert "NAAP" in s
    assert "KYA KIYA" in s
    assert "kuch kiya" in s


def test_poori_report_me_nishana_bhi_dikhta_hai():
    """Sirf "ye -16.2 LUFS hai" se kuch pata nahi chalta - nishana saath
    dikhna chahiye."""
    s = summary.poora(naap_banao())
    assert "nishana" in s
    assert "chhat" in s


def test_sur_ke_saath_camelot_bhi_dikhta_hai():
    s = summary.poora(naap_banao(key="A minor"))
    assert "A minor" in s
    assert "8A" in s


def test_upar_niche_jate_gaane_par_nishaan_lagta_hai():
    s = summary.poora(naap_banao(
        loudness=Loudness(integrated=-18.0, true_peak=-2.0, lra=14.0)))
    assert "sthir karna padega" in s


def test_faisla_na_ho_to_sirf_naap_aati_hai():
    s = summary.poora(naap_banao())
    assert "KYA KIYA" not in s


def test_markdown_monospace_block_me_aata_hai():
    """Telegram markdown me table nahi chalti - monospace me jagah ginti
    hai aur sab sidha dikhta hai."""
    s = summary.markdown(naap_banao())
    assert s.startswith("```")
    assert s.endswith("```")


def test_sab_theek_ho_to_jhande_ki_line_khali_rehti_hai():
    """Yahi iska faida hai - log me sirf wahi gaane dikhte hain jin par
    kuch tha."""
    assert summary.jhande_line(naap_banao()) == ""


def test_dikkat_hone_par_jhande_ki_line_bharti_hai():
    line = summary.jhande_line(naap_banao(
        loudness=Loudness(integrated=-30.0, true_peak=-10.0, lra=14.0)))
    assert "dheema" in line
    assert "upar-niche" in line
