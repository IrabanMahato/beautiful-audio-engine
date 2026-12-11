# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Do parat ek saath - memory upar, asli ghar niche.

Yahi wo cheez hai jo aapne "kidnap" kehkar samjhai thi:

    gaana bajne laga   -> naap MongoDB se uthakar memory me
    gaana chal raha    -> har baar memory se, turant
    gaana khatam       -> memory se hat gayi
    MongoDB me         -> waise hi padi rehti hai, agli baar ke liye

Bina memory wali parat ke har sawal MongoDB tak jata - aur ek gaane ke
dauraan wo kai baar poochha jata hai (chain banate waqt, effect badalte
waqt, report banate waqt).
"""

from __future__ import annotations

from ..settings import DEFAULT, Config
from ..types import Measurement
from .base import Yaad
from .disk import DiskYaad
from .mongo import MongoNahiHai, MongoYaad
from .ram import RamYaad


class DoParat(Yaad):
    """Memory + asli ghar."""

    __slots__ = ("_ram", "_ghar")

    def __init__(self, ghar: Yaad, *, ram: RamYaad | None = None) -> None:
        self._ram = ram or RamYaad()
        self._ghar = ghar

    async def lo(self, chaabi: str) -> Measurement | None:
        naap = await self._ram.lo(chaabi)
        if naap is not None:
            return naap

        naap = await self._ghar.lo(chaabi)
        if naap is not None:
            # Memory me rakh lo - is gaane ke dauraan phir poochha jayega
            await self._ram.rakho(chaabi, naap)
        return naap

    async def rakho(self, chaabi: str, naap: Measurement) -> None:
        # Dono jagah. Pehle asli ghar - agar wahan dikkat ho to memory me
        # bhi na rakhein, warna lagega ki jama ho gayi aur restart par
        # gayab mil jayegi.
        await self._ghar.rakho(chaabi, naap)
        await self._ram.rakho(chaabi, naap)

    async def hatao(self, chaabi: str) -> bool:
        a = await self._ram.hatao(chaabi)
        b = await self._ghar.hatao(chaabi)
        return a or b

    async def ginti(self) -> int:
        return await self._ghar.ginti()

    async def band_karo(self) -> None:
        await self._ghar.band_karo()

    def chhodo(self, chaabi: str) -> None:
        """Gaana khatam - memory se hata do, ghar me rehne do."""
        self._ram._jama.pop(chaabi, None)
        self._ram._chhua.pop(chaabi, None)

    @property
    def ram(self) -> RamYaad:
        return self._ram

    @property
    def ghar(self) -> Yaad:
        return self._ghar

    def __repr__(self) -> str:
        return f"<DoParat ram={self._ram!r} ghar={self._ghar!r}>"


def banao(config: Config = DEFAULT, *, mongo_uri: str | None = None) -> DoParat:
    """Yaad khadi karo - URI mile to MongoDB, warna file.

    URI bulane wale se aata hai (bot ke config se). Library me kabhi koi
    asli URI nahi likha jata.
    """
    uri = mongo_uri if mongo_uri is not None else config.mongo_uri
    if uri:
        try:
            return DoParat(MongoYaad(uri, config=config))
        except MongoNahiHai:
            # pymongo nahi hai - file se kaam chalega. Ye rukne ki wajah
            # nahi hai; naap phir bhi jama hoti rahegi.
            pass
    return DoParat(DiskYaad(config=config))
