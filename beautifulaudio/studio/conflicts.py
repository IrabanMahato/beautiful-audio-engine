# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Kaun se effect saath nahi chal sakte - aur kyun.

Takrav do tarah ke hote hain:

  SEEDHA TAKRAV - do effect ek hi cheez ko ulti disha me khinchte hain.
  Nightcore tez karta hai, Slowed dheema. Dono lagane par ek dusre ko
  kaat dete hain aur nateeja bekaar hota hai.

  CHUPA TAKRAV - dono alag-alag kaam karte hain par ek hi jagah par.
  Jaise Bass Boost aur Bass Monster - dono bass badhate hain, aur saath
  lagane par bass itna ho jata hai ki limiter poora gaana pees deta hai.

Dono ko pehle hi rok dena behtar hai. User ko saaf batana ki "ye do saath
nahi chal sakte" us haalat se behtar hai jahan wo dono lagaye aur phir
soche ki awaaz kharab kyun ho gayi.

Takrav ki list har effect ke apne register me likhi hai - yahan wo
cheezein hain jo use samajhne aur jaanchne me kaam aati hain.
"""

from __future__ import annotations

from ..errors import InvalidPreset
from .rack import lo, sab


def jaancho(naam_list: list[str]) -> None:
    """Takrav ho to saaf galti - varna chup.

    Rack bhi yahi bulata hai, par alag se bhi bulaya ja sakta hai - jaise
    jab user menu me koi button daba raha ho aur hume pehle hi batana ho
    ki ye nahi chalega.
    """
    chune = [lo(n) for n in naam_list]
    naams = {e.naam for e in chune}
    for e in chune:
        for t in e.takrav:
            if t in naams:
                a, b = lo(e.naam), lo(t)
                raise InvalidPreset(
                    f"{a.dikhao} aur {b.dikhao} saath nahi chal sakte - ek hi chuniye"
                )


def chal_sakta_hai(naya: str, pehle_se: list[str]) -> bool:
    """Jo pehle se lage hain, unke saath ye naya chal sakta hai?

    Menu banate waqt kaam aata hai - jo nahi chal sakte unhe dhundhla
    dikha sakte hain.
    """
    try:
        jaancho([*pehle_se, naya])
        return True
    except InvalidPreset:
        return False


def kya_hatana_padega(naya: str, pehle_se: list[str]) -> list[str]:
    """Naya lagane ke liye kaun se purane hatane padenge.

    User ne Nightcore lagaya hua hai aur ab Slowed daba diya - to hum
    chup-chap Nightcore hata kar Slowed laga sakte hain, bajaye galti
    dikhane ke. Menu me yahi zyada swabhavik lagta hai.
    """
    e = lo(naya)
    hatao = [n for n in pehle_se if n in e.takrav]
    # Dusri taraf se bhi dekho - purane effect ki list me naya ho sakta hai
    for n in pehle_se:
        if naya in lo(n).takrav and n not in hatao:
            hatao.append(n)
    return hatao


def seedhe_takrav(naam: str) -> list[str]:
    """Is effect se SEEDHA kaun takrata hai.

    Dono taraf dekhte hain - A ne B ko mana kiya ho ya B ne A ko, takrav
    dono haal me hai.
    """
    n = naam.lower().strip()
    e = lo(n)
    out = set(e.takrav)
    for dusra in sab():
        if n in dusra.takrav:
            out.add(dusra.naam)
    out.discard(n)
    return sorted(out)


def samooh() -> list[list[str]]:
    """Wo samooh jinme se SIRF EK chun sakte hain.

    Menu me inhe radio button ki tarah dikhaya ja sakta hai.

    DHYAN - yahan sirf wo samooh aate hain jinka HAR jodi takrata ho.
    Pehle maine jude hue sabko ek samooh maan liya tha, par wo galat tha:
    'crisp' aur 'telephone' dono 'lofi' se takrate hain, par aapas me
    nahi - wo saath chal sakte hain.

    Us galti se menu zyada rok lagata, aur jaanch kam - do alag jawab,
    jo baad me bug banta.
    """
    naams = [e.naam for e in sab()]
    takrav_map = {n: set(seedhe_takrav(n)) for n in naams}

    out: list[list[str]] = []
    liye: set[frozenset[str]] = set()

    for n in naams:
        # n aur uske saare takrav - par sirf wo jo aapas me bhi takrate hain
        umeedwar = sorted(takrav_map[n] | {n})
        poora = [
            a for a in umeedwar
            if all(b == a or b in takrav_map[a] for b in umeedwar)
        ]
        if len(poora) > 1:
            key = frozenset(poora)
            if key not in liye:
                liye.add(key)
                out.append(sorted(poora))

    return sorted(out, key=lambda g: (-len(g), g[0]))
