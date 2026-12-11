# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Chain ka aakhri pehredaar - awaaz ko fatne se bachana.

Do parat hain, aur dono ka hona zaruri hai:

  1. SOFT SATURATION - chhat ke paas pahunchti awaaz ko GOL modna, kaatna
     nahi. Hard clip kaan ko kharash jaisa lagta hai kyunki wo achanak
     kona banata hai. tanh dhire-dhire modta hai - wahi "warm" ehsaas
     deta hai jo tape aur valve amp dete the.

  2. TRUE-PEAK LIMITER - jo phir bhi upar nikle use rokna. Ye zaruri hai
     kyunki do sample ke BEECH ki choti dikhti nahi, par Opus encode ke
     baad bahar aa jati hai aur wahin fati hui awaaz sunai deti hai.

Teekhapan ka aadha hissa isi jagah paida hota hai, isliye yahan sabse
zyada sambhal kar chalna padta hai.
"""

from __future__ import annotations

from ..settings import DEFAULT, Config
from ..ffmpeg.graph import Graph
from ..ffmpeg import detect


def soft_clip(g: Graph, amount: float = 1.0, config: Config = DEFAULT) -> Graph:
    """tanh se gol modna.

    Formula: tanh(x * drive) / tanh(drive)

    drive jitna zyada, utna jaldi modna shuru hota hai. 1.0 par ye
    lagbhag seedhi rekha hai aur sirf chhat ke paas kaam karta hai - yahi
    chahiye. 2.0 par awaaz par saaf rang chadhne lagta hai.

    Niche ki awaaz is se nahi guzarti - sirf upar wali, kyunki wahi chhat
    se takrati hai.
    """
    if not config.softness.soft_clip or amount <= 0:
        return g

    drive = 1.0 + 0.6 * amount
    g.add(
        f"aeval=tanh({drive:g}*val(ch))/{_tanh(drive):.6f}:c=same",
        why=f"soft saturation (drive {drive:.2f}) - kona nahi, gol mod",
    )
    return g


# Limiter ko kitne guna upar chalana hai. 4x par inter-sample choti
# lagbhag poori dikh jaati hai. 8x par farak 0.1 dB se kam rehta hai aur
# kharcha dugna - isliye 4x par ruke hain.
OVERSAMPLE = 4


def limiter(g: Graph, config: Config = DEFAULT, oversample: bool = True) -> Graph:
    """Aakhri rok - aur ye TRUE peak par rukta hai, sample peak par nahi.

    Ye farak samajhna zaruri hai, kyunki yahi wo jagah hai jahan zyadatar
    chain dhokha kha jati hain.

    alimiter sirf wahi chotiyan dekhta hai jo SAMPLE par baithi hain. Par
    do sample ke BEECH bhi choti hoti hai - use "inter-sample peak" kehte
    hain. Wo digital me dikhti nahi, par jaise hi awaaz analog banti hai
    (ya Opus encode hoti hai), wo bahar aa jati hai.

    Nateeja: -2.0 par limit lagane par bhi asli true peak -1.5 nikal aata
    hai, aur Opus ke baad wo chhat paar kar jati hai. Wahi "fati hui"
    awaaz sunai deti hai jiska karan kisi ko samajh nahi aata.

    Ilaj: limiter ko 4 guna upar ki rate par chalao. Us rate par beech
    wali chotiyan asli sample ban jaati hain aur limiter unhe dekh leta
    hai. Kaam ke baad wapas 48 kHz par le aate hain.

    Kharcha: limiter ke hisse me 4 guna. Poori chain ka nahi - sirf isi ka.
    """
    if not detect.hai("alimiter"):
        g._notes.append("alimiter nahi hai - sirf soft clip par bharosa")
        return g

    # Chhat Opus ke liye ek dB niche. Wajah settings.py me
    # codec_headroom_db ke paas likhi hai - encode khud peak chadha deta
    # hai, aur hamari chhat sunne wale tak pahunchni chahiye, limiter tak
    # nahi.
    chhat_db = config.targets.true_peak_dbtp - config.targets.codec_headroom_db
    ceiling = 10 ** (chhat_db / 20.0)
    lim = (
        f"alimiter="
        f"level_in=1:"
        f"level_out=1:"
        f"limit={ceiling:.6f}:"
        f"attack=5:"          # itna ki choti pakad le, itna nahi ki agla hissa dab jaye
        f"release=60:"        # lamba release par limiter chotee ke baad bhi dabaye rakhta hai
        f"asc=1:"             # chotee ke baad awaaz wapas uthao, dabi mat rakho
        f"asc_level=0.5:"
        f"level=disabled"     # apne aap normalise mat karo, warna -16 ka hisaab bekaar
    )

    if not oversample or not detect.hai("aresample"):
        g.add(lim, why=f"limiter {chhat_db:g} dB par (sample peak)")
        return g

    up = config.analysis.sample_rate * OVERSAMPLE
    down = config.analysis.sample_rate
    g.add(
        f"aresample={up}:resampler=soxr:precision=28:cheby=1,"
        f"{lim},"
        f"aresample={down}:resampler=soxr:precision=28:cheby=1",
        why=(
            f"true-peak limiter {chhat_db:g} dBTP par ({OVERSAMPLE}x oversample "
            f"- beech wali chotiyan bhi pakdi; Opus ke baad "
            f"{config.targets.true_peak_dbtp:g} ke andar rahegi)"
        ),
    )
    return g


def fade_in(g: Graph, seconds: float = 0.4) -> Graph:
    """Shuruaat me halka sa uthav.

    Stream shuru hote hi poori awaaz aane par ek 'click' jaisa jhatka
    sunai deta hai - khaas kar headphone par. Aadha second ka uthav use
    poori tarah mita deta hai, aur koi gaana miss nahi hota.
    """
    if seconds <= 0:
        return g
    g.add(f"afade=t=in:st=0:d={seconds:g}", why=f"{seconds:g}s ka fade-in (click rokne ke liye)")
    return g


def format_out(g: Graph, config: Config = DEFAULT) -> Graph:
    """Aakhir me ek hi shakal me laana.

    Telegram 48 kHz stereo leta hai. Yahan tay kar dene se aage koi
    anjaan resample nahi hota - aur anjaan resample aksar ghatiya hota hai.
    """
    g.add(f"aformat=sample_fmts=fltp:sample_rates={config.analysis.sample_rate}:channel_layouts=stereo",
          why="aakhir me 48 kHz stereo")
    return g


def _tanh(x: float) -> float:
    import math
    return math.tanh(x)
