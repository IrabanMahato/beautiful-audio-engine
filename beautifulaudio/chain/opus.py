# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Telegram ke codec ki bhharpai - pehle se.

Telegram voice chat Opus istemal karta hai. Hamari saari mehnat Opus se
hokar hi sunne wale tak pahunchti hai, isliye uski aadaton ka khayal
rakhna zaruri hai.

Opus kya karta hai:

  1. 15-16 kHz se upar lagbhag kuch nahi bhejta. Wahan ki awaaz par bits
     kharch karna bekaar hai - wo bits agar asli awaaz par lagte to
     nateeja behtar hota.

  2. True peak thoda upar chadha deta hai. Encode-decode ke baad choti
     wahan nahi rehti jahan hum chhod kar aaye the - isliye -1 dBTP par
     chhodne par wo paar ho jati hai, aur wahi "fati hui" awaaz sunai
     deti hai jo logon ko samajh nahi aati.

  3. Bahut sankri ya bahut chaudi stereo par kharab karta hai - uska
     stereo coding beech wali chaudai par sabse achcha kaam karta hai.

Isliye hum -2 dBTP par rukte hain, 15.5 kHz par kaat dete hain, aur
chaudai sambhal kar badhate hain. Teeno kaam chain me alag-alag jagah
hote hain - yahan sirf wo hai jo khaas Opus ke liye hai.
"""

from __future__ import annotations

from ..settings import DEFAULT, Config
from ..types import Measurement
from ..ffmpeg.graph import Graph

# Opus isse upar lagbhag kuch nahi bhejta
OPUS_TOP_HZ = 15500.0


def taiyar_karo(g: Graph, m: Measurement, config: Config = DEFAULT) -> Graph:
    """Opus ke liye awaaz taiyar karna.

    Upar kaatna tone.py me ho chuka hota hai. Yahan sirf wo bacha hua kaam
    hai jo khaas codec ke liye hai.
    """
    # Opus 48 kHz par hi chalta hai. Kisi aur rate par dena matlab Telegram
    # ko ek aur resample karwana - aur wo resample hamare bas me nahi hota.
    if m.sample_rate not in (48000, 24000, 16000, 12000, 8000):
        g._notes.append(
            f"source {m.sample_rate} Hz par hai - 48 kHz par laaya "
            f"(Opus wahi samajhta hai)"
        )
    return g


def headroom_kitna(config: Config = DEFAULT) -> float:
    """Opus ke liye kitni jagah chhodni hai.

    -2 dBTP, -1 nahi. Ek extra dB khaas isi ke liye hai: encode ke baad
    choti thodi upar chadh jati hai, aur -1 par chhodne se wo chhat paar
    kar jati hai.
    """
    return config.targets.true_peak_dbtp


def kya_bitrate_kam_hai(m: Measurement) -> bool:
    """Source itna ghatiya hai ki Opus ke baad aur bura lagega?

    Do baar lossy encode hone ko "generation loss" kehte hain. Ghatiya
    source + Opus = saaf sunai dene wala nuksaan. Aise me halka denoise
    aur upar kam chhedchhad behtar rehti hai.
    """
    return m.spectrum.bandwidth_hz < 14000.0
