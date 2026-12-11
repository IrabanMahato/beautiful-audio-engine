# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Niche ka hissa - sub-kick, bass boost, aur mono rakhna.

Teen alag kaam hain yahan:

  sub_kick()   - har gaane par, gaane ke apne bass ko dekh kar. Jisme
                 pehle se bharpoor sub hai usme kuch nahi.

  boost()      - user ne maanga tab. Teen star - halka, tagda, rakshasi.

  mono_niche() - 115 Hz se niche dono taraf ek jaisa. Ye chhoti si cheez
                 lagti hai par sabse zyada farak isi se padta hai, kyunki
                 phone ka speaker mono hota hai - aur wahin log sunte hain.
"""

from __future__ import annotations

from ..settings import DEFAULT, Config
from ..types import Measurement, Profile
from ..ffmpeg.graph import Graph
from ..ffmpeg import detect


def sub_kick(g: Graph, m: Measurement, p: Profile, config: Config = DEFAULT) -> Graph:
    """Gaane ke apne sub ko dekh kar utna hi kick dena.

    Purane engine me kick lagbhag har gaane par ek jaisa lagta tha. Galat
    hai: jis gaane me pehle se bharpoor bass hai, usme aur dalne se wo
    gaadha aur ghut-ta hua lagta hai. Jisme bilkul nahi hai, use chahiye.
    """
    if p.kick_db <= 0.05:
        return g
    b = config.bass
    # w=1.1 - itni chaudi ki sach me mehsoos ho, itni sakri ki 100 Hz wale
    # ilake ko na chhue (wahan chhune se awaaz bhaari-bhaari lagti hai)
    g.eq(b.kick_hz, p.kick_db, width_q=1.1,
         why=f"sub-kick +{p.kick_db} dB {b.kick_hz:g} Hz par")
    return g


def mono_niche(g: Graph, config: Config = DEFAULT) -> Graph:
    """115 Hz se niche dono channel ek jaise kar do.

    Wajah: niche ki awaaz agar dono taraf alag ho, to mono me bajte hi
    wo ek dusre ko kaat deti hai aur bass gayab ho jata hai. Telegram
    voice chat me zyadatar log phone par sunte hain - aur phone ka
    speaker mono hota hai.

    Ye wahi tarika hai jo asli mastering studio me istemal hota hai, aur
    yahi purane karaoke ki sabse badi kami thi.
    """
    cut = config.bass.bass_mono_below_hz
    if not detect.hai("pan"):
        return g

    # Do raste: niche wala mono, upar wala jaisa hai waisa. Phir dono jod do.
    # asplit se do copy banti hain, phir alag-alag filter, phir amix.
    #
    # Note: ye ek chhota sa 'sub-graph' hai, isliye seedhi maala me nahi
    # aa sakta - alag se jodna padta hai. Builder ise sambhalta hai.
    g.add(
        f"asplit=2[lo_in][hi_in];"
        f"[lo_in]lowpass=f={cut:g}:p=2,pan=stereo|c0=0.5*c0+0.5*c1|c1=0.5*c0+0.5*c1[lo];"
        f"[hi_in]highpass=f={cut:g}:p=2[hi];"
        f"[lo][hi]amix=inputs=2:normalize=0",
        why=f"{cut:g} Hz se niche mono (phone ke speaker par bass bachane ke liye)",
    )
    return g


def boost(g: Graph, level: str = "strong", config: Config = DEFAULT) -> Graph:
    """Bass boost - naam ke layak.

    Purane engine me sirf +5.5 dB tha aur sunne me halka lagta tha. Teen
    cheezein milakar ab wo sach me mehsoos hota hai:

      1. asubboost - jo sub HAI HI NAHI use paida karta hai. Sirf jo hai
         use chadhane se un gaano me kuch nahi milta jinme sub hai hi nahi.
      2. do ghanti - 50 Hz (mehsoos) aur 95 Hz (sunai dene wala punch)
      3. peechhe limiter - taki zordaar lage, faate nahi

    Teesri sabse zaruri hai. Bina limiter ke zyada bass matlab fati awaaz.
    """
    b = config.bass
    gains = {"gentle": b.gentle_db, "strong": b.strong_db, "monster": b.monster_db}
    db = gains.get(level, b.strong_db)

    if detect.hai("asubboost"):
        # dry=1 asli awaaz poori rakhta hai, wet jitna sub paida karna hai.
        # cutoff=100 - usse upar chhedchhad nahi.
        # decay aur feedback milkar tay karte hain ki paida kiya hua sub
        # kitni der tikta hai. Zyada feedback par wo 'boom' me badal jata hai.
        # DHYAN: wet 0 se 1 ke beech hi chalta hai. Pehle monster par 1.30
        # likha tha - aur ffmpeg poore filter_complex ko "Numerical result
        # out of range" keh kar thukra deta tha. Yani monster bass kabhi
        # chala hi nahi; gaana bilkul nahi bajta tha. Jaanch me bhi ye
        # chhupa raha, kyunki jaanch 'strong' par hoti thi.
        #
        # Isliye wet poora 1.0 par rokte hain, aur monster ki extra taakat
        # EQ se aati hai (monster_db strong_db se zyada hai).
        wet = {"gentle": 0.55, "strong": 0.95, "monster": 1.0}.get(level, 0.95)
        g.add(f"asubboost=dry=1:wet={wet}:decay=0.68:feedback=0.80:cutoff=100:slope=0.6:delay=20",
              why=f"asubboost ({level}) - sub paida kiya")
    else:
        g._notes.append("asubboost nahi hai - sirf EQ se bass badhaya")

    g.eq(50.0, db * 0.75, width_q=0.9, why=f"bass +{db*0.75:.1f} dB 50 Hz par")
    g.eq(95.0, db * 0.30, width_q=1.3, why=f"punch +{db*0.30:.1f} dB 95 Hz par")

    # Bass badhate hi gaana chhat se takrane lagta hai. Thoda pehle hi
    # niche le aate hain - limiter ko phir bhi kaam milega, par wo
    # pisne ki jagah sirf sambhalne ka kaam karega.
    g.volume(-db * 0.35, why="bass ke badle thoda headroom banaya")
    return g
