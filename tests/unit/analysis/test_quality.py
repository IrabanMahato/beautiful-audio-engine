# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Source kitna acha hai - quality.

Bot ko source par koi chunav nahi hota. Jo mila wahi bajana hai: kabhi
256 kbps ka saaf opus, kabhi 64 kbps ka purana mp3, kabhi kisi ke phone
se record kiya hua.

In sab par ek hi chain chalana sabse badi galti hai. Jo cheez ache source
ko behtar banati hai, wahi kharab source ko aur kharab karti hai -
chamkane wale filter uske shor ko chamkate hain, widening uski encoding
ki gadbad khol deti hai.
"""

from __future__ import annotations

import shutil

import pytest

from beautifulaudio.analysis import quality
from beautifulaudio.types import Dynamics, Spectrum

ffmpeg_hai = shutil.which("ffmpeg") is not None


def sp(bw: float) -> Spectrum:
    return Spectrum(centroid_hz=2000.0, sub_energy=0.01, air_energy=0.001,
                    bandwidth_hz=bw)


def dyn(crest: float = 13.0, clip: float = 0.0, dc: float = 0.0) -> Dynamics:
    return Dynamics(crest_db=crest, clipped_pct=clip, dc_offset=dc)


def test_saaf_source_ko_poora_number():
    assert quality.ank(sp(22000.0), dyn()) >= 95.0
    assert quality.darja(100.0) == "saaf"


def test_kate_hue_source_ka_number_girta_hai():
    poora = quality.ank(sp(22000.0), dyn())
    kata = quality.ank(sp(11000.0), dyn())
    bahut = quality.ank(sp(7500.0), dyn())
    assert poora > kata > bahut
    assert bahut < quality.SAMBHAL_KE


def test_phati_hui_awaaz_ka_number_girta_hai():
    assert quality.ank(sp(22000.0), dyn(clip=2.0)) < quality.ank(sp(22000.0), dyn())


def test_kuchle_hue_gaane_ka_number_girta_hai():
    assert quality.ank(sp(22000.0), dyn(crest=5.0)) < quality.ank(sp(22000.0), dyn())


def test_dc_offset_ka_number_girta_hai():
    assert quality.ank(sp(22000.0), dyn(dc=0.02)) < quality.ank(sp(22000.0), dyn())


def test_number_apni_had_me_rehta_hai():
    bahut_bura = quality.ank(sp(5000.0), dyn(crest=3.0, clip=10.0, dc=0.1))
    assert 0.0 <= bahut_bura <= 100.0


def test_bitrate_ka_thoda_hi_wazan_hai():
    """Header par poora bharosa nahi karte.

    File 256 kbps ki ho sakti hai aur andar 64 kbps wala gaana re-encode
    kiya gaya ho. Aisa aam hai. Spectrum jhooth nahi bolta, header bolta
    hai.
    """
    bina = quality.ank(sp(22000.0), dyn())
    kam = quality.ank(sp(22000.0), dyn(), bitrate=64000)
    assert bina - kam <= 8.0


def test_kamzor_source_par_chamkane_wale_filter_band_hote_hain():
    ch = quality.chhoot(40.0)
    assert ch["exciter"] is False
    assert ch["air"] is False
    assert ch["stereo_wide"] is False
    assert ch["denoise"] is True
    assert ch["compress_guna"] < 1.0


def test_ache_source_par_sab_khula_rehta_hai():
    ch = quality.chhoot(95.0)
    assert ch["exciter"] and ch["air"] and ch["stereo_wide"]
    assert ch["denoise"] is False
    assert ch["compress_guna"] == 1.0


def test_wajah_me_asli_number_likhe_hote_hain():
    w = quality.wajah(40.0, sp(9000.0), dyn(crest=6.0, clip=1.0))
    poora = " ".join(w)
    assert "9.0 kHz" in poora
    assert "crest" in poora


@pytest.mark.skipif(not ffmpeg_hai, reason="ffmpeg nahi mila")
def test_asli_saaf_source_ka_number_zyada(naap, naap_ghatiya):
    """Asli jaanch - 48 kbps mp3 ka darja saaf wav se kam hona chahiye."""
    saaf = quality.se_naap(naap)
    bura = quality.se_naap(naap_ghatiya)
    assert saaf > bura
    assert bura < quality.SAMBHAL_KE
