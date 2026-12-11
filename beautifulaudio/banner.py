# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Kaam poora hone par terminal me chhapne wala banner.

PM2 jaisa - jab setup ya koi kaam poora hota hai, tab naam, banane wale ka
naam, saal aur nateeja ek saath dikh jata hai.

KAB CHHAPTA HAI - AUR KAB NAHI:

  chhapta hai   : CLI ka koi kaam poora hone par, aur bot ke start hone par
                  (yani pm2 logs me, jahan ye sabse zyada kaam ka hai)

  nahi chhapta  : --json ke saath, kyunki tab jawab machine padhta hai aur
                  banner JSON ko tod deta
                : jab bulane wale ne BAE_NO_BANNER=1 rakha ho
                : ek hi process me do baar (ek baar kaafi hai)

INSTALL KE WAQT KYUN NAHI:
Aaj pip wheel install karta hai, aur wheel install me koi code chalta hi
nahi - yani install ke baad kuch chhapne ka rasta hi nahi bachta. (Purane
setup.py wale tarike me tha, par pip uska output bhi chhupa deta hai.) PM2
bhi asal me install par nahi, KAAM poora hone par dikhata hai - aur wahi
yahan bhi kiya gaya hai.

RANG KA DHYAN:
Rang sirf tabhi lagte hain jab jawab sach me terminal par ja raha ho. Pipe
me ya log file me rang bhejne par wahan `\\033[92m` jaisa kachra bhar jata
hai, jise baad me koi padh nahi pata - aur pm2 ke log me yahi sabse zyada
chubhta hai.
"""

from __future__ import annotations

import os
import sys
from typing import TextIO

from .version import __version__

# Naam, teen line me. Pehle chaubees-line wala bhaari block tha; wo 77
# column le raha tha aur "BAE" hi likh pata tha. Ye patla font poora naam
# likh deta hai, aur 59 column me aa jata hai - yani 80 wale terminal me
# bina toote.
NAAM = (
    "╔╗ ╔═╗╔═╗╦ ╦╔╦╗╦╔═╗╦ ╦╦    ╔═╗╦ ╦╔╦╗╦╔═╗  ╔═╗╔╗╔╔═╗╦╔╗╔╔═╗",
    "╠╩╗║╣ ╠═╣║ ║ ║ ║╠╣ ║ ║║    ╠═╣║ ║║║║║║ ║  ║╣ ║║║║ ╦║║║║║╣ ",
    "╚═╝╚═╝╩ ╩╚═╝ ╩ ╩╚  ╚═╝╩═╝  ╩ ╩╚═╝═╩╝╩╚═╝  ╚═╝╝╚╝╚═╝╩╝╚╝╚═╝",
)

BANANE_WALA = "Iraban Mahato"
SAAL = "2026"
GHAR = "github.com/IrabanMahato/beautiful-audio-engine"

# ANSI rang. 92 light green hai, 93 light yellow - saada 32/33 nahi, kyunki
# kaale background par halke rang hi saaf padhe jate hain.
HARA = "\033[92m"
PEELA = "\033[93m"
DHEEMA = "\033[90m"
BOLD = "\033[1m"
BAND = "\033[0m"

# Ek process me ek baar
_chhap_chuka = False


def rang_chalega(stream: TextIO) -> bool:
    """Is stream par rang bhejna theek hai ya nahi.

    Teen baatein dekhte hain, aur teeno asli hain:
      - NO_COLOR: ek aam reet hai, jise bahut se auzaar maante hain
      - TERM=dumb: purane terminal aur kuch CI rang nahi samajhte
      - isatty: pipe ya file me ja raha ho to rang nahi
    """
    if os.environ.get("NO_COLOR"):
        return False
    if os.environ.get("TERM") == "dumb":
        return False
    try:
        return bool(stream.isatty())
    except Exception:
        # Koi ajeeb stream ho to rang chhod dena surakshit hai
        return False


def band_hai() -> bool:
    """Bulane wale ne banner band kar rakha hai?"""
    return os.environ.get("BAE_NO_BANNER", "").strip().lower() in (
        "1", "true", "yes", "on",
    )


def banao(haal: str = "", *, rang: bool = False) -> str:
    """Banner ka poora text.

    haal: aakhri line, jaise "setup complete - 318 filters". Ye har kaam par
    alag hoti hai, aur isme asli number jate hain - banner sirf naam nahi,
    nateeja bhi batata hai.
    """
    h, p, d, b, x = (HARA, PEELA, DHEEMA, BOLD, BAND) if rang else ("",) * 5

    lines = [f" {h}{b}{l}{x}" for l in NAAM]
    lines.append(f" {p}v{__version__}{x}  {d}·{x}  {p}{BANANE_WALA}{x}"
                 f"  {d}·{x}  {p}{SAAL}{x}")
    lines.append(f" {d}{GHAR}{x}")
    if haal:
        lines.append(f" {h}{b}[BAE]{x} {h}{haal}{x}")
    return "\n".join(lines)


def chhapo(
    haal: str = "",
    *,
    stream: TextIO | None = None,
    dobara: bool = False,
) -> bool:
    """Banner chhap do. Lautata hai: chhapa ya nahi.

    stream default me stderr hai, stdout nahi. Wajah: `napo --json` ka jawab
    stdout par jata hai aur use koi program padhta hai. Banner usme ghus jaye
    to JSON toot jata hai. stderr par dono saath reh sakte hain.
    """
    global _chhap_chuka

    if band_hai():
        return False
    if _chhap_chuka and not dobara:
        return False

    out = stream if stream is not None else sys.stderr
    try:
        print(banao(haal, rang=rang_chalega(out)), file=out)
        out.flush()
    except Exception:
        # Banner dikhane me koi dikkat aaye to kaam nahi rukna chahiye -
        # ye sajawat hai, kaam nahi.
        return False

    _chhap_chuka = True
    return True


def bhool_jao() -> None:
    """Ab tak chhapa hai ya nahi, ye yaad mita do.

    Sirf test ke liye. Asli chalne me ek process me ek hi baar chahiye.
    """
    global _chhap_chuka
    _chhap_chuka = False


# ---------------------------------------------------------------- haal lines

def haal_setup(ffmpeg_version: str, kitne_filter: int, kami: list[str]) -> str:
    """`jaanch` poora hone par - yani setup ke baad."""
    if kami:
        return (f"setup incomplete · ffmpeg {ffmpeg_version} · "
                f"{kitne_filter} filters · {len(kami)} missing")
    return (f"setup complete · ffmpeg {ffmpeg_version} · "
            f"{kitne_filter} filters · all present")


def haal_file(naam: str, lufs: float, peak: float, seconds: float) -> str:
    """Nayi file ban jaane par - asli naap ke saath."""
    return (f"{naam} ready · {lufs:.1f} LUFS · peak {peak:.1f} dBTP · "
            f"{seconds:.1f}s")


def haal_engine(kitne_filter: int, kitni_naap: int) -> str:
    """Bot start hone par - yahi line pm2 logs me dikhegi."""
    return (f"engine ready · {kitne_filter} filters · "
            f"{kitni_naap:,} measurements cached")
