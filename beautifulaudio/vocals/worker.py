# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Alag karne ki kataar - ek baar me ek hi gaana.

Demucs CPU kha jata hai. Agar do gaane saath me alag karne lagein, to
bajta hua gaana atakne lagega - aur sunne wale ko lagega bot kharab hai.

Isliye kataar. Jo pehle maanga wo pehle, aur ek baar me ek hi.

DO JAGAH DHYAN DIYA GAYA HAI:

  1. EK HI GAANA DO BAAR NA BANE
     Do group ek hi gaana karaoke par lagayein, to dono alag-alag kaam
     shuru kar denge. Yahan aisa nahi hota - doosra pehle wale ka intezar
     karta hai aur wahi nateeja le leta hai.

  2. KATAAR BE-HISAAB NA BADHE
     Agar bees log ek saath karaoke maangein, to bees kaam kataar me lag
     jayenge aur aakhri wale ko aadha ghanta lagega. Us se behtar hai
     saaf mana kar dena - "abhi bheed hai, thodi der baad".
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field

from ..errors import BeautifulAudioError
from ..settings import DEFAULT, Config
from . import neural


class KataarBhari(BeautifulAudioError):
    """Kataar bhar chuki hai - abhi aur kaam nahi liye ja sakte."""


@dataclass(slots=True)
class Haal:
    """Kataar ka haal - user ko dikhane ke liye."""

    chal_raha: str | None = None
    kataar_me: int = 0
    poore_hue: int = 0
    kul_samay: float = 0.0

    @property
    def ausat_samay(self) -> float:
        """Ek gaane me ausatan kitna lagta hai - andaza batane ke liye."""
        return self.kul_samay / self.poore_hue if self.poore_hue else 45.0


@dataclass
class Kataar:
    """Alag karne ki kataar."""

    config: Config = field(default_factory=lambda: DEFAULT)
    max_kataar: int = 8

    _lock: asyncio.Lock = field(default_factory=asyncio.Lock, init=False)
    _chal_rahe: dict[str, asyncio.Future] = field(default_factory=dict, init=False)
    _haal: Haal = field(default_factory=Haal, init=False)

    @property
    def haal(self) -> Haal:
        self._haal.kataar_me = len(self._chal_rahe)
        return self._haal

    async def alag_karo(
        self,
        source: str,
        *,
        model: str = neural.MODEL,
        timeout: float = 600.0,
    ) -> str:
        """Gaana alag karo - kataar me lagkar."""

        # Pehle se ho chuka ho to kataar me lagne ki zarurat hi nahi
        purana = neural.pehle_se_hai(source, self.config, model)
        if purana:
            return purana

        chaabi = neural._chaabi(source, model)

        # Yahi gaana koi aur pehle se bana raha hai? To uska intezar karo.
        # Dobara banane ka koi matlab nahi - CPU dugna khayega aur
        # nateeja wahi aayega.
        async with self._lock:
            chal_raha = self._chal_rahe.get(chaabi)
            if chal_raha is not None:
                pehle_se = True
            else:
                if len(self._chal_rahe) >= self.max_kataar:
                    raise KataarBhari(
                        f"abhi {len(self._chal_rahe)} gaane kataar me hain - "
                        f"thodi der baad koshish kijiye"
                    )
                chal_raha = asyncio.get_running_loop().create_future()
                # Agar kaam fail ho aur koi intezar na kar raha ho, to
                # Python "Future exception was never retrieved" ki
                # shikayat karta hai aur stack trace log me gir jata hai.
                # Ye callback use chupchap utha leta hai. Jo sach me
                # intezar kar rahe hain unhe galti phir bhi milti hai.
                chal_raha.add_done_callback(
                    lambda f: None if f.cancelled() else f.exception()
                )
                self._chal_rahe[chaabi] = chal_raha
                pehle_se = False

        if pehle_se:
            # Koi aur bana raha hai - uska nateeja le lo
            return await chal_raha

        # Ab hum bana rahe hain
        t0 = time.monotonic()
        try:
            self._haal.chal_raha = chaabi
            jagah = await neural.alag_karo(
                source, config=self.config, model=model, timeout=timeout
            )
        except BaseException as e:
            if not chal_raha.done():
                chal_raha.set_exception(e)
            raise
        else:
            if not chal_raha.done():
                chal_raha.set_result(jagah)
            self._haal.poore_hue += 1
            self._haal.kul_samay += time.monotonic() - t0
            return jagah
        finally:
            self._haal.chal_raha = None
            async with self._lock:
                self._chal_rahe.pop(chaabi, None)

    def kitna_intezar(self) -> float:
        """Abhi maangne par kitna intezar karna padega - andaza, second me."""
        return len(self._chal_rahe) * self._haal.ausat_samay


# Poore engine ke liye ek hi kataar. Alag-alag kataar banane ka matlab
# hoga ki ek baar me ek hi gaana wali baat toot jayegi.
_kataar: Kataar | None = None


def kataar(config: Config = DEFAULT) -> Kataar:
    global _kataar
    if _kataar is None:
        _kataar = Kataar(config=config)
    return _kataar
