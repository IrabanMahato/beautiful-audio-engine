# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""ffmpeg me kaun-kaun se filter hain - detect.

Har distro ka ffmpeg alag tarah se bana hota hai. Engine ko peechhe hatna
aata hai (jaise asubboost na ho to saada EQ se kaam chalana), par uske
liye pehle jaanna padta hai ki kya maujood hai.

Khaas baat: ye jaanch SIRF EK BAAR honi chahiye. Har gaane par ffmpeg se
poochhna matlab har gaane par ek process - aur wo bhi sirf ye jaanne ke
liye jo badalta hi nahi.
"""

from __future__ import annotations

import shutil

import pytest

from beautifulaudio.ffmpeg import detect

ffmpeg_hai = shutil.which("ffmpeg") is not None
pytestmark = pytest.mark.skipif(not ffmpeg_hai, reason="ffmpeg nahi mila")


async def test_zaruri_filter_mil_jate_hain():
    mile = await detect.jaancho()
    nahi_mile = [f for f in detect.ZARURI if f not in mile]
    assert not nahi_mile, f"ye zaruri filter nahi mile: {nahi_mile}"


async def test_kami_batao_khali_aata_hai_jab_sab_ho():
    assert await detect.kami_batao() == []


async def test_dubara_poochhne_par_ffmpeg_dobara_nahi_chalta(monkeypatch):
    """Jaanch ek baar hoti hai, phir yaad rakhi jati hai."""
    await detect.jaancho()

    chala = []

    async def nakli_run(*a, **kw):
        chala.append(1)
        return 0, b"", b""

    monkeypatch.setattr(detect, "run", nakli_run)
    await detect.jaancho()
    assert not chala, "dusri baar ffmpeg chala - jaanch yaad nahi rakhi gayi"


async def test_hai_kya_jaanch_ke_baad_sach_bolta_hai():
    await detect.jaancho()
    assert detect.hai("volume")
    assert not detect.hai("aisa_koi_filter_nahi_hai")
