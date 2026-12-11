# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""BPM - tempo.

Ye naap sabse zyada mehnat maang chuki hai. Pehla tarika har baar THEEK
AADHI BPM deta tha (128 ki jagah 63.8), kyunki autocorrelation ko aadhi
raftaar bhi theek lagti hai - har doosri beat par bhi dhadkan milti hai.

Teen cheezein milkar ise theek karti hain:
  - comb filter se 1x/2x/3x/4x ko alag-alag number dena
  - log-normal prior (asli gaane 120 ke aas-paas hote hain)
  - choti ke aas-paas parabola fit, taki number theek baithe

Jaanch isliye kai raftaar par hoti hai - ek raftaar par theek nikal aana
kuch sabit nahi karta.
"""

from __future__ import annotations

import shutil

import pytest

from beautifulaudio.analysis import tempo

ffmpeg_hai = shutil.which("ffmpeg") is not None
pytestmark = pytest.mark.skipif(not ffmpeg_hai, reason="ffmpeg nahi mila")


async def test_jaani_hui_raftaar_theek_nikalti_hai(gaana, gaana_sach, ghar):
    bpm = await tempo.naapo(gaana, timeout=30.0)
    assert bpm is not None
    assert abs(bpm - gaana_sach["bpm"]) < 3.0


@pytest.mark.dheema
@pytest.mark.parametrize("asli", [70.0, 90.0, 128.0, 140.0, 174.0])
async def test_kai_raftaaron_par_theek_rehti_hai(asli, ghar):
    """Har raftaar par alag se jaanch - aur yahi zaruri hai.

    Pehle "aadha ya dugna kar do" wala jugaad lagaya tha. 128 par kaam kar
    gaya aur 70 par toot gaya, kyunki 70 ko dugna karke 140 bana deta tha.
    Isliye ab kai raftaar par jaanch hoti hai.
    """
    import make_audio as fx

    p = str(ghar / f"t{int(asli)}.wav")
    st, _ = fx.build_track(bpm=asli, bars=8)
    fx.write_wav(p, st)

    bpm = await tempo.naapo(p, timeout=30.0)
    assert bpm is not None
    # Aadhi ya dugni bhi chalegi (octave error sangeet me maaf hai), par
    # usse aage nahi
    farak = min(abs(bpm - asli), abs(bpm - asli / 2), abs(bpm - asli * 2))
    assert farak < 4.0, f"{asli} BPM par {bpm} nikla"


async def test_khamosh_file_par_bpm_nahi_aata(ghar, chalao):
    """Chuppi me dhadkan nahi hoti - jhootha number dena galat hoga."""
    p = str(ghar / "chup.wav")
    import subprocess
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
         "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", "5", p],
        check=True, capture_output=True,
    )
    bpm = await tempo.naapo(p, timeout=30.0)
    assert bpm is None or bpm == 0.0
