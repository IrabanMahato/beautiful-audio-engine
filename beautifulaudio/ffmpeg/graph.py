# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Filter ki maala banane wala.

ffmpeg ka filter graph ek lambi string hoti hai jisme comma se filter jude
hote hain. Use haath se jodna bada jaal hai - ek comma idhar-udhar aur poora
graph toot jata hai, aur ffmpeg ki galti padhkar samajh nahi aata ki kahan.

Isliye yahan ek chhota sa saathi hai. Filter jodte jao, aakhir me string
maang lo. Khali filter apne aap gir jate hain, taki "kuch nahi lagana hai"
likhne ke liye har jagah if na lagana pade.
"""

from __future__ import annotations

from ..errors import FilterMissing


def q(value: str) -> str:
    """Filter ki keemat me agar ':' ya ',' ho to use bachana padta hai.

    Bina iske "aecho=0.8:0.9:1000:0.3" jaisi cheez andar ja kar graph tod
    deti hai, kyunki ffmpeg usme apna separator dhundh leta hai.
    """
    out = []
    for ch in value:
        if ch in "\\'[],;:=":
            out.append("\\" + ch)
        else:
            out.append(ch)
    return "".join(out)


class Graph:
    """Ek seedhi maala - audio ek filter se dusre me behti hai."""

    __slots__ = ("_links", "_notes")

    def __init__(self) -> None:
        self._links: list[str] = []
        self._notes: list[str] = []

    def add(self, filt: str | None, why: str | None = None) -> Graph:
        """Ek filter jodo. None ya khali ho to kuch nahi hota.

        Yahi 'khali to chhod do' wala bartav poore code se if hata deta hai.
        """
        if filt:
            self._links.append(filt)
            if why:
                self._notes.append(why)
        return self

    def extend(self, filts: list[str] | None) -> Graph:
        for f in filts or []:
            self.add(f)
        return self

    def eq(self, freq: float, gain_db: float, width_q: float = 1.0,
           why: str | None = None) -> Graph:
        """Ek ghanti (bell) EQ. 0 dB ho to kuch nahi jodta."""
        if abs(gain_db) < 0.05:
            return self
        return self.add(
            f"equalizer=f={freq:g}:t=q:w={width_q:g}:g={gain_db:.2f}", why
        )

    def highpass(self, freq: float, poles: int = 2, why: str | None = None) -> Graph:
        return self.add(f"highpass=f={freq:g}:p={poles}", why)

    def lowpass(self, freq: float, poles: int = 1, why: str | None = None) -> Graph:
        return self.add(f"lowpass=f={freq:g}:p={poles}", why)

    def volume(self, db: float, why: str | None = None) -> Graph:
        if abs(db) < 0.02:
            return self
        return self.add(f"volume={db:.2f}dB", why)

    def build(self) -> str:
        """Poori maala ek string me. Khali ho to seedha pass-through."""
        if not self._links:
            return "anull"
        return ",".join(self._links)

    @property
    def notes(self) -> list[str]:
        return list(self._notes)

    def __len__(self) -> int:
        return len(self._links)

    def __bool__(self) -> bool:
        return bool(self._links)

    def __repr__(self) -> str:
        return f"<Graph {len(self._links)} filters>"


# ffmpeg ke har build me har filter nahi hota. Purane build me asubboost
# nahi milta, kahin rubberband nahi hota. Engine ko peechhe hatna aata hai,
# par uske liye pehle jaanna padta hai ki kya maujood hai.
_MILE: dict[str, bool] = {}


def yaad_rakho(name: str, hai: bool) -> None:
    _MILE[name] = hai


def hai_kya(name: str) -> bool | None:
    """True/False, ya None agar abhi tak jaancha hi nahi."""
    return _MILE.get(name)


def chahiye(name: str) -> None:
    """Zaruri filter na ho to saaf galti - andar ja kar tootne se behtar."""
    if _MILE.get(name) is False:
        raise FilterMissing(name)
