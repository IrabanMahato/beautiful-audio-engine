# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Beat dohrana, hakla, ulti awaaz - DJ ke haath wale khel.

Ye wo cheezein hain jo asli DJ apne haath se karta hai: ek beat ko
pakad kar baar-baar bajana, do beat ko aadha-aadha kar dena, ya ek
tukde ko ulta chala dena.

Ye sab BPM ke bina nahi ho sakta. Agar tukda beat par nahi kata, to
dohrane par taal toot jati hai aur gaana bikhra hua lagta hai. Hamare
paas BPM hai, isliye ho sakta hai.

FFMPEG ME KAISE:
aloop sample me ginta hai, second me nahi:

    aloop=loop=N:size=S:start=P

  - size  = kitne sample ka tukda dohrana hai
  - start = kis sample se tukda shuru hota hai
  - loop  = kitni baar dohrana hai (-1 = hamesha)

Ek beat kitne sample ka hai, ye seedha nikalta hai:

    sample_per_beat = sample_rate * 60 / bpm

128 BPM par 48 kHz me ek beat 22500 sample ka hota hai. Isliye do beat
ka tukda dohrana hai to size=45000. Bas itna hi hisaab hai - par isi
hisaab ke bina taal toot jati hai.

DHYAN:
aloop poora tukda apni memory me rakhta hai. 48 kHz stereo par ek
second lagbhag 384 KB ka hota hai, isliye chhote tukdon par hi theek
hai. Aath beat se bada tukda hum dohrate nahi.
"""

from __future__ import annotations

from ..errors import GalatSetting

# Isse bada tukda dohrana memory me bhaari pad jata hai, aur sunne me
# bhi dohrav jaisa nahi lagta - bas gaana ruk gaya lagta hai.
BEAT_HAD = 8


def sample_per_beat(bpm: float, sample_rate: int = 48000) -> int:
    """Ek beat kitne sample ka hai."""
    if bpm <= 0:
        raise GalatSetting(f"BPM {bpm} ho hi nahi sakta")
    return int(round(sample_rate * 60.0 / bpm))


def beat_ka_waqt(bpm: float) -> float:
    """Ek beat kitne second ka hai."""
    if bpm <= 0:
        raise GalatSetting(f"BPM {bpm} ho hi nahi sakta")
    return 60.0 / bpm


def beat_par_lao(waqt: float, bpm: float) -> float:
    """Diye gaye waqt ko sabse paas wali beat par le jao.

    Jab user kehta hai "pachaas second par loop lagao", to pachaas second
    par shayad beat na ho. Thoda idhar-udhar khiska kar beat par le aate
    hain - farak aadhe beat se kam hota hai, kaan ko pata hi nahi chalta,
    par taal bachi rehti hai.
    """
    ek = beat_ka_waqt(bpm)
    return round(round(waqt / ek) * ek, 6)


def dohrao(
    bpm: float,
    *,
    kahan_se: float = 0.0,
    kitni_beat: int = 1,
    kitni_baar: int = 3,
    sample_rate: int = 48000,
) -> str:
    """Ek tukde ko beat par kaat kar baar-baar bajao - beat repeat.

    kitni_beat = tukda kitni beat ka hai (1 = ek beat, 0.5 ke liye
    aadha_dohrao dekho). kitni_baar = kitni baar extra bajega.
    """
    if kitni_beat < 1 or kitni_beat > BEAT_HAD:
        raise GalatSetting(
            f"tukda {kitni_beat} beat ka maanga gaya - 1 se {BEAT_HAD} ke beech rakho"
        )
    if kitni_baar < 1:
        raise GalatSetting(f"{kitni_baar} baar dohrane ka matlab nahi banta")

    spb = sample_per_beat(bpm, sample_rate)
    size = spb * kitni_beat
    start = int(round(beat_par_lao(kahan_se, bpm) * sample_rate))
    return f"aloop=loop={kitni_baar}:size={size}:start={start}"


def aadha_dohrao(
    bpm: float,
    *,
    kahan_se: float = 0.0,
    hissa: int = 2,
    kitni_baar: int = 7,
    sample_rate: int = 48000,
) -> str:
    """Beat ke hisse ko dohrao - hakla (stutter).

    hissa=2 matlab aadha beat, hissa=4 matlab chauthai. Chauthai beat ka
    dohrav 128 BPM par lagbhag 117 ms ka hota hai - yahi wo "tak-tak-tak"
    hai jo build-up me sunai deta hai.

    Tukda chhota hai isliye kitni_baar zyada rakha hai - warna dohrav
    sunai hi nahi dega.
    """
    if hissa not in (2, 4, 8, 16):
        raise GalatSetting(f"hissa {hissa} - 2, 4, 8 ya 16 hi rakho (beat ke poore hisse)")
    if kitni_baar < 1:
        raise GalatSetting(f"{kitni_baar} baar dohrane ka matlab nahi banta")

    spb = sample_per_beat(bpm, sample_rate)
    size = max(64, spb // hissa)      # bahut chhota tukda ffmpeg ko pasand nahi
    start = int(round(beat_par_lao(kahan_se, bpm) * sample_rate))
    return f"aloop=loop={kitni_baar}:size={size}:start={start}"


def ulta(kahan_se: float, kitna: float, bpm: float | None = None) -> str:
    """Ek tukda ulta bajao - reverse stab.

    Drop se pehle aane wali "wooosh" jaisi awaaz yahi hoti hai. Tukda
    kaat kar ulta kar dete hain.

    BPM pata ho to tukde ki shuruaat aur lambai dono beat par le aate
    hain - warna ulta tukda taal se hat jata hai aur sirf shor lagta hai.
    """
    if kitna <= 0:
        raise GalatSetting(f"{kitna}s ka tukda ulta nahi ho sakta")
    if bpm:
        kahan_se = beat_par_lao(kahan_se, bpm)
        kitna = max(beat_ka_waqt(bpm), beat_par_lao(kitna, bpm))
    tak = round(kahan_se + kitna, 6)
    # atrim ke baad asetpts ZARURI hai - warna tukda apne purane waqt par
    # hi rehta hai aur aage ka filter use chup maan leta hai.
    return f"atrim=start={kahan_se:.6f}:end={tak:.6f},asetpts=N/SR/TB,areverse"


def filter_banao(
    bpm: float,
    *,
    kaisa: str = "dohrao",
    kahan_se: float = 0.0,
    sample_rate: int = 48000,
    **kwargs,
) -> tuple[str, str]:
    """Naam se filter - (filter, wajah).

    kaisa: dohrao / hakla / tez_hakla / ulta
    """
    if kaisa == "dohrao":
        beat = int(kwargs.get("kitni_beat", 1))
        baar = int(kwargs.get("kitni_baar", 3))
        f = dohrao(
            bpm, kahan_se=kahan_se, kitni_beat=beat,
            kitni_baar=baar, sample_rate=sample_rate,
        )
        sec = beat_ka_waqt(bpm) * beat
        return f, (
            f"{beat} beat ka tukda ({sec * 1000:.0f} ms) {baar} baar dohraya - "
            f"{bpm:.0f} BPM par beat par kata hai isliye taal nahi tooti"
        )

    if kaisa in ("hakla", "tez_hakla"):
        hissa = int(kwargs.get("hissa", 4 if kaisa == "hakla" else 8))
        baar = int(kwargs.get("kitni_baar", 7))
        f = aadha_dohrao(
            bpm, kahan_se=kahan_se, hissa=hissa,
            kitni_baar=baar, sample_rate=sample_rate,
        )
        sec = beat_ka_waqt(bpm) / hissa
        return f, (
            f"beat ka {hissa}va hissa ({sec * 1000:.0f} ms) {baar} baar dohraya - "
            f"build-up wala hakla"
        )

    if kaisa == "ulta":
        kitna = float(kwargs.get("kitna", beat_ka_waqt(bpm) * 2))
        f = ulta(kahan_se, kitna, bpm)
        return f, f"{kitna:.2f}s ka tukda ulta kiya (beat par kata hua)"

    raise GalatSetting(
        f"'{kaisa}' naam ka koi khel nahi hai - dohrao / hakla / tez_hakla / ulta"
    )
