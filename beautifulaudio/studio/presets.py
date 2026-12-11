# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Taiyar jodiyan, aur user ki apni sahejhi hui.

Do tarah ke preset hain:

  BANE BANAYE - jo engine ke saath aate hain. Ye wo jodiyan hain jo
  sach me achhi lagti hain, aur inhe banane me soch lagi hai. User ko
  "Party" dabana aasan hai, bajaye khud DJ Party + Bass + Wide chunne ke.

  APNE - jo user khud banata hai aur naam de deta hai. Ye engine ke
  andar nahi rakhe jate - unhe kahin aur sahejhna hota hai (MongoDB me,
  group ke saath). Yahan sirf unhe banane aur padhne ka tarika hai.

Preset me taakat bhi hoti hai, sirf naam nahi. "Party" me bass poora hai
par 8D halka - kyunki dono poore karne par ek dusre ko kha jate hain.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ..errors import InvalidPreset
from .conflicts import jaancho
from .rack import hai_kya, lo


@dataclass(slots=True)
class Preset:
    """Effect ki ek jodi, naam aur taakat ke saath."""

    naam: str
    dikhao: str
    emoji: str
    effects: list[str]
    taakat: dict[str, float] = field(default_factory=dict)
    kya_hai: str = ""

    def jaancho(self) -> None:
        """Preset theek hai ya nahi - banate waqt hi pakad lo."""
        for e in self.effects:
            if not hai_kya(e):
                raise InvalidPreset(f"preset '{self.naam}' me '{e}' naam ka koi effect nahi hai")
        jaancho(self.effects)

    def to_dict(self) -> dict:
        return {
            "naam": self.naam, "dikhao": self.dikhao, "emoji": self.emoji,
            "effects": list(self.effects), "taakat": dict(self.taakat),
            "kya_hai": self.kya_hai,
        }

    @classmethod
    def from_dict(cls, raw: dict) -> "Preset":
        p = cls(
            naam=raw["naam"],
            dikhao=raw.get("dikhao", raw["naam"]),
            emoji=raw.get("emoji", "🎛"),
            effects=list(raw.get("effects", [])),
            taakat=dict(raw.get("taakat", {})),
            kya_hai=raw.get("kya_hai", ""),
        )
        p.jaancho()
        return p


# ---- bane banaye preset ---------------------------------------------------
# In jodiyon me taakat soch kar rakhi hai. Sab poore par lagane se wo ek
# dusre ko kha jate hain - jaise bass poora aur 8D poora saath me.

BANE_BANAYE: dict[str, Preset] = {}


def _jodo(p: Preset) -> None:
    BANE_BANAYE[p.naam] = p


_jodo(Preset(
    "party", "Party", "🎉",
    ["dj_party", "bass_strong"],
    {"dj_party": 1.0, "bass_strong": 0.85},
    "club jaisa - dhadakti awaaz aur tagda bass",
))

_jodo(Preset(
    "club", "Club Night", "🔊",
    ["dj_special", "bass_monster"],
    {"dj_special": 0.9, "bass_monster": 0.75},
    "build-up, drop aur sabse bhaari bass",
))

_jodo(Preset(
    "chill", "Chill", "🌙",
    ["slowed", "reverb"],
    {"slowed": 0.8, "reverb": 0.9},
    "dheema aur goonjdar - raat ke liye",
))

_jodo(Preset(
    "retro", "Retro", "📼",
    ["lofi", "echo"],
    {"lofi": 0.85, "echo": 0.5},
    "purane tape jaisa garam rang",
))

_jodo(Preset(
    "clear", "Crystal Clear", "💎",
    ["vocal", "crisp"],
    {"vocal": 0.9, "crisp": 0.7},
    "gayak aage, awaaz saaf - par chubhan ke bina",
))

_jodo(Preset(
    "cinema", "Cinema", "🎬",
    ["hall", "wide", "bass"],
    {"hall": 0.8, "wide": 0.7, "bass": 0.6},
    "bada hall, failee hui awaaz",
))

_jodo(Preset(
    "headphone", "Headphone", "🎧",
    ["8d", "bass"],
    {"8d": 0.9, "bass": 0.7},
    "sirf headphone par - awaaz sir ke chaaron taraf",
))


def lo_preset(naam: str) -> Preset:
    p = BANE_BANAYE.get(naam.lower().strip())
    if not p:
        maujood = ", ".join(sorted(BANE_BANAYE))
        raise InvalidPreset(f"'{naam}' naam ka koi preset nahi hai. Hain: {maujood}")
    return p


def sab_preset() -> list[Preset]:
    return list(BANE_BANAYE.values())


def apna_banao(
    naam: str,
    effects: list[str],
    *,
    dikhao: str | None = None,
    emoji: str = "🎛",
    taakat: dict[str, float] | None = None,
) -> Preset:
    """User ka apna preset.

    Banate waqt hi jaanch leta hai - takrav ya galat naam ho to abhi
    galti dega, baad me gaana bajte waqt nahi.
    """
    p = Preset(
        naam=naam.lower().strip(),
        dikhao=dikhao or naam,
        emoji=emoji,
        effects=[e.lower().strip() for e in effects],
        taakat=taakat or {},
        kya_hai="apna banaya hua",
    )
    p.jaancho()
    return p


def soochi() -> str:
    """Sab preset ek nazar me - menu ke liye."""
    lines = []
    for p in sab_preset():
        kya = " · ".join(lo(e).dikhao for e in p.effects)
        lines.append(f"{p.emoji} {p.dikhao} - {p.kya_hai}\n    ({kya})")
    return "\n".join(lines)
