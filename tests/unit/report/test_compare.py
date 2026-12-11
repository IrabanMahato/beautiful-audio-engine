# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Pehle aur baad ki naap - report/compare.

Ye poore engine ki sabse kaam ki jaanch hai, kyunki ffmpeg jhooth nahi
bolta par poora sach bhi nahi batata. Filter chal gaya, exit code 0 aaya -
par kya usne kuch kiya bhi?

Teen baar aisa hua ki filter bilkul theek chal raha tha aur awaaz par koi
asar nahi tha: Nightcore me atempo asetrate ko kaat raha tha, DJ Special
ke sweep adhoore target ki wajah se chale hi nahi, aur bass wale hisse me
115 Hz par gaddha ban raha tha. Teeno baar "chal gaya" dekhne se kuch pata
nahi chalta tha; naapne se turant pata chal gaya.
"""

from __future__ import annotations

from beautifulaudio.report import compare
from beautifulaudio.types import Dynamics, Loudness, Spectrum

from tests.madad import naap_banao


def test_farak_sahi_nikalta_hai():
    a = naap_banao(loudness=Loudness(integrated=-30.0, true_peak=-15.0, lra=8.0))
    b = naap_banao(loudness=Loudness(integrated=-16.0, true_peak=-2.0, lra=6.0))
    d = compare.farak(a, b)
    assert abs(d["lufs"] - 14.0) < 0.01
    assert abs(d["true_peak"] - 13.0) < 0.01
    assert abs(d["lra"] + 2.0) < 0.01


def test_kuch_na_badle_to_pakda_jata_hai():
    """Yahi wo jaanch hai jo toote hue filter ko pakadti hai."""
    m = naap_banao()
    assert not compare.kuch_badla(m, m)


def test_badlav_pakda_jata_hai():
    a = naap_banao(loudness=Loudness(integrated=-30.0, true_peak=-15.0, lra=8.0))
    b = naap_banao(loudness=Loudness(integrated=-16.0, true_peak=-2.0, lra=6.0))
    assert compare.kuch_badla(a, b)


def test_sirf_lambai_badle_to_bhi_pakda_jata_hai():
    """Nightcore/Slowed par yahi ek nishaan hota hai - awaaz wahi rehti
    hai, lambai badalti hai. Isi se wo keeda pakda gaya tha."""
    a = naap_banao(duration=180.0)
    b = naap_banao(duration=150.0)
    assert compare.kuch_badla(a, b)


def test_sirf_chaudai_badle_to_bhi_pakda_jata_hai():
    """8D aur Wide par yahi nishaan hota hai."""
    from beautifulaudio.types import StereoInfo

    a = naap_banao(stereo=StereoInfo(correlation=0.99, width=0.04,
                                     is_fake_stereo=False))
    b = naap_banao(stereo=StereoInfo(correlation=0.35, width=0.69,
                                     is_fake_stereo=False))
    assert compare.kuch_badla(a, b)


def test_nishane_par_pada_nateeja_pass_hota_hai():
    n = compare.nishane_par(naap_banao())
    assert all(n.values()), f"ye jaanch fail hui: {[k for k, v in n.items() if not v]}"


def test_chhat_paar_karne_wala_nateeja_pakda_jata_hai():
    n = compare.nishane_par(naap_banao(
        loudness=Loudness(integrated=-16.0, true_peak=-0.1, lra=5.0)))
    assert not n["peak_andar"]


def test_kuchla_hua_nateeja_pakda_jata_hai():
    n = compare.nishane_par(naap_banao(
        dynamics=Dynamics(crest_db=5.0, clipped_pct=0.0, dc_offset=0.0)))
    assert not n["kuchla_nahi"]


def test_narm_nateeja_narm_kehlata_hai():
    a = naap_banao()
    b = naap_banao(spectrum=Spectrum(centroid_hz=2050.0, sub_energy=0.013,
                                     air_energy=0.0012, bandwidth_hz=19500.0))
    narm, wajah = compare.narm_hai(a, b)
    assert narm
    assert "narm" in wajah


def test_tez_hua_nateeja_pakda_jata_hai():
    """Awaaz ka wazan bahut upar chala jaye to wo tez (sharp) ho gayi hai -
    aur yahi wo cheez hai jisse ye engine bachna chahta hai."""
    a = naap_banao()
    b = naap_banao(spectrum=Spectrum(centroid_hz=3500.0, sub_energy=0.01,
                                     air_energy=0.004, bandwidth_hz=19500.0))
    narm, wajah = compare.narm_hai(a, b)
    assert not narm
    assert "tez" in wajah


def test_dabi_hui_awaaz_ko_narm_nahi_maana_jata():
    """Narm awaaz ka matlab kuchli hui awaaz nahi hai."""
    a = naap_banao()
    b = naap_banao(dynamics=Dynamics(crest_db=5.0, clipped_pct=0.0, dc_offset=0.0))
    narm, wajah = compare.narm_hai(a, b)
    assert not narm
    assert "dab" in wajah


def test_phata_hua_nateeja_narm_nahi_hai():
    a = naap_banao()
    b = naap_banao(dynamics=Dynamics(crest_db=12.0, clipped_pct=0.5, dc_offset=0.0))
    narm, _wajah = compare.narm_hai(a, b)
    assert not narm


def test_report_me_chetawani_aati_hai_jab_kuch_na_badle():
    m = naap_banao()
    r = compare.report(m, m)
    assert "CHETAWANI" in r
    assert "toota hua" in r


def test_report_me_pehle_baad_dono_dikhte_hain():
    a = naap_banao(loudness=Loudness(integrated=-30.0, true_peak=-15.0, lra=8.0))
    b = naap_banao()
    r = compare.report(a, b)
    assert "-30.0" in r and "-16.2" in r
    assert "CHETAWANI" not in r
