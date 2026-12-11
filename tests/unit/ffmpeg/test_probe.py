# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""File ka parichay - probe.

Duration, sample rate aur channel. Teeno chhoti baatein hain, par teeno
par aage ka hisaab tika hai: naap ka window, resample ka faisla, aur mono
karne ka faisla.
"""

from __future__ import annotations

import shutil

import pytest

from beautifulaudio.ffmpeg.probe import duration_aur_format

ffmpeg_hai = shutil.which("ffprobe") is not None
pytestmark = pytest.mark.skipif(not ffmpeg_hai, reason="ffprobe nahi mila")


async def test_asli_file_ka_parichay(gaana, gaana_sach):
    info = await duration_aur_format(gaana, timeout=20.0)
    assert abs(info["duration"] - gaana_sach["seconds"]) < 0.2
    assert info["sample_rate"] == 48000
    assert info["channels"] == 2


async def test_jo_file_nahi_hai_uspar_saaf_jawab():
    """Galat file par engine ko girna nahi chahiye - surakshit jawab chahiye.

    Yahan galti aaye ya khali jawab, dono theek hain; girna theek nahi.
    """
    from beautifulaudio.errors import BeautifulAudioError

    try:
        info = await duration_aur_format("aisi-koi-file-nahi.wav", timeout=20.0)
    except BeautifulAudioError:
        return
    assert info.get("duration", 0.0) == 0.0
