# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Naap ko number ke roop me - report/metrics.

Yahan koi faisla nahi hota, koi raay nahi hoti. Jo napa gaya, wahi saaf
dict me rakha jata hai. Raay summary.py ka kaam hai.
"""

from __future__ import annotations

import json

from beautifulaudio.report import metrics
from beautifulaudio.types import Dynamics, Loudness, Profile

from tests.madad import naap_banao


def test_naap_dict_chapta_hota_hai():
    """Chapta dhaancha JSON, log aur table - teeno jagah aasan padta hai."""
    d = metrics.naap_dict(naap_banao())
    assert all(not isinstance(v, dict) for v in d.values())


def test_naap_dict_json_ban_jata_hai():
    json.dumps(metrics.naap_dict(naap_banao()))


def test_naap_dict_me_zaruri_number_hain():
    d = metrics.naap_dict(naap_banao())
    for k in ("lufs", "true_peak_dbtp", "lra", "crest_db", "bpm", "key",
              "quality", "bandwidth_hz", "schema"):
        assert k in d


def test_faisla_dict_me_faisle_hote_hain():
    d = metrics.faisla_dict(Profile(gain_db=3.0, quality=80.0))
    assert d["gain_db"] == 3.0
    assert d["quality"] == 80.0


def test_jhande_haan_na_me_jawab_dete_hain():
    j = metrics.jhande(naap_banao())
    assert all(isinstance(v, bool) for v in j.values())


def test_dheema_gaana_jhande_me_dikhta_hai():
    j = metrics.jhande(naap_banao(
        loudness=Loudness(integrated=-30.0, true_peak=-10.0, lra=5.0)))
    assert j["dheema_hai"]
    assert not j["tez_hai"]


def test_kuchla_gaana_jhande_me_dikhta_hai():
    j = metrics.jhande(naap_banao(
        dynamics=Dynamics(crest_db=5.0, clipped_pct=0.0, dc_offset=0.0)))
    assert j["kuchla_hua"]


def test_nishane_par_pade_gaane_par_koi_jhanda_nahi():
    j = metrics.jhande(naap_banao())
    assert not j["dheema_hai"] and not j["tez_hai"]
    assert not j["kuchla_hua"] and not j["phata_hua"]


def test_ek_line_chhoti_rehti_hai():
    """Log me lambi line kaam nahi aati - use koi padhta nahi."""
    line = metrics.ek_line(naap_banao())
    assert len(line) < 120
    assert "\n" not in line


def test_ek_line_me_kaam_ki_baatein_hoti_hain():
    line = metrics.ek_line(naap_banao())
    assert "LUFS" in line
    assert "BPM" in line
