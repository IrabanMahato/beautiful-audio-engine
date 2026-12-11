# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Tez karaoke - beech ki awaaz kaat kar.

Ye purana tarika hai aur iski seemayein saaf hain. Yahan unhe chhupaya
nahi gaya - jo cheez nahi ho sakti wo nahi ho sakti, aur user ko sach
batana behtar hai.

KAAM KAISE KARTA HAI:
Stereo me gayak lagbhag hamesha BEECH me hota hai - yani bayen aur dayen
me bilkul ek jaisa. Agar dono ko ghata diya jaye (L - R), to jo beech me
hai wo shunya ho jata hai aur gayab ho jata hai.

ISKI TEEN SEEMAYEIN:

  1. Beech me sirf gayak nahi hota. Bass, kick aur snare bhi aksar beech
     me hote hain - wo bhi gayab ho jate hain. Isi wajah se purana
     karaoke "patla" lagta tha.

  2. Gayak ki awaaz ka jo hissa goonj (reverb) ke saath failaa hua hai,
     wo beech me nahi hota - wo bacha reh jata hai. Isliye gayak poori
     tarah nahi jata, uski parchhai reh jati hai.

  3. Mono gaane me ye bilkul kaam nahi karta. L aur R ek hi hain, to
     ghatane par poori awaaz hi shunya ho jati hai.

HAMARA SUDHAR:
Pehli seema ka ilaj hai - 160 Hz se niche hum ghatate nahi, mono rakhte
hain. Isse bass aur kick bach jate hain. Yahi purane karaoke se sabse
bada farak hai.

Doosri aur teesri seema ka ilaj is tarike me hai hi nahi. Uske liye AI
chahiye - wo neural.py me hai.
"""

from __future__ import annotations

from ..errors import BeautifulAudioError
from ..settings import DEFAULT, Config
from ..types import Measurement
from ..ffmpeg import detect


def ho_sakta_hai(m: Measurement) -> tuple[bool, str]:
    """Is gaane par tez karaoke chalega ya nahi - aur kyun nahi.

    Pehle hi bata dena behtar hai. Warna user karaoke chalu karta hai,
    kuch nahi hota (ya poori awaaz gayab ho jati hai), aur use samajh
    nahi aata.
    """
    if m.channels < 2:
        return False, "gaana mono hai - beech ki awaaz kaatne ke liye stereo chahiye"
    if m.stereo.is_fake_stereo:
        return False, (
            "stereo nakli hai (dono taraf bilkul ek jaisi awaaz) - "
            "ghatane par poora gaana hi gayab ho jayega"
        )
    if m.stereo.correlation > 0.995:
        return False, (
            f"dono channel lagbhag ek jaise hain (correlation "
            f"{m.stereo.correlation:.3f}) - karaoke se awaaz mar jayegi"
        )
    return True, ""


def filter_banao(m: Measurement, config: Config = DEFAULT, taakat: float = 1.0) -> str:
    """Do-band, phase-surakshit karaoke.

    Upar wala hissa: beech ki awaaz kaati jati hai (gayak wahin hai).
    Niche wala hissa: mono rakha jata hai (bass aur kick bach jate hain).

    DHYAN: crossover ke dono taraf p=1 hona ZARURI hai. Do-pole filter
    ek hi frequency par 180 degree ulte ho jate hain, aur jodne par wahin
    gaddha ban jata hai.
    """
    chalega, wajah = ho_sakta_hai(m)
    if not chalega:
        raise BeautifulAudioError(wajah)

    cut = config.karaoke.split_hz

    # mlev = beech wali awaaz kitni bachani hai. 0.05 matlab lagbhag poori
    # kaat do. Bilkul 0 karne par awaaz ajeeb aur khokhli ho jati hai -
    # thodi si beech ki awaaz rehne dena zyada swabhavik lagta hai.
    mlev = max(0.02, 0.05 / max(taakat, 0.1))

    # slev = side ka star thoda badha dete hain, kyunki beech hatane ke
    # baad poori awaaz dheemi ho jati hai
    slev = 1.25

    if not detect.hai("stereotools") or not detect.hai("pan"):
        raise BeautifulAudioError("is ffmpeg me stereotools ya pan nahi hai")

    return (
        f"asplit=2[k_lo][k_hi];"
        f"[k_lo]lowpass=f={cut:g}:p=1,"
        f"pan=stereo|c0=0.5*c0+0.5*c1|c1=0.5*c0+0.5*c1[kl];"
        f"[k_hi]highpass=f={cut:g}:p=1,"
        f"stereotools=mlev={mlev:.3f}:slev={slev:g}:sbal=0:mpan=0:phase=0[kv];"
        f"[kl][kv]amix=inputs=2:normalize=0"
    )


def sirf_gayak(m: Measurement, config: Config = DEFAULT) -> str:
    """Karaoke ka ulta - sirf gayak, bina saaz ke (acapella).

    Yahan hum SIDE hata dete hain aur sirf MID rakhte hain. Jo beech me
    hai wahi bachta hai - yani gayak.

    Ye karaoke se bhi kam bharosemand hai: bass aur kick bhi beech me
    hote hain, isliye wo bhi saath aa jate hain. Acapella ke liye asli
    tarika AI hi hai.
    """
    chalega, wajah = ho_sakta_hai(m)
    if not chalega:
        raise BeautifulAudioError(wajah)
    if not detect.hai("stereotools"):
        raise BeautifulAudioError("is ffmpeg me stereotools nahi hai")

    # slev=0 matlab side poora hata do, sirf mid bacha
    # Uske baad 200 Hz se niche kaat dete hain - wahan gayak hota hi nahi,
    # sirf bass aur kick hote hain
    return (
        "stereotools=mlev=1:slev=0.02:sbal=0:mpan=0:phase=0,"
        "highpass=f=200:p=2,"
        "equalizer=f=2500:t=q:w=1.4:g=2.0"      # shabd thoda saaf
    )
