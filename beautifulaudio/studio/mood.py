# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Gaane ka mizaaj badalne wale effect - raftaar aur sur ke saath.

Teen effect hain yahan, aur teeno ek hi cheez par tike hain: gaane ki
raftaar ya sur badalna.

Do tarike hote hain:

  asetrate - tape ko tez ya dheema chalane jaisa. Raftaar aur sur DONO
             ek saath badalte hain. Yahi wo awaaz hai jo nightcore aur
             vaporwave ki pehchan hai, isliye yahan yahi theek hai.

  rubberband - raftaar badlo par sur wahi rakho (ya ulta). Behtar lagta
             hai par ye un jagahon ke liye hai jahan gaane ki pehchan
             bachani ho - yahan nahi.

Nightcore aur Slowed ek saath nahi chal sakte. Ek tez karta hai, dusra
dheema - dono lagane par nateeja bekaar hota hai aur user ko samajh nahi
aata ki kya hua. Isliye rack takrav pehle hi rok deta hai.
"""

from __future__ import annotations

from ..settings import DEFAULT, Config
from ..types import Measurement
from ..ffmpeg import detect
from .rack import register


def _rate_badlo(sr: int, guna: float) -> str:
    """Tape ki tarah raftaar badalna - sur ke saath.

    asetrate sample rate ka naam badal deta hai. Awaaz ke number wahi
    rehte hain, par system unhe alag raftaar par padhta hai - bilkul
    waise jaise tape tez chalane par hota tha. Raftaar aur sur DONO ek
    saath badalte hain, aur yahi nightcore/slowed ki pehchan hai.

    Uske baad aresample zaruri hai - wapas asli rate par laane ke liye,
    warna aage ki har cheez galat rate par chalegi. Dhyan rahe: ye sirf
    rate theek karta hai, raftaar wapas nahi badalta.

    EK GALTI JO MAINE KI THI, AUR JO CHUPCHAP CHHUPI RAHTI:
    pehle yahan atempo bhi lagaya tha, ye soch kar ki "lambai theek karni
    hai". Par atempo raftaar WAPAS badal deta hai - yani asetrate ka poora
    kaam ulat jata hai. Nateeja: filter chalta tha, koi galti nahi aati
    thi, aur gaana bilkul waisa ka waisa rehta tha.

    Pakad me tabhi aaya jab gaane ki LAMBAI naapi - 30 second ka gaana
    1.25x ke baad bhi 30 second ka hi tha.

    Sur badle bina raftaar badalni ho to rubberband chahiye - wo alag
    kaam hai, aur yahan nahi chahiye.
    """
    naya = int(sr * guna)
    return f"asetrate={naya},aresample={sr}"


@register(
    "nightcore",
    "Nightcore",
    "💫",
    "tez aur patli awaaz",
    takrav=("slowed", "vaporwave"),
    kram=10,          # raftaar hamesha sabse pehle
)
def nightcore(m: Measurement, config: Config = DEFAULT, taakat: float = 1.0) -> str | None:
    # 1.25x - yahi nightcore ka aam paimana hai. 1.4 se upar awaaz
    # "chipmunk" jaisi ho jati hai aur gaana pehchana nahi jata.
    guna = 1.0 + 0.25 * taakat
    hisse = [_rate_badlo(config.analysis.sample_rate, guna)]

    # Tez karne par awaaz patli ho jati hai aur niche ka hissa chhoot
    # jata hai. Thoda bass wapas dete hain taki poori tarah khokhli na lage.
    hisse.append("equalizer=f=80:t=q:w=1.0:g=2.0")

    # Nightcore me halki chamak achhi lagti hai - par 11 kHz se, 4 kHz se
    # nahi. Wahi "soft" wali soch yahan bhi.
    hisse.append("equalizer=f=11000:t=q:w=0.8:g=1.5")
    return ",".join(hisse)


@register(
    "slowed",
    "Slowed + Reverb",
    "🌙",
    "dheema aur gehri goonj ke saath",
    takrav=("nightcore", "vaporwave"),
    kram=11,
)
def slowed(m: Measurement, config: Config = DEFAULT, taakat: float = 1.0) -> str | None:
    # 0.85x - itna hi ki gaana dheema lage par pehchan bani rahe.
    # 0.75 se niche shabd ghiste hue lagne lagte hain.
    guna = 1.0 - 0.15 * taakat
    hisse = [_rate_badlo(config.analysis.sample_rate, guna)]

    # Dheema karne par awaaz bhaari ho jati hai, isliye niche thoda saaf
    # karte hain - warna gaana gaadha aur ghut-ta hua lagta hai.
    hisse.append("equalizer=f=200:t=q:w=1.1:g=-1.5")

    # Gehri goonj - yahi is effect ki jaan hai.
    # aecho me char hisse hote hain: in_gain:out_gain:delay_ms:decay
    # Teen alag delay milakar ek kamre jaisa ehsas banta hai, ek se nahi.
    hisse.append("aecho=0.8:0.85:55|110|190:0.32|0.24|0.16")
    return ",".join(hisse)


@register(
    "vaporwave",
    "Vaporwave",
    "📼",
    "bahut dheema, goonjdar, purane zamane jaisa",
    takrav=("nightcore", "slowed"),
    kram=12,
)
def vaporwave(m: Measurement, config: Config = DEFAULT, taakat: float = 1.0) -> str | None:
    # Slowed se bhi dheema - yahi vaporwave ki pehchan hai
    guna = 1.0 - 0.22 * taakat
    hisse = [_rate_badlo(config.analysis.sample_rate, guna)]

    # Purane tape jaisa rang: upar ka hissa kam, beech bhaari
    hisse.append("lowpass=f=9000:p=1")
    hisse.append("equalizer=f=400:t=q:w=1.0:g=1.8")

    # Lambi goonj - kamra bada aur khali lagta hai
    hisse.append("aecho=0.8:0.88:90|180|320:0.40|0.30|0.22")

    # Halki si chaudai - vaporwave me awaaz failee hui lagti hai
    if detect.hai("stereotools"):
        hisse.append("stereotools=mlev=1:slev=1.25:sbal=0:mpan=0:phase=0")
    return ",".join(hisse)
