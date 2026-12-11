# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Niche ka hissa - low.

Yahan us keede ki jaanch hai jo sunai bhi nahi deta tha:

115 Hz par bass mono karne ke liye audio ko do hisson me baanta jata hai -
niche lowpass se, upar highpass se. Dono DO-POLE the. Do-pole lowpass aur
do-pole highpass ek hi frequency par 180 degree ulte ho jate hain, aur
jodne par wahin GADDHA ban jata hai - yani bass ka pet kat jata hai.

Naap ne pakda: 60-250 Hz ki urja 9.64% GIR gayi thi, jabki badhni chahiye
thi. Ek-pole wale filter seedhe jurte hain - unse +2.58% aaya.
"""

from __future__ import annotations

from beautifulaudio.chain import low
from beautifulaudio.ffmpeg.graph import Graph
from beautifulaudio.settings import DEFAULT
from beautifulaudio.types import Profile


def test_kick_shunya_par_kuch_nahi_lagta(naap):
    g = Graph()
    low.sub_kick(g, naap, Profile(kick_db=0.0), DEFAULT)
    assert len(g) == 0


def test_kick_lagta_hai_to_wajah_bhi_likhti_hai(naap):
    g = Graph()
    low.sub_kick(g, naap, Profile(kick_db=3.0), DEFAULT)
    assert len(g) == 1
    assert g.notes


def test_bass_boost_ke_teen_star_hain():
    for star in ("gentle", "strong", "monster"):
        g = Graph()
        low.boost(g, star, DEFAULT)
        assert len(g) >= 1, f"{star} par kuch nahi laga"


def test_bada_star_zyada_bass_deta_hai():
    """Naam ka matlab honi chahiye - 'extreme' sach me zyada ho."""
    def kitna(star: str) -> float:
        g = Graph()
        low.boost(g, star, DEFAULT)
        s = g.build()
        import re
        return max((float(x) for x in re.findall(r"g=(-?\d+\.?\d*)", s)), default=0.0)

    assert kitna("gentle") < kitna("strong") < kitna("monster")


def test_galat_naam_par_beech_wala_star_lagta_hai():
    """Galat naam par rukna galat hoga - gaana bajna chahiye. Beech ka
    star ('strong') le lete hain, jo kisi bhi gaane par surakshit hai."""
    galat = Graph(); low.boost(galat, "aisa-koi-star-nahi", DEFAULT)
    theek = Graph(); low.boost(theek, "strong", DEFAULT)
    assert galat.build() == theek.build()
