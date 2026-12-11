# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Bajte waqt memory me - "kidnap" wala hissa.

Gaana bajna shuru hota hai to uski naap MongoDB se uthakar yahan rakh
dete hain. Gaana khatam, yahan se hat gayi. MongoDB me wo waise hi padi
rehti hai, agli baar ke liye.

Fayda: ek gaane ke dauraan naap kai baar chahiye hoti hai - chain banate
waqt, effect badalte waqt, report banate waqt. Har baar MongoDB se
poochhna bekaar hai. Memory se turant milti hai.

Jagah ki fikr: ek naap lagbhag 535 byte ki hai. Sau gaane bhi 55 KB me
aa jate hain - kuch nahi. Phir bhi ek seema rakhi hai, kyunki bina seema
ke cheezein dhire-dhire badhti rehti hain aur mahinon baad pata chalta
hai.

Seema par pahunchne par sabse purana nikalta hai (LRU). Python ka dict
apne aap kram yaad rakhta hai, isliye alag se kuch nahi chahiye.
"""

from __future__ import annotations

import time

from ..types import Measurement
from .base import Yaad

# Itne gaane memory me - 400 x 535 byte = lagbhag 210 KB. Kuch bhi nahi.
HAD = 400


class RamYaad(Yaad):
    """Memory me rakhne wala - sabse tez, par bot band hote hi khali."""

    __slots__ = ("_jama", "_chhua", "_had", "_mile", "_nahi_mile")

    def __init__(self, had: int = HAD) -> None:
        self._jama: dict[str, Measurement] = {}
        self._chhua: dict[str, float] = {}
        self._had = had
        self._mile = 0
        self._nahi_mile = 0

    async def lo(self, chaabi: str) -> Measurement | None:
        naap = self._jama.get(chaabi)
        if naap is None:
            self._nahi_mile += 1
            return None
        self._mile += 1
        self._chhua[chaabi] = time.monotonic()
        return naap

    async def rakho(self, chaabi: str, naap: Measurement) -> None:
        self._jama[chaabi] = naap
        self._chhua[chaabi] = time.monotonic()
        self._safai()

    async def hatao(self, chaabi: str) -> bool:
        self._chhua.pop(chaabi, None)
        return self._jama.pop(chaabi, None) is not None

    async def ginti(self) -> int:
        return len(self._jama)

    def _safai(self) -> None:
        """Seema paar ho to sabse purane nikalo."""
        while len(self._jama) > self._had:
            # Sabse purana chhua hua
            sabse_purana = min(self._chhua, key=self._chhua.get)  # type: ignore[arg-type]
            self._jama.pop(sabse_purana, None)
            self._chhua.pop(sabse_purana, None)

    def khali_karo(self) -> None:
        self._jama.clear()
        self._chhua.clear()

    @property
    def hit_rate(self) -> float:
        """Kitni baar yahin se mil gayi - 0 se 1 ke beech.

        Ye number batata hai ki memory wali parat kaam kar rahi hai ya
        nahi. Bahut kam ho to ya to seema chhoti hai ya gaane dohraye hi
        nahi ja rahe.
        """
        kul = self._mile + self._nahi_mile
        return self._mile / kul if kul else 0.0

    def __repr__(self) -> str:
        return (
            f"<RamYaad {len(self._jama)}/{self._had} "
            f"hit {self.hit_rate * 100:.0f}%>"
        )
