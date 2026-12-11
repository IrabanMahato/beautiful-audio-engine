# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Stereo ki chaudai - par mono me bache rehne ki shart par.

Chaudi awaaz accha lagti hai. Par ek khatra hai jo zyadatar log bhool
jate hain: Telegram voice chat me log phone par sunte hain, aur phone ka
speaker MONO hota hai.

Mono me dono channel jud jate hain. Jo hissa dono taraf ulta hai, wo jud
kar SHUNYA ho jata hai - yani gayab. Isliye jitna zyada chaude karenge,
phone par utna zyada gayab hoga.

Teen haal me yahan haath hi nahi lagana:
  - nakli stereo (chaudi karne ko kuch hai hi nahi)
  - phase pehle se kharab (aur bigad jayegi)
  - pehle se kaafi chaudi (khokhli lagne lagegi)
"""

from __future__ import annotations

from ..settings import DEFAULT, Config
from ..types import Measurement
from ..ffmpeg.graph import Graph
from ..ffmpeg import detect
from ..analysis import stereo as naap


def lagao(
    g: Graph,
    m: Measurement,
    config: Config = DEFAULT,
    *,
    ijazat: bool = True,
) -> Graph:
    """Chaudai thodi badhao - par sirf jahan surakshit ho.

    ijazat=False par kuch nahi karte. Ye faisla profile se aata hai, do
    halaat me: source kamzor ho (chaudi karne se uski encoding ki gadbad
    khul kar saamne aa jaati hai), ya baat ho sangeet ki jagah (bolne wali
    awaaz do taraf se aaye to ajeeb lagta hai, kyunki asli zindagi me awaaz
    ek jagah se aati hai).
    """
    if not detect.hai("stereotools"):
        return g
    if not ijazat:
        return g

    kitna = naap.chaudai_kitni_badhani(m.stereo)
    if kitna <= 1.0:
        if m.stereo.is_fake_stereo:
            g._notes.append("nakli stereo - chaudai nahi badhai")
        elif m.stereo.width >= 0.55:
            g._notes.append(f"pehle se chaudi (width {m.stereo.width:.2f}) - haath nahi lagaya")
        return g

    # slev = side ka star. 1.35 se zyada kabhi nahi - usse upar awaaz
    # khokhli lagne lagti hai aur mono me bass gayab hone lagta hai.
    g.add(
        f"stereotools=mlev=1:slev={kitna:g}:sbal=0:mpan=0:phase=0",
        why=f"chaudai {kitna:g}x (width {m.stereo.width:.2f} thi - sakri thi)",
    )
    return g


def phase_bachao(g: Graph, m: Measurement, config: Config = DEFAULT) -> Graph:
    """Ulti phase wali awaaz ko mono me marne se bachana.

    Agar correlation shunya se niche hai, to dono channel ek dusre ko kaat
    rahe hain. Phone ke mono speaker par aisi awaaz lagbhag gayab ho jati
    hai - log kehte hain "bot ki awaaz dheemi aa rahi hai", par asal me
    awaaz ja hi nahi rahi.

    Ilaj: side wale hisse ko daba do. Stereo thoda sankra hoga, par awaaz
    bachi rahegi. Chaudi lekin gayab se sankri lekin maujood behtar hai.
    """
    if not naap.kya_phase_kharab(m.stereo):
        return g
    if not detect.hai("stereotools"):
        return g

    # Jitni ulti utna zyada dabao
    kitni_burai = min(1.0, abs(m.stereo.correlation))
    slev = round(max(0.25, 0.75 - 0.5 * kitni_burai), 2)

    g.add(
        f"stereotools=mlev=1:slev={slev:g}:sbal=0:mpan=0:phase=0",
        why=(
            f"phase ulti thi (correlation {m.stereo.correlation:.2f}) - "
            f"side {slev:g} par dabaya, warna phone ke mono speaker par gayab ho jati"
        ),
    )
    return g
