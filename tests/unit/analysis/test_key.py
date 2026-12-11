# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Gaana kis sur me hai - key.

Jaanch ka tarika: jaane-pehchane chord ka chakkar bajao aur poochho ki
kaun sa sur hai. Chord me teen harmonic daale hain, kyunki asli saaz me
hote hain - aur unhi ki wajah se ye naap pehli baar GALAT nikli thi.

Galti ka roop ek jaisa tha: asli sur ki jagah uska paanchwa swar. C major
par G major, A minor par E minor. Wajah ye ki kisi bhi saaz ka teesra
harmonic uske paanchwe swar par baithta hai - C bajao to 3f par G sunai
deta hai, chahe koi G baja hi na raha ho.

Hal: har swar ke apne harmonic ki jagah bhi dekho aur unka wazan usi swar
ke khaate me daalo ("harmonic summation"). Isliye in test me harmonic
hona zaruri hai - bina harmonic wali jaanch jhoothi aasan hoti aur keeda
pakdta hi nahi.
"""

from __future__ import annotations

import shutil

import numpy as np
import pytest

from beautifulaudio.analysis import key as keymod
from beautifulaudio.mix import harmonic

ffmpeg_hai = shutil.which("ffmpeg") is not None
pytestmark = pytest.mark.skipif(not ffmpeg_hai, reason="ffmpeg nahi mila")

CHAKKAR = {
    # C major: C - F - G - C
    "C major": [
        [("C", 0), ("E", 0), ("G", 0)],
        [("F", 0), ("A", 0), ("C", 1)],
        [("G", 0), ("B", 0), ("D", 1)],
        [("C", 0), ("E", 0), ("G", 0)],
    ],
    # A minor: Am - Dm - Em - Am
    "A minor": [
        [("A", 0), ("C", 1), ("E", 1)],
        [("D", 0), ("F", 0), ("A", 0)],
        [("E", 0), ("G", 0), ("B", 0)],
        [("A", 0), ("C", 1), ("E", 1)],
    ],
    # F# minor: F#m - Bm - C#m - F#m
    "F# minor": [
        [("F#", 0), ("A", 0), ("C#", 1)],
        [("B", 0), ("D", 1), ("F#", 1)],
        [("C#", 0), ("E", 0), ("G#", 0)],
        [("F#", 0), ("A", 0), ("C#", 1)],
    ],
    # G major: G - C - D - G
    "G major": [
        [("G", 0), ("B", 0), ("D", 1)],
        [("C", 0), ("E", 0), ("G", 0)],
        [("D", 0), ("F#", 0), ("A", 0)],
        [("G", 0), ("B", 0), ("D", 1)],
    ],
}


def banao(ghar, naam: str):
    import make_audio as fx

    p = str(ghar / f"key_{naam.replace(' ', '_').replace('#', 's')}.wav")
    fx.write_wav(p, fx.build_chords(CHAKKAR[naam]))
    return p


@pytest.mark.parametrize("chahiye", list(CHAKKAR))
async def test_jaane_pehchane_chakkar_ka_sur(chahiye, ghar):
    p = banao(ghar, chahiye)
    sur, vishwas, _chroma = await keymod.vistaar(p)
    assert sur == chahiye, f"{chahiye} ki jagah {sur} nikla (vishwas {vishwas})"
    assert vishwas >= keymod.VISHWAS_HAD


async def test_paanchwe_swar_wali_galti_dobara_nahi_hoti(ghar):
    """Khaas jaanch us keede ke liye jo pehle hua tha.

    C major par pehle G major aata tha - theek paanchwa swar. Agar kabhi
    harmonic summation hat jaye, ye jaanch turant pakad legi.
    """
    p = banao(ghar, "C major")
    sur, _v, _c = await keymod.vistaar(p)
    assert sur != "G major", "paanchwe swar wali purani galti wapas aa gayi"


async def test_sirf_shor_par_sur_nahi_batate(ghar):
    """Shor par bhi koi ek dhaancha "sabse zyada" nikal aata hai - par
    kisi se dhang se milta nahi. Galat sur par jod banane se accha hai
    aam crossfade kar lena."""
    import make_audio as fx

    rng = np.random.default_rng(3)
    p = str(ghar / "shor.wav")
    fx.write_wav(p, rng.normal(0, 0.05, (48000 * 8, 2)).astype(np.float32))
    assert await keymod.naapo(p) is None


async def test_chroma_me_wahi_swar_bhaari_jo_baje_the(ghar):
    p = banao(ghar, "C major")
    _sur, _v, chroma = await keymod.vistaar(p)
    bhaari = {keymod.SUR[i] for i in np.argsort(chroma)[::-1][:4]}
    assert len({"C", "E", "G"} & bhaari) >= 2


async def test_jo_sur_mila_wo_camelot_pahiye_par_baithta_hai(gaana):
    """harmonic.py ke bina key ka koi matlab nahi - isliye jawab aisa hona
    chahiye jise wo pehchane."""
    sur, _v, _c = await keymod.vistaar(gaana)
    assert harmonic.camelot(sur) is not None
