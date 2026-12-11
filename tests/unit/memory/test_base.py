# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Yaad ka saanjha dhaancha aur chaabi - memory/base.

Chaabi banane ka tarika sabse zyada mayne rakhta hai.

URL se chaabi banana sabse aam galti hai: YouTube ke URL me token aur
expiry hoti hai, wo har baar badalti hai, aur phir ek hi gaana baar-baar
napa jata hai - yani cache hone ka koi faida nahi milta. Isliye video id
se chaabi banti hai.

File ke liye naam, size aur waqt - teeno. Sirf naam se banane par file
badal jaye to purani naap lagti rehti hai.
"""

from __future__ import annotations

from beautifulaudio.memory.base import Yaad, file_chaabi, video_chaabi
from beautifulaudio.memory.ram import RamYaad
from beautifulaudio.version import MEASUREMENT_SCHEMA

from tests.madad import naap_banao


def test_video_chaabi_ek_jaisi_rehti_hai():
    assert video_chaabi("dQw4w9WgXcQ") == video_chaabi("dQw4w9WgXcQ")


def test_alag_video_ki_chaabi_alag_hai():
    assert video_chaabi("aaa") != video_chaabi("bbb")


def test_file_badalne_par_chaabi_badal_jati_hai():
    a = file_chaabi("/x/gaana.mp3", 1000, 1.0)
    b = file_chaabi("/x/gaana.mp3", 2000, 1.0)
    c = file_chaabi("/x/gaana.mp3", 1000, 2.0)
    assert a != b and a != c


def test_taza_hai_schema_dekhta_hai():
    y = RamYaad()
    assert y.taza_hai(naap_banao(schema=MEASUREMENT_SCHEMA))
    assert not y.taza_hai(naap_banao(schema=0))
    assert not y.taza_hai(None)


async def test_lo_ya_napo_ek_hi_baar_napta_hai():
    y = RamYaad()
    ginti = []

    async def napne_wala():
        ginti.append(1)
        return naap_banao()

    await y.lo_ya_napo("k1", napne_wala)
    await y.lo_ya_napo("k1", napne_wala)
    await y.lo_ya_napo("k1", napne_wala)
    assert len(ginti) == 1, "ek gaana teen baar napa gaya"


async def test_purani_naap_par_dobara_napta_hai():
    y = RamYaad()
    await y.rakho("k1", naap_banao(schema=0))

    async def napne_wala():
        return naap_banao()

    m = await y.lo_ya_napo("k1", napne_wala)
    assert not m.is_stale


def test_yaad_ek_dhaancha_hai():
    """Naya jama karne ka tarika jodna aasan rehna chahiye - isi liye ye
    abstract hai."""
    assert hasattr(Yaad, "lo") and hasattr(Yaad, "rakho")
