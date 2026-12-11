# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Effect rack - saare effect yahin register hote hain.

Har effect ek Effect hota hai: naam, emoji, ek chhota parichay, aur ek
function jo filter string banata hai.

Naya effect jodna isliye aasan hai - ek function likho, @register laga do.
Baaki sab (list dikhana, naam se dhoondhna, takrav jaanchna) apne aap
chalta hai.

Kuch effect gaane ki naap dekh kar apna kaam badalte hain - jaise DJ Party
Mode ko BPM chahiye. Isliye har effect ko Measurement milta hai, chahe wo
use kare ya na kare.

'bhari' ke bare me: ye nishaan un effect ke liye rakha tha jo CPU khate
hain, taki dheeme server par unhe chhoda ja sake. Phir saare sattarah
effect naap kar dekhe - 30 second ke gaane par sabse bhaari (lofi) 0.55
second leta hai, aur sabse halka 0.19. Yani koi bhi bhaari nahi hai; ek
core par bhi ye realtime se pachas guna tez chalte hain.

Isliye abhi kisi par ye nishaan nahi lagaya hai. Field rakhi hai kyunki
kabhi sach me bhaari effect juda (jaise rubberband se pitch shift, ya
convolution reverb) to wahan iski zarurat padegi - aur tab menu me
"(bhari)" apne aap dikhne lagega.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from ..errors import InvalidPreset
from ..settings import DEFAULT, Config
from ..types import Measurement

# Effect ka function: (Measurement, Config, kitni taakat) -> filter string
EffectFn = Callable[[Measurement, Config, float], str | None]


@dataclass(slots=True)
class Effect:
    """Ek effect ka poora parichay."""

    naam: str                    # pehchan - 'bass', 'nightcore'
    dikhao: str                  # jo user ko dikhega - 'Bass Boost'
    emoji: str
    kya_karta_hai: str           # ek line me
    banao: EffectFn
    takrav: tuple[str, ...] = ()     # kiske saath saath nahi chal sakta
    bhari: bool = False              # CPU khata hai? (niche note dekho)
    kram: int = 50                   # chain me kahan - chhota pehle

    def __repr__(self) -> str:
        return f"<Effect {self.naam}>"


_SAB: dict[str, Effect] = {}


def register(
    naam: str,
    dikhao: str,
    emoji: str,
    kya_karta_hai: str,
    *,
    takrav: tuple[str, ...] = (),
    bhari: bool = False,
    kram: int = 50,
):
    """Ek effect ko rack me laga do."""
    def wrapper(fn: EffectFn) -> EffectFn:
        _SAB[naam] = Effect(
            naam=naam, dikhao=dikhao, emoji=emoji,
            kya_karta_hai=kya_karta_hai, banao=fn,
            takrav=takrav, bhari=bhari, kram=kram,
        )
        return fn
    return wrapper


def sab() -> list[Effect]:
    """Saare effect, chain ke kram me."""
    return sorted(_SAB.values(), key=lambda e: (e.kram, e.naam))


def lo(naam: str) -> Effect:
    e = _SAB.get(naam.lower().strip())
    if not e:
        maujood = ", ".join(sorted(_SAB))
        raise InvalidPreset(f"'{naam}' naam ka koi effect nahi hai. Hain: {maujood}")
    return e


def hai_kya(naam: str) -> bool:
    return naam.lower().strip() in _SAB


def banao(
    naam_list: list[str],
    m: Measurement,
    *,
    config: Config = DEFAULT,
    taakat: dict[str, float] | None = None,
) -> tuple[list[str], list[str]]:
    """Kai effect ek saath - filter ki list aur wajahein.

    Kram apne aap theek ho jata hai. User chahe jis kram me maange,
    chain me wahi kram lagta hai jo awaaz ke liye theek hai - jaise
    speed badalna hamesha pehle, reverb hamesha baad me.
    """
    takrav_jaancho(naam_list)
    taakat = taakat or {}

    chune = sorted((lo(n) for n in naam_list), key=lambda e: (e.kram, e.naam))
    filters: list[str] = []
    notes: list[str] = []

    for e in chune:
        f = e.banao(m, config, taakat.get(e.naam, 1.0))
        if f:
            filters.append(f)
            notes.append(f"{e.emoji} {e.dikhao}")
    return filters, notes


def takrav_jaancho(naam_list: list[str]) -> None:
    """Do effect jo saath nahi chal sakte - pehle hi rok do.

    Jaise Nightcore (tez) aur Slowed (dheema) - dono ek saath lagane par
    nateeja bekaar hota hai, aur user ko samajh nahi aata ki kya hua.
    Saaf galti batana behtar hai.
    """
    chune = [lo(n) for n in naam_list]
    naams = {e.naam for e in chune}
    for e in chune:
        for t in e.takrav:
            if t in naams:
                a, b = lo(e.naam), lo(t)
                raise InvalidPreset(
                    f"{a.dikhao} aur {b.dikhao} saath nahi chal sakte - "
                    f"ek hi chuniye"
                )


def soochi() -> str:
    """Sab effect ek nazar me - /studio wale menu ke liye."""
    lines = []
    for e in sab():
        bhari = " (bhari)" if e.bhari else ""
        lines.append(f"{e.emoji} {e.dikhao}{bhari} - {e.kya_karta_hai}")
    return "\n".join(lines)
