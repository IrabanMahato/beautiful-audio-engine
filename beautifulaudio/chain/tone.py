# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Sudhaar wali EQ - aur yahi wo jagah hai jahan "softness" tay hoti hai.

Zyadatar music bot gaane ko "tez aur chamakdaar" banane ke chakkar me
2-5 kHz chadha dete hain. Pehle minute me acha lagta hai. Das minute me
kaan dukhne lagte hain, aur sunne wala volume kam kar deta hai - yani
jo zor badhane ki koshish thi wo ulti padti hai.

Hamara tarika ulta hai:

  - Chubhan ke ilake (2-5 kHz) me CHADHATE NAHI, halka DABATE hain
  - Chamak bahut upar se laate hain (11 kHz), jahan khulapan hota hai,
    chubhan nahi
  - 260 Hz ke aas-paas ki gandlahat hatate hain, jisse awaaz saaf hoti hai
    bina kuch chadhaye

Nateeja: awaaz khuli aur saaf lagti hai, par thakati nahi.
"""

from __future__ import annotations

from ..settings import DEFAULT, Config
from ..types import Measurement, Profile
from ..ffmpeg.graph import Graph


def lagao(g: Graph, m: Measurement, p: Profile, config: Config = DEFAULT) -> Graph:
    s = config.softness

    # --- gandlahat (mud) ---
    # 250-300 Hz me zyadatar gaano me ek bhari si parat hoti hai jo awaaz
    # ko dabba-band bana deti hai. Thoda sa dabane se gaana khul jata hai
    # - aur ye "chamak badhane" se kahin behtar tarika hai, kyunki isme
    # kuch chadhaya hi nahi gaya.
    mud_db = -1.3
    if m.spectrum.centroid_hz < 1400:        # pehle se bhaari gaana
        mud_db = -2.0
    g.eq(260.0, mud_db, width_q=1.2, why=f"gandlahat {mud_db} dB ghatai 260 Hz par")

    # --- chubhan ka ilaka ---
    # Yahan kabhi nahi chadhate. Jo gaana pehle se chamakdaar hai usme
    # thoda zyada dabate hain.
    beech = (s.harsh_lo_hz + s.harsh_hi_hz) / 2.0
    harsh = s.harsh_cut_db
    if m.spectrum.centroid_hz > 3000:
        harsh *= 1.5
    g.eq(beech, harsh, width_q=1.6,
         why=f"chubhan ka ilaka {harsh:.1f} dB dabaya ({beech/1000:.1f} kHz)")

    # --- upar ki hawa ---
    # Chamak yahan se aati hai. 11 kHz par kaan ko khulapan mehsoos hota
    # hai, chubhan nahi. Aur ye tabhi lagta hai jab source me wahan kuch
    # ho - warna sirf shor uthega.
    if p.air_db > 0:
        g.eq(s.air_hz, p.air_db, width_q=0.7,
             why=f"hawa +{p.air_db} dB {s.air_hz/1000:.0f} kHz par")

    # --- upar ki hiss ---
    # Opus 15.5 kHz ke upar waise bhi kuch nahi bhejta. Use pehle hi kaat
    # dene se encoder ke paas asli awaaz ke liye zyada bits bachte hain.
    g.lowpass(15500.0, poles=1, why="15.5 kHz se upar kaata (Opus wahan bhejta hi nahi)")

    return g
