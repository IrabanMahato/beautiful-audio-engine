# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Sabse pehla padav - jo sunai hi nahi deta use hata do.

Ye chain ka pehla kadam hai, aur sabse zyada nazarandaz kiya jane wala.
Jo kachra yahan nahi hata, wo aage har filter se gujar kar chamkaya jata
hai - aur aakhir me limiter uske liye jagah kha jata hai.

Fati hui awaaz sudharna declip.py me hai, shor hatana denoise.py me.
Yahan sirf wo cheezein hain jo har gaane par lagti hain.
"""

from __future__ import annotations

from ..settings import DEFAULT, Config
from ..types import Measurement
from ..ffmpeg.graph import Graph


def lagao(g: Graph, m: Measurement, config: Config = DEFAULT) -> Graph:
    """Subsonic kaatna aur DC offset hatana - dono har gaane par."""
    b = config.bass

    # 28 Hz se niche kuch sunai nahi deta. Sirf speaker ka cone hilta hai,
    # headroom khata hai, aur limiter ko bewajah kaam deta hai.
    #
    # p=2 (do pole) - isse zyada tez dhalaan dene par phase bigadti hai
    # aur kick ka attack thoda peechhe khisak jata hai.
    g.highpass(b.subsonic_hz, poles=2, why=f"{b.subsonic_hz:g} Hz se niche kaata")

    # DC offset: awaaz ka kendra shunya se hata hua ho to aadha headroom
    # muft me chala jata hai, aur speaker me halki kat-kat aati hai.
    # Upar wala highpass ise waise hi le leta hai - par jab offset bada ho
    # tab report me likhna theek rehta hai, warna wajah chhupi rehti hai.
    if abs(m.dynamics.dc_offset) > 0.001:
        g._notes.append(
            f"DC offset {m.dynamics.dc_offset:+.4f} tha - highpass ne hata diya"
        )

    return g
