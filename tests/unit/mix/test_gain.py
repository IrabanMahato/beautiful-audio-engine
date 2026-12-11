# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Gaano ke beech awaaz barabar - mix/gain.

Dikkat purani hai: ek gaana khatam hua, agla shuru - aur achanak bahut
tez. Sunne wale ko volume chhuna padta hai. Group me bees log sun rahe
hon to bees logon ko.
"""

from __future__ import annotations

from beautifulaudio.mix import gain
from beautifulaudio.types import (
    Dynamics,
    Loudness,
    Measurement,
    Spectrum,
    StereoInfo,
)


def naap(lufs: float) -> Measurement:
    return Measurement(
        duration=180.0, sample_rate=48000, channels=2,
        loudness=Loudness(integrated=lufs, true_peak=-2.0, lra=5.0),
        dynamics=Dynamics(crest_db=12.0, clipped_pct=0.0, dc_offset=0.0),
        spectrum=Spectrum(centroid_hz=2000.0, sub_energy=0.01,
                          air_energy=0.001, bandwidth_hz=20000.0),
        stereo=StereoInfo(correlation=0.7, width=0.3, is_fake_stereo=False),
    )


def test_farak_sahi_nikalta_hai():
    assert gain.farak(naap(-16.0), naap(-12.0)) == 4.0
    assert gain.farak(naap(-12.0), naap(-16.0)) == -4.0


def test_sudhaar_farak_ko_ulta_karta_hai():
    d = gain.sudhaar(naap(-16.0), naap(-19.0))
    assert abs(d - 3.0) < 0.1


def test_kaan_ko_sunai_na_dene_wala_farak_chhoda_jata_hai():
    """0.8 dB se kam farak kaan pakadta hi nahi - chhedna bekaar hai, aur
    bekaar ka volume filter bhi ek filter hota hai."""
    assert gain.sudhaar(naap(-16.0), naap(-16.5)) == 0.0


def test_bahut_bade_farak_par_seema_lagti_hai():
    """Itna bada farak matlab shayad naap hi galat thi. Us haal me poora
    sudhaar lagana aur bura kar sakta hai."""
    d = gain.sudhaar(naap(-16.0), naap(-30.0))
    assert d == 6.0


def test_dono_taraf_seema_lagti_hai():
    assert gain.sudhaar(naap(-30.0), naap(-16.0)) == -6.0


def test_filter_shunya_par_nahi_banta():
    assert gain.filter_banao(0.0) is None
    assert gain.filter_banao(3.0) == "volume=3.00dB"


def test_wajah_insaan_ke_padhne_layak_hai():
    w = gain.wajah(naap(-16.0), naap(-20.0), 4.0)
    assert "dheema" in w
    assert "-16.0" in w and "-20.0" in w


def test_ek_jaise_gaano_par_wajah_bhi_wahi_kehti_hai():
    w = gain.wajah(naap(-16.0), naap(-16.0), 0.0)
    assert "ek hi star" in w
