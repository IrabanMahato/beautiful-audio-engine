# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Naap kahan rakhi jaye - uska saanjha dhaancha.

Teen jagah ho sakti hai:

  ram/    - bajte waqt memory me. Sabse tez, par bot band hote hi gayab.
  disk/   - file me. Bina MongoDB ke kaam chalane ke liye.
  mongo/  - MongoDB me. Yahi asli ghar hai.

Teeno ek hi shakal rakhte hain, isliye engine ko farak nahi padta ki
niche kaun hai. Bot MongoDB deta hai, koi aur sirf file se kaam chalata
hai - dono chalte hain.

Ek cheez sab me saanjhi hai: SCHEMA ka dhyan. Har naap ke saath uska
version likha jata hai. Jab kabhi naapne ka tarika badle, purani naapein
apne aap bekaar maan li jaati hain aur wo gaane dobara nap jate hain.
Baki ko haath nahi lagta.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from ..types import Measurement
from ..version import MEASUREMENT_SCHEMA


class Yaad(ABC):
    """Naap rakhne wale ka saanjha dhaancha."""

    @abstractmethod
    async def lo(self, chaabi: str) -> Measurement | None:
        """Ek gaane ki naap - ya None agar nahi hai."""

    @abstractmethod
    async def rakho(self, chaabi: str, naap: Measurement) -> None:
        """Naap jama karo."""

    @abstractmethod
    async def hatao(self, chaabi: str) -> bool:
        """Ek naap mitao. True agar sach me kuch tha."""

    @abstractmethod
    async def ginti(self) -> int:
        """Kitni naapein jama hain."""

    async def band_karo(self) -> None:
        """Jo kholna tha use band karna - zyadatar kuch nahi."""
        return None

    # ---- saanjhe kaam, sab ke liye ek jaise ----

    def taza_hai(self, naap: Measurement | None) -> bool:
        """Ye naap abhi kaam ki hai?

        Purane tarike se napi hui naap bekaar hai - uske number naye
        tarike se mel nahi khayenge. Use phenkna hi theek hai.
        """
        if naap is None:
            return False
        return naap.schema >= MEASUREMENT_SCHEMA

    async def lo_ya_napo(self, chaabi: str, napne_wala) -> Measurement:
        """Jama hui naap lo, warna napo aur jama kar lo.

        Yahi wo tarika hai jo bulane wala sabse zyada istemal karega.
        'napne_wala' ek async function hona chahiye jo Measurement de.
        """
        purani = await self.lo(chaabi)
        if self.taza_hai(purani):
            return purani          # type: ignore[return-value]

        nayi = await napne_wala()
        await self.rakho(chaabi, nayi)
        return nayi


def video_chaabi(video_id: str) -> str:
    """YouTube video ki pehchan se chaabi.

    URL par bharosa nahi kiya ja sakta - wo har baar badal jata hai aur
    usme signature wagairah lage hote hain. Video id hi sthir hai, aur
    wahi dono jagah ek jaisi rehti hai.
    """
    return f"yt:{video_id.strip()}"


def file_chaabi(path: str, size: int, mtime: float) -> str:
    """Local file ki chaabi - naam, size aur waqt milakar.

    Sirf naam kaafi nahi: wahi naam badli hui file ko bhi mil sakta hai.
    Size aur waqt milane se badli hui file apne aap nayi maani jaati hai.
    """
    import hashlib
    kachcha = f"{path}:{size}:{int(mtime)}"
    return "file:" + hashlib.sha256(kachcha.encode()).hexdigest()[:20]
