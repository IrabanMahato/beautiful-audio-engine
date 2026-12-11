# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Beat par mila hua crossfade - mix/crossfade.

Aam crossfade me purana gaana dheere kam hota hai aur naya dheere zyada.
Sunai acha deta hai, par dono gaano ki dhadkan aapas me nahi milti - do
alag taal ek saath chalti hain aur kaan ko ulajhan hoti hai. DJ log isi
ko "train wreck" kehte hain.

Teen cheezein ise sudhaarti hain, aur teesri sabse zyada mayne rakhti hai
aur sabse saste me milti hai:
  1. agle gaane ki raftaar milana
  2. awaaz barabar karna
  3. crossfade ki LAMBAI ko beat ka poora guna rakhna
"""

from __future__ import annotations

from beautifulaudio.mix import crossfade
from beautifulaudio.types import (
    Dynamics,
    Loudness,
    Measurement,
    Spectrum,
    StereoInfo,
)


def naap(bpm=None, lufs=-16.0, key=None, duration=180.0) -> Measurement:
    return Measurement(
        duration=duration, sample_rate=48000, channels=2,
        loudness=Loudness(integrated=lufs, true_peak=-2.0, lra=5.0),
        dynamics=Dynamics(crest_db=12.0, clipped_pct=0.0, dc_offset=0.0),
        spectrum=Spectrum(centroid_hz=2000.0, sub_energy=0.01,
                          air_energy=0.001, bandwidth_hz=20000.0),
        stereo=StereoInfo(correlation=0.7, width=0.3, is_fake_stereo=False),
        bpm=bpm, key=key,
    )


def test_paas_wali_raftaar_mil_jati_hai():
    assert crossfade.raftaar_mil_sakti(naap(128.0), naap(132.0))


def test_door_wali_raftaar_nahi_milti():
    """6% se zyada badalne par sur bhi badal jata hai aur gaana ajeeb
    lagta hai. Asli DJ bhi lagbhag yahin tak rukte hain."""
    assert not crossfade.raftaar_mil_sakti(naap(128.0), naap(90.0))


def test_aadhi_ya_dugni_raftaar_bhi_milti_hai():
    """70 BPM ka gaana 140 wale se mil sakta hai - bas har doosri beat par."""
    assert crossfade.raftaar_mil_sakti(naap(140.0), naap(70.0))


def test_bpm_na_ho_to_raftaar_nahi_milti():
    assert not crossfade.raftaar_mil_sakti(naap(None), naap(128.0))


def test_guna_sahi_nikalta_hai():
    guna = crossfade.raftaar_guna(naap(128.0), naap(132.0))
    assert abs(132.0 * guna - 128.0) < 0.5


def test_na_mile_to_raftaar_chhodi_jati_hai():
    assert crossfade.raftaar_guna(naap(128.0), naap(90.0)) == 1.0


def test_lambai_beat_ka_poora_guna_hoti_hai():
    """Yahi wo cheez hai jo saada crossfade ko DJ wale se alag karti hai."""
    for bpm in (70.0, 100.0, 128.0, 174.0):
        sec = crossfade.lambai(naap(bpm), 8)
        beats = sec / (60.0 / bpm)
        assert abs(beats - round(beats)) < 0.01, f"{bpm} BPM par {beats} beat"


def test_lambai_apni_had_me_rehti_hai():
    """Bahut chhota ya bahut lamba crossfade dono bure hain."""
    assert 1.5 <= crossfade.lambai(naap(200.0), 8) <= 12.0
    assert 1.5 <= crossfade.lambai(naap(40.0), 8) <= 12.0


def test_bpm_na_ho_to_saada_crossfade():
    assert crossfade.lambai(naap(None)) == crossfade.SAADA_S


def test_filter_me_dono_input_jurte_hain():
    fc, notes = crossfade.filter_banao(naap(128.0), naap(132.0), beat=8)
    assert "[0:a]" in fc and "[1:a]" in fc
    assert "[mixed]" in fc
    assert notes


def test_raftaar_atempo_se_milti_hai_asetrate_se_nahi():
    """Yahan sur badalna galat hoga - gaana pehchana jana chahiye.
    (mood wale effect me asetrate theek hai, wahan sur badalna hi maqsad
    hai.)"""
    fc, _ = crossfade.filter_banao(naap(128.0), naap(132.0), beat=8)
    assert "atempo" in fc
    assert "asetrate" not in fc


def test_equal_power_curve_lagta_hai():
    """Do seedhi rekha jodne par beech me 6 dB ka gaddha banta hai - yani
    jod par awaaz dub jati hai. qsin se jod poore star par rehta hai.
    """
    fc, _ = crossfade.filter_banao(naap(128.0), naap(128.0), beat=8)
    if "acrossfade" in fc:
        assert "c1=qsin" in fc and "c2=qsin" in fc


def test_awaaz_ka_farak_bhi_barabar_hota_hai():
    fc, notes = crossfade.filter_banao(naap(128.0, lufs=-16.0),
                                       naap(128.0, lufs=-20.0), beat=8)
    assert "volume=" in fc
    assert any("dheema" in n for n in notes)


def test_sur_se_lambai_khud_tay_hoti_hai():
    """beat na do to sur ke mel se tay hota hai - mile to lamba jod,
    takraye to chhota."""
    mila, _ = crossfade.filter_banao(naap(128.0, key="A minor"),
                                     naap(128.0, key="E minor"))
    bemel, _ = crossfade.filter_banao(naap(128.0, key="A minor"),
                                      naap(128.0, key="C# minor"))

    def sec(fc: str) -> float:
        return float(fc.split("acrossfade=d=")[1].split(":")[0])

    if "acrossfade" in mila and "acrossfade" in bemel:
        assert sec(mila) > sec(bemel)


def test_wajah_me_beat_aur_bpm_likha_hota_hai():
    _fc, notes = crossfade.filter_banao(naap(128.0), naap(128.0), beat=8)
    poora = " ".join(notes)
    assert "beat" in poora
    assert "128" in poora
