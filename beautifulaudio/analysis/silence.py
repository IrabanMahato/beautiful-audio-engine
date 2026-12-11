# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Shuruaat aur aakhir ki chuppi - kitni hai, aur kahan se gaana shuru hota hai.

Ye chhoti naap hai par sunne wale ko sabse pehle mehsoos hoti hai.

YouTube ke bahut se gaane das-bees second ki chuppi se shuru hote hain, ya
pehle intro/logo hota hai. Bot usme kuch nahi karta - bas chup baitha rehta
hai. Group me baitha banda samajhta hai ki bot atak gaya, aur /skip maar
deta hai. Gaana kharab nahi tha, shuruaat kharab thi.

Isliye hum chuppi naap lete hain, aur chain use kaat kar seedha gaane se
shuru karti hai. Ant ki chuppi bhi naapte hain - usse agle gaane ka jod
sahi jagah se shuru hota hai (mix/crossfade.py ko yahi chahiye).

KITNE SE NICHE KO CHUP MAANA JAYE:
-50 dB rakha hai. Bilkul shunya maanna galat hota hai - har file me thoda
na thoda shor hota hai, aur -60 par aadhe gaane me "chuppi" milti hi nahi.
-50 se upar asli awaaz hoti hai, niche shor.
"""

from __future__ import annotations

from ..settings import DEFAULT, Config
from ..ffmpeg.parse import silence_edges
from ..ffmpeg.probe import duration_aur_format
from ..ffmpeg.run import run

# Isse niche ko chuppi maanenge
CHUP_DB = -50.0

# Itni der se chhoti chuppi ginte hi nahi - gaane ke beech me saans lene
# jaisi chuppi hoti hai, wo kaatni nahi hoti
KAM_SE_KAM_S = 0.35

# Isse zyada kaatna khatarnak hai - kahin naap galat ho gayi to gaane ka
# asli hissa kat jayega. Aisi galti sudharne ka mauka nahi milta.
KAAT_HAD_S = 30.0


async def naapo(
    source: str,
    *,
    config: Config = DEFAULT,
    duration: float | None = None,
    timeout: float | None = None,
) -> tuple[float, float]:
    """(shuru ki chuppi, ant ki chuppi) - second me.

    duration pehle se pata ho to de dein, ek ffprobe bach jata hai.
    """
    tmo = timeout or config.analysis.timeout_s

    if duration is None:
        info = await duration_aur_format(source, timeout=tmo)
        duration = float(info.get("duration", 0.0))

    # silencedetect sirf batata hai, badalta kuch nahi - isliye output
    # /dev/null par phenk dete hain aur sirf uski baatein padhte hain.
    _code, _out, err = await run(
        [
            "-i", source,
            "-af", f"silencedetect=noise={CHUP_DB}dB:d={KAM_SE_KAM_S}",
            "-f", "null", "-",
        ],
        timeout=tmo,
    )
    return silence_edges(err.decode("utf-8", "replace"), duration)


def kaatna_hai(lead: float, tail: float = 0.0) -> tuple[float, float]:
    """Kitna kaatein - (shuru se, ant se).

    Thodi chuppi chhod dete hain. Bilkul kaat dene par gaana jhatke se
    shuru hota hai, jaise kisi ne beech me se chala diya ho. Lagbhag
    ek-chauthai second ki chuppi kaan ko "shuru hone" jaisa lagti hai.
    """
    chhodna = 0.25

    aage = 0.0
    if lead > KAM_SE_KAM_S:
        aage = min(lead - chhodna, KAAT_HAD_S)
        aage = max(0.0, round(aage, 3))

    peeche = 0.0
    if tail > 1.0:
        # Ant me zyada chhodte hain - gaana khatam hone ka ehsaas zaruri hai
        peeche = min(tail - 0.5, KAAT_HAD_S)
        peeche = max(0.0, round(peeche, 3))

    return aage, peeche


def filter_banao(lead: float, tail: float = 0.0, duration: float = 0.0) -> str | None:
    """Naapi hui chuppi se seedha filter - kuch kaatna hi na ho to None."""
    aage, peeche = kaatna_hai(lead, tail)
    return kaat_filter(aage, peeche, duration)


def kaat_filter(aage: float, peeche: float, duration: float = 0.0) -> str | None:
    """Tay ho chuke kaat se filter.

    Ye kaatna_hai() se alag isliye hai ki faisla ek baar hota hai aur
    profile me jama rehta hai, par filter har baar banta hai. Dono ko ek
    hi function me rakhne par faisla dobara lagta tha - yani 12 second ki
    chuppi me se pehle 11.75 kate, phir usi ka 11.5 - aur gaana sach me
    kat jata tha.
    """
    if aage <= 0.0 and peeche <= 0.0:
        return None

    hisse = []
    if aage > 0.0 and peeche > 0.0 and duration > 0.0:
        hisse.append(f"atrim=start={aage:.3f}:end={max(aage, duration - peeche):.3f}")
    elif aage > 0.0:
        hisse.append(f"atrim=start={aage:.3f}")
    elif duration > 0.0:
        hisse.append(f"atrim=end={max(0.0, duration - peeche):.3f}")
    else:
        return None

    # atrim ke baad asetpts ZARURI hai. atrim sirf tukda chunta hai, uska
    # waqt wahi purana rehta hai - yani kata hua gaana 12 second par shuru
    # hota hai. Aage ka filter us khali 12 second ko chuppi samajh kar
    # bajata hai, aur hamari poori mehnat bekaar ho jati hai.
    hisse.append("asetpts=N/SR/TB")
    return ",".join(hisse)


def wajah(lead: float, tail: float) -> str:
    """Report ke liye - chuppi mili ya nahi, kitni kaati."""
    aage, peeche = kaatna_hai(lead, tail)
    if aage <= 0.0 and peeche <= 0.0:
        return "shuru-ant me kaat ne layak chuppi nahi thi"

    baatein = []
    if aage > 0.0:
        baatein.append(f"shuru ki {lead:.1f}s chuppi me se {aage:.1f}s kaati")
    if peeche > 0.0:
        baatein.append(f"ant ki {tail:.1f}s chuppi me se {peeche:.1f}s kaati")
    return " aur ".join(baatein) + " - gaana seedha awaaz se shuru hoga"


def kaat_wajah(aage: float, peeche: float) -> str:
    """Tay ho chuke kaat ki wajah - jab naapi hui chuppi haath me na ho."""
    if aage <= 0.0 and peeche <= 0.0:
        return "chuppi kaatne ki zarurat nahi thi"
    baatein = []
    if aage > 0.0:
        baatein.append(f"shuru se {aage:.1f}s chuppi kaati")
    if peeche > 0.0:
        baatein.append(f"ant se {peeche:.1f}s chuppi kaati")
    return " aur ".join(baatein) + " - gaana seedha awaaz se shuru hoga"
