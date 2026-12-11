# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Gaano ke beech awaaz barabar - taki koi gaana achanak tez na lage.

Ye sabse chhota hissa hai is folder me, par shayad sabse zyada mehsoos
hone wala.

Dikkat purani hai: ek gaana khatam hua, agla shuru - aur achanak bahut
tez. Ya bahut dheema. Sunne wale ko volume chhuna padta hai. Group me
bees log sun rahe hon to bees logon ko.

Hamare paas iska hal pehle se hai - har gaana -16 LUFS par aata hai.
Agar dono gaane nape hue hain, to dono wahin honge aur farak hoga hi
nahi.

Par kabhi-kabhi naap nahi hoti:
  - gaana naya hai aur abhi tak napa nahi gaya
  - naap seema paar kar gayi aur surakshit setting par gira
  - koi effect laga hai jo awaaz badal deta hai

Aise me yahan ka kaam aata hai: do gaano ki naap dekho aur jo farak bache
use pura kar do.
"""

from __future__ import annotations

from ..settings import DEFAULT, Config
from ..types import Measurement

# Isse kam farak kaan ko sunai nahi deta - chhedna bekaar hai
SUN_NE_LAYAK_DB = 0.8


def farak(pehla: Measurement, dusra: Measurement) -> float:
    """Do gaano ki awaaz me kitna farak hai - dB me.

    Dhanatmak matlab dusra tez hai.
    """
    return round(dusra.loudness.integrated - pehla.loudness.integrated, 2)


def sudhaar(
    chal_raha: Measurement,
    agla: Measurement,
    *,
    config: Config = DEFAULT,
    had_db: float = 6.0,
) -> float:
    """Agle gaane par kitna sudhaar lagaya jaye.

    had_db ek seema hai. Isse zyada badalne ki zarurat pade to matlab
    kuch aur gadbad hai - shayad naap hi galat thi. Us haal me poora
    sudhaar lagana aur bura kar sakta hai, isliye seema par ruk jate hain.
    """
    d = farak(chal_raha, agla)
    if abs(d) < SUN_NE_LAYAK_DB:
        return 0.0
    sudhaar_db = -d
    if sudhaar_db > had_db:
        sudhaar_db = had_db
    elif sudhaar_db < -had_db:
        sudhaar_db = -had_db
    return round(sudhaar_db, 2)


def filter_banao(db: float) -> str | None:
    """Sudhaar ka filter - 0 ho to kuch nahi."""
    if abs(db) < 0.05:
        return None
    return f"volume={db:.2f}dB"


def wajah(chal_raha: Measurement, agla: Measurement, db: float) -> str:
    """Report ke liye - kya kiya aur kyun."""
    if abs(db) < 0.05:
        return "dono gaane ek hi star par hain - kuch nahi badla"
    d = farak(chal_raha, agla)
    kaisa = "tez" if d > 0 else "dheema"
    return (
        f"agla gaana {abs(d):.1f} dB {kaisa} tha "
        f"({chal_raha.loudness.integrated:.1f} -> {agla.loudness.integrated:.1f} LUFS) - "
        f"{db:+.1f} dB se barabar kiya"
    )
