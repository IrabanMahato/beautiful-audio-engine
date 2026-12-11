# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Pehle aur baad ki naap - chain ne sach me kya kiya.

YE SABSE ZARURI JAANCH HAI, aur banane ke waqt isi ne sabse zyada galtiyan
pakdi hain.

Dikkat ye hai ki ffmpeg jhooth nahi bolta par poora sach bhi nahi batata.
Filter chal gaya, exit code 0 aaya - par kya usne kuch kiya bhi? Teen baar
aisa hua ki filter bilkul theek chal raha tha aur awaaz par uska koi asar
nahi tha:

  - Nightcore/Slowed me asetrate ke saath atempo laga diya tha. Dono ek
    dusre ko kaat dete the, gaane ki lambai bilkul wahi rehti thi. Exit
    code 0. Pakda tab gaya jab LAMBAI naapi.

  - DJ Special ke sweep kabhi chale hi nahi, kyunki asendcmd me target
    adhoora likha tha. ffmpeg chup raha. Pakda tab gaya jab pehle aur
    baad ka spectrum MILAYA.

  - Bass wale hisse me 115 Hz par gaddha ban raha tha (do-pole filter
    jodne se). Sunai bhi nahi deta tha. Pakda tab gaya jab 60-250 Hz ki
    urja pehle aur baad me naapi - 9.64% GIR gayi thi, jabki badhni
    chahiye thi.

