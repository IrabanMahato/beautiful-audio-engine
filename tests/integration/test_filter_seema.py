# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Har filter ki keemat ffmpeg ki seema me hai ya nahi.

YE JAANCH EK ASLI KEEDE KI WAJAH SE BANI HAI.

Bass boost ke 'monster' star par asubboost ko wet=1.30 diya ja raha tha.
Par asubboost me wet sirf 0 se 1 ke beech chalta hai. ffmpeg poore
filter_complex ko "Numerical result out of range" keh kar thukra deta tha -
yani monster bass par gaana BILKUL NAHI BAJTA tha.

Ye keeda mahino chhupa reh sakta tha, kyunki:
  - code me kahin koi galti nahi dikhti
  - baki saare star (gentle, strong) theek chalte hain
  - jaanch 'strong' par hoti thi, 'monster' par nahi

Isliye ab jaanch aise hoti hai: har star, har effect aur har preset se
chain banao aur ASLI ffmpeg se chala kar dekho. Ek bhi keemat seema ke
bahar hogi to ffmpeg wahin rok dega, aur ye jaanch fail hogi.
"""

from __future__ import annotations

import shutil
import subprocess

import pytest

from beautifulaudio.analysis import profile
from beautifulaudio.chain import builder
from beautifulaudio.studio import presets, rack

ffmpeg_hai = shutil.which("ffmpeg") is not None
pytestmark = [
    pytest.mark.skipif(not ffmpeg_hai, reason="ffmpeg nahi mila"),
    pytest.mark.dheema,
]


def chala_kar_dekho(src: str, fc: str) -> tuple[bool, str]:
    """Chain ko asli ffmpeg se chala kar dekho - file banaye bina."""
    r = subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-t", "2", "-i", src,
         "-filter_complex", fc, "-map", "[out]", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    return r.returncode == 0, r.stderr.strip()[-400:]


@pytest.mark.parametrize("star", ["gentle", "strong", "monster"])
def test_har_bass_star_chalta_hai(star, gaana, naap, faisla):
    """Monster yahin par toota tha - wet=1.30, seema 1.0."""
    fc, _ = builder.banao(naap, faisla, bass_level=star)
    chala, galti = chala_kar_dekho(gaana, fc)
    assert chala, f"bass '{star}' par ffmpeg ruk gaya:\n{galti}"


def test_har_effect_akela_chalta_hai(gaana, naap, faisla):
    bure = []
    for e in rack.sab():
        extra, _ = rack.banao([e.naam], naap)
        fc, _ = builder.banao(naap, faisla, extra=extra)
        chala, galti = chala_kar_dekho(gaana, fc)
        if not chala:
            bure.append(f"{e.naam}: {galti[-150:]}")
    assert not bure, "ye effect nahi chale:\n" + "\n".join(bure)


def test_har_preset_chalta_hai(gaana, naap, faisla):
    bure = []
    for p in presets.sab_preset():
        extra, _ = rack.banao(p.effects, naap, taakat=p.taakat)
        fc, _ = builder.banao(naap, faisla, extra=extra)
        chala, galti = chala_kar_dekho(gaana, fc)
        if not chala:
            bure.append(f"{p.naam}: {galti[-150:]}")
    assert not bure, "ye preset nahi chale:\n" + "\n".join(bure)


def test_effect_bass_ke_saath_bhi_chalte_hain(gaana, naap, faisla):
    """Sabse bhaari jod - monster bass aur do effect ek saath."""
    extra, _ = rack.banao(["8d", "crisp"], naap)
    fc, _ = builder.banao(naap, faisla, bass_level="monster", extra=extra)
    chala, galti = chala_kar_dekho(gaana, fc)
    assert chala, galti


def test_seedhi_maala_bhi_har_star_par_chalti_hai(gaana, naap, faisla):
    for star in ("gentle", "strong", "monster"):
        af, _ = builder.seedhi_maala(naap, faisla, bass_level=star)
        r = subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-t", "2",
             "-i", gaana, "-af", af, "-f", "null", "-"],
            capture_output=True, text=True,
        )
        assert r.returncode == 0, f"'-af' par bass '{star}' ruk gaya:\n{r.stderr[-300:]}"


def test_baat_aur_kamzor_source_par_bhi_chain_chalti_hai(baat, naap_baat, ghatiya,
                                                         naap_ghatiya):
    """Alag tarah ke source par faisle badalte hain, aur unse bani chain
    bhi chalni chahiye."""
    for src, m in ((baat, naap_baat), (ghatiya, naap_ghatiya)):
        p = profile.faisla(m)
        fc, _ = builder.banao(m, p)
        chala, galti = chala_kar_dekho(src, fc)
        assert chala, galti
