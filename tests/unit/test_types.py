# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Naap ke dhaanche - aur MongoDB aane-jaane me kuch khota hai ya nahi.

Sabse zaruri jaanch yahan round-trip ki hai: naap ko dict banao, wapas
Measurement banao, aur dekho ki sab waisa hi hai. Ye isliye mayne rakhta
hai ki naap MongoDB me dict ban kar jati hai - agar wahan kuch khoya, to
agli baar gaana galat setting par bajega aur wajah kabhi pata nahi
chalegi.
"""

from __future__ import annotations

from beautifulaudio.types import (
    Dynamics,
    Loudness,
    Measurement,
    Profile,
    Spectrum,
    StereoInfo,
)
from beautifulaudio.version import MEASUREMENT_SCHEMA


def naap_banao(**badlo) -> Measurement:
    m = Measurement(
        duration=180.0,
        sample_rate=48000,
        channels=2,
        loudness=Loudness(integrated=-18.0, true_peak=-1.2, lra=6.5),
        dynamics=Dynamics(crest_db=12.0, clipped_pct=0.0, dc_offset=0.0),
        spectrum=Spectrum(centroid_hz=2200.0, sub_energy=0.01,
                          air_energy=0.001, bandwidth_hz=19000.0),
        stereo=StereoInfo(correlation=0.7, width=0.3, is_fake_stereo=False),
        bpm=128.0,
        key="A minor",
        content="music",
    )
    for k, v in badlo.items():
        setattr(m, k, v)
    return m


def test_dict_me_jakar_wapas_aane_par_kuch_nahi_khota():
    m = naap_banao(chain_lufs=-17.4, chain_peak=-3.1, chain_id="abc123")
    wapas = Measurement.from_dict(m.to_dict())
    assert wapas == m


def test_naya_field_purani_naap_ko_todta_nahi():
    """Purani naap me naye field nahi honge - wo None par aani chahiye.

    Ye zaruri hai: MongoDB me pehle se padi naapein naye field ke bina
    hongi, aur unhe padhne par engine girna nahi chahiye.
    """
    raw = naap_banao().to_dict()
    for f in ("chain_lufs", "chain_peak", "chain_id", "seedha_lufs",
              "seedha_peak", "seedha_id"):
        raw.pop(f, None)
    wapas = Measurement.from_dict(raw)
    assert wapas.chain_lufs is None
    assert wapas.seedha_id is None


def test_schema_na_ho_to_purani_maani_jati_hai():
    raw = naap_banao().to_dict()
    raw.pop("schema")
    wapas = Measurement.from_dict(raw)
    assert wapas.schema == 0
    assert wapas.is_stale


def test_taza_naap_purani_nahi_hoti():
    assert not naap_banao().is_stale
    assert naap_banao(schema=MEASUREMENT_SCHEMA - 1).is_stale


def test_kuchla_hua_pehchanta_hai():
    assert naap_banao(dynamics=Dynamics(crest_db=6.0, clipped_pct=0.0,
                                        dc_offset=0.0)).is_squashed
    assert not naap_banao().is_squashed


def test_upar_niche_jata_gaana_pehchanta_hai():
    """EBU R128 prasaaran ke liye LRA 8 se niche kehta hai."""
    assert naap_banao(loudness=Loudness(integrated=-18.0, true_peak=-1.0,
                                        lra=12.0)).is_wild
    assert not naap_banao().is_wild


def test_profile_ki_default_setting_kuch_rokti_nahi():
    p = Profile()
    assert p.allow_exciter and p.allow_wide
    assert p.compress_guna == 1.0
    assert p.quality == 100.0
    assert p.notes == []


def test_do_profile_ki_notes_alag_alag_hoti_hain():
    """default_factory ka asli matlab - warna do Profile ek hi list
    baant lete aur ek ki note dusre me dikhti."""
    a, b = Profile(), Profile()
    a.notes.append("kuch")
    assert b.notes == []
