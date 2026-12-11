# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Test ke liye chhoti madad - banane wali cheezein ek jagah."""

from __future__ import annotations

from beautifulaudio.types import (
    Dynamics,
    Loudness,
    Measurement,
    Spectrum,
    StereoInfo,
)


def naap_banao(**badlo) -> Measurement:
    """Ek saadharan naap - jaanch ke liye.

    Isme kuch khaas nahi hai: ek aam gaana jo nishane ke paas hai. Jis
    test ko kuch khaas chahiye, wo badlo me de deta hai.
    """
    m = Measurement(
        duration=180.0,
        sample_rate=48000,
        channels=2,
        loudness=Loudness(integrated=-16.2, true_peak=-2.1, lra=5.4),
        dynamics=Dynamics(crest_db=12.3, clipped_pct=0.0, dc_offset=0.0),
        spectrum=Spectrum(centroid_hz=2150.0, sub_energy=0.012,
                          air_energy=0.0011, bandwidth_hz=19500.0),
        stereo=StereoInfo(correlation=0.68, width=0.31, is_fake_stereo=False),
        bpm=128.0,
        key="A minor",
        content="music",
    )
    for k, v in badlo.items():
        setattr(m, k, v)
    return m