Teeno baar "chal gaya" dekhne se kuch pata nahi chalta tha. Naapne se
turant pata chal gaya. Isliye ye file hai.
"""

from __future__ import annotations

from ..settings import DEFAULT, Config
from ..types import Measurement

# Isse kam farak ko "badla" nahi maanenge - naap me khud itna jhool hota hai
JHOOL = {
    "lufs": 0.3,
    "true_peak": 0.2,
    "lra": 0.3,
    "crest": 0.4,
    "centroid": 50.0,
    "width": 0.01,
    "correlation": 0.02,
    "duration": 0.05,
}


def farak(pehle: Measurement, baad: Measurement) -> dict[str, float]:
    """Har naap me kitna farak aaya."""
    return {
        "duration": round(baad.duration - pehle.duration, 3),
        "lufs": round(baad.loudness.integrated - pehle.loudness.integrated, 2),
        "true_peak": round(baad.loudness.true_peak - pehle.loudness.true_peak, 2),
        "lra": round(baad.loudness.lra - pehle.loudness.lra, 2),
        "crest": round(baad.dynamics.crest_db - pehle.dynamics.crest_db, 2),
        "clipped": round(baad.dynamics.clipped_pct - pehle.dynamics.clipped_pct, 3),
        "centroid": round(baad.spectrum.centroid_hz - pehle.spectrum.centroid_hz, 1),
        "sub": round(baad.spectrum.sub_energy - pehle.spectrum.sub_energy, 5),
        "air": round(baad.spectrum.air_energy - pehle.spectrum.air_energy, 6),
        "width": round(baad.stereo.width - pehle.stereo.width, 4),
        "correlation": round(baad.stereo.correlation - pehle.stereo.correlation, 3),
    }


def kuch_badla(pehle: Measurement, baad: Measurement) -> bool:
    """Chain ne kuch kiya bhi ya nahi.

    Jab kisi effect par ye False lautata hai, to effect toota hua hai -
    chahe ffmpeg ne koi galti na di ho.
    """
    d = farak(pehle, baad)
    return (
        abs(d["lufs"]) > JHOOL["lufs"]
        or abs(d["true_peak"]) > JHOOL["true_peak"]
        or abs(d["centroid"]) > JHOOL["centroid"]
        or abs(d["width"]) > JHOOL["width"]
        or abs(d["correlation"]) > JHOOL["correlation"]
        or abs(d["duration"]) > JHOOL["duration"]
        or abs(d["sub"]) > 0.001
        or abs(d["air"]) > 0.0001
    )


def nishane_par(baad: Measurement, config: Config = DEFAULT) -> dict[str, bool]:
    """Nateeja wahan pahuncha jahan pahunchna chahiye tha."""
    t = config.targets
    return {
        "lufs_theek": abs(baad.loudness.integrated - t.integrated_lufs) <= 1.0,
        "peak_andar": baad.loudness.true_peak <= t.true_peak_dbtp + 0.2,
        "phata_nahi": baad.dynamics.clipped_pct < 0.01,
        "kuchla_nahi": baad.dynamics.crest_db >= 7.0,
        "mono_me_bacha": baad.stereo.correlation > -0.1,
    }


def narm_hai(pehle: Measurement, baad: Measurement) -> tuple[bool, str]:
    """Nateeja narm hai ya tez - yahi is engine ka wada hai.

    Narmi naapne ka tarika: 2-5 kHz ka ilaka wahi hai jahan kaan sabse
    zyada chubhan mehsoos karta hai. Us ilake me urja BADHNI nahi chahiye.

    Saath hi crest bhi dekhte hain: narm awaaz ka matlab kuchli hui awaaz
    nahi hai. Agar crest bahut gir gaya, to awaaz "narm" nahi, "dabi hui"
    hai - aur wo narmi nahi, nuksaan hai.

    CENTROID PAR BHAROSA KITNA - EK SEEKHI HUI BAAT:

    Pehle yahan seedha niyam tha: centroid 450 Hz se zyada upar jaye to
    awaaz tez ho gayi. Jaanch me ye niyam un nateejon ko bhi "tez" keh
    raha tha jo sach me narm the.

    Wajah samajh me aane par saaf ho gaya: centroid tab bhi upar jata hai
    jab NICHE ka hissa daba diya jaye. Multiband compressor bass ko
    sambhalta hai, bass ka star girta hai, aur poore mix ka wazan upar
    khisak jata hai - jabki upar kuch bhi nahi badha. Ye narmi ka ulta
    nahi hai; ye bass ka sambhalna hai.

    Isliye ab centroid ke saath hawa bhi dekhte hain. Agar wazan upar gaya
    aur hawa bhi badhi, to brightness upar se aayi hai - yahi "khulapan"
    hai, aur yahi is engine ka maqsad hai. Agar wazan upar gaya par hawa
    nahi badhi, to brightness BEECH se aayi hai - aur beech wala ilaka hi
    chubhan ka ilaka hai. Tab ye sach me tez hai.
    """
    d = farak(pehle, baad)

    # Centroid kitne pratishat upar gaya - seedhe Hz se tulna galat hai,
    # kyunki bhaari gaane ka centroid 1500 par hota hai aur chamakdaar ka
    # 8000 par. Ek hi Hz ka farak dono ke liye ek jaisa nahi hota.
    purana = max(pehle.spectrum.centroid_hz, 1.0)
    uthav = (baad.spectrum.centroid_hz - purana) / purana
    hawa_badhi = baad.spectrum.air_energy > pehle.spectrum.air_energy * 1.05

    if uthav > 0.60:
        return False, (
            f"awaaz ka wazan {uthav * 100:.0f}% upar chala gaya "
            f"({purana:.0f} -> {baad.spectrum.centroid_hz:.0f} Hz) - "
            f"ye bahut zyada hai, awaaz tez ho gayi hai"
        )
    if uthav > 0.25 and not hawa_badhi:
        return False, (
            f"wazan {uthav * 100:.0f}% upar gaya par hawa nahi badhi - "
            f"matlab brightness beech (chubhan ke ilake) se aayi hai"
        )

    # Crest bahut girna matlab dabi hui awaaz
    if d["crest"] < -5.0:
        return False, (
            f"crest {d['crest']:.1f} dB gir gaya - awaaz dab gayi hai, "
            f"ye narmi nahi hai"
        )

    if baad.dynamics.clipped_pct > 0.01:
        return False, (
            f"{baad.dynamics.clipped_pct:.2f}% sample chhat par hain - "
            f"nateeja phata hua hai"
        )

    return True, (
        f"narm hai - wazan {uthav * 100:+.0f}%, crest {d['crest']:+.1f} dB, "
        f"chhat ke andar"
    )


def report(
    pehle: Measurement,
    baad: Measurement,
    *,
    config: Config = DEFAULT,
) -> str:
    """Pehle-baad ki poori report, padhne layak."""
    d = farak(pehle, baad)
    n = nishane_par(baad, config)
    narm, narm_wajah = narm_hai(pehle, baad)

    lines = ["=== PEHLE vs BAAD ==="]
    lines.append(f"  awaaz      : {pehle.loudness.integrated:7.1f} -> "
                 f"{baad.loudness.integrated:7.1f} LUFS  ({d['lufs']:+.1f})")
    lines.append(f"  true peak  : {pehle.loudness.true_peak:7.1f} -> "
                 f"{baad.loudness.true_peak:7.1f} dBTP  ({d['true_peak']:+.1f})")
    lines.append(f"  LRA        : {pehle.loudness.lra:7.1f} -> "
                 f"{baad.loudness.lra:7.1f}       ({d['lra']:+.1f})")
    lines.append(f"  crest      : {pehle.dynamics.crest_db:7.1f} -> "
                 f"{baad.dynamics.crest_db:7.1f} dB    ({d['crest']:+.1f})")
    lines.append(f"  wazan      : {pehle.spectrum.centroid_hz:7.0f} -> "
                 f"{baad.spectrum.centroid_hz:7.0f} Hz    ({d['centroid']:+.0f})")
    lines.append(f"  sub        : {pehle.spectrum.sub_energy * 100:7.2f} -> "
                 f"{baad.spectrum.sub_energy * 100:7.2f} %     "
                 f"({d['sub'] * 100:+.2f})")
    lines.append(f"  chaudai    : {pehle.stereo.width:7.3f} -> "
                 f"{baad.stereo.width:7.3f}       ({d['width']:+.3f})")
    if abs(d["duration"]) > JHOOL["duration"]:
        lines.append(f"  lambai     : {pehle.duration:7.2f} -> "
                     f"{baad.duration:7.2f} s     ({d['duration']:+.2f})")

    lines.append("")
    lines.append("=== JAANCH ===")
    naam = {
        "lufs_theek": "awaaz nishane par",
        "peak_andar": "true peak chhat ke andar",
        "phata_nahi": "kahin phata nahi",
        "kuchla_nahi": "kuchla nahi",
        "mono_me_bacha": "mono me bachi rahegi",
    }
    for k, v in n.items():
        lines.append(f"  [{'OK' if v else '!!'}] {naam[k]}")
    lines.append(f"  [{'OK' if narm else '!!'}] {narm_wajah}")

    if not kuch_badla(pehle, baad):
        lines.append("")
        lines.append("  !! CHETAWANI: naap me koi farak nahi mila. Chain chali "
                     "to hai par awaaz par asar nahi hua - kuch toota hua hai.")
    return "\n".join(lines)
