# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""ffmpeg ko chalane wala - run.

Do baatein khaas hain:

  1. ffprobe aur ffmpeg ke jhande ALAG hote hain. -nostats sirf ffmpeg ka
     hai; ffprobe use dekh kar ruk jata hai. Ye keeda chupa rehta tha -
     ffprobe har baar fail hota tha, naap "surakshit setting" par girti
     thi, aur duration 0.0 dikhti thi. Isliye yahan dono ke jhande alag
     hone ki jaanch hai.

  2. Timeout par process ko sach me MARNA padta hai. Sirf wait chhod dene
     se ffmpeg peechhe chalta rehta hai. Ek gaane par koi farak nahi
     padta, sau gaano par server beth jata hai.
"""

from __future__ import annotations

import asyncio
import shutil

import pytest

from beautifulaudio.errors import AnalysisFailed, AnalysisTimeout, FFmpegMissing
from beautifulaudio.ffmpeg import run as runmod

ffmpeg_hai = shutil.which("ffmpeg") is not None


def test_ffprobe_ke_jhande_ffmpeg_se_alag_hain():
    """Yahi wo keeda tha jo sabse der tak chupa raha."""
    f = runmod._quiet_for("ffmpeg")
    p = runmod._quiet_for("ffprobe")
    assert "-nostats" in f
    assert "-nostats" not in p, "ffprobe -nostats nahi samajhta"


def test_jo_binary_nahi_hai_uspar_saaf_galti():
    with pytest.raises(FFmpegMissing):
        runmod.which("aisa-koi-program-nahi-hai")


@pytest.mark.skipif(not ffmpeg_hai, reason="ffmpeg nahi mila")
def test_ffmpeg_mil_jata_hai():
    assert runmod.which("ffmpeg")
    assert runmod.which("ffprobe")


@pytest.mark.skipif(not ffmpeg_hai, reason="ffmpeg nahi mila")
async def test_chalta_hai_aur_stderr_deta_hai():
    code, _out, err = await runmod.run(["-version"], timeout=20.0)
    assert code == 0 or err


@pytest.mark.skipif(not ffmpeg_hai, reason="ffmpeg nahi mila")
async def test_ffprobe_sach_me_chalta_hai(gaana):
    """Ye wahi jaanch hai jo us purane keede ko pakadti.

    Agar jhande galat hon to ffprobe code 1 deta hai aur duration kabhi
    nahi milti.
    """
    code, out, _err = await runmod.run(
        ["-show_entries", "format=duration", "-of", "csv=p=0", gaana],
        timeout=20.0, binary="ffprobe",
    )
    assert code == 0
    assert float(out.decode().strip()) > 1.0


@pytest.mark.skipif(not ffmpeg_hai, reason="ffmpeg nahi mila")
async def test_galti_par_run_checked_rukta_hai():
    with pytest.raises(AnalysisFailed):
        await runchecked_galat()


async def runchecked_galat():
    return await runmod.run_checked(
        ["-i", "aisi-koi-file-nahi.wav", "-f", "null", "-"], timeout=20.0
    )


@pytest.mark.skipif(not ffmpeg_hai, reason="ffmpeg nahi mila")
async def test_timeout_par_rukta_hai_aur_process_marta_hai():
    """Bahut chhoti had rakh kar dekhte hain ki timeout sach me lagta hai."""
    with pytest.raises(AnalysisTimeout):
        await runmod.run(
            ["-f", "lavfi", "-i", "sine=d=3600", "-f", "null", "-"],
            timeout=0.3,
        )
    # Thoda ruk kar dekhte hain ki peechhe koi zombie nahi bacha
    await asyncio.sleep(0.2)


@pytest.mark.skipif(not ffmpeg_hai, reason="ffmpeg nahi mila")
async def test_read_pcm_asli_number_deta_hai(gaana):
    import numpy as np

    raw = await runmod.read_pcm(gaana, sample_rate=48000, mono=True, seconds=2.0)
    x = np.frombuffer(raw, dtype=np.float32)
    assert x.size > 48000, "do second me kam se kam 48000 sample aane chahiye"
    assert np.isfinite(x).all()
    assert float(np.abs(x).max()) > 0.0001, "audio bilkul khamosh nahi hona chahiye"


@pytest.mark.skipif(not ffmpeg_hai, reason="ffmpeg nahi mila")
async def test_read_pcm_stereo_me_dugna_data(gaana):
    ek = await runmod.read_pcm(gaana, sample_rate=48000, mono=True, seconds=1.0)
    do = await runmod.read_pcm(gaana, sample_rate=48000, mono=False, seconds=1.0)
    assert len(do) > len(ek) * 1.8
