# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Naap ka version - aur purani naapein kab bekaar hoti hain.

Ye chhoti si file ek badi samasya hal karti hai.

Sawal: jab kabhi engine ka naapne ka tarika badlega, to MongoDB me padi
laakhon purani naapon ka kya hoga? Unke number naye tarike se mel nahi
khayenge, aur unhe istemal karne par nateeja galat aayega.

Pehla jawab jo mann me aata hai: "har mahine sab mita do, dobara nap
jayega". Par wo bahut mehnga hai - har gaane me phir se 8-15 second ka
thahrav aa jayega, har mahine, har group me. Jis dikkat ko hal karne ke
liye cache banaya tha, wahi mahine me ek baar laut aayegi.

Sahi jawab: har naap ke saath uska VERSION likho. Tarika badle to version
badha do. Phir sirf purane version wali naapein dobara nap-ti hain, baki
chalti rehti hain.

Version kab badhana hai:
  - koi nayi cheez naapi jaye (jaise sur/key)
  - kisi naap ka matlab badle (jaise crest ka hisaab)
  - koi number theek kiya jaye jo pehle galat tha

Version kab NAHI badhana:
  - chain badle (wo naap par nahi, faisle par asar karti hai)
  - naya effect jude
  - koi bug theek ho jo naap ko chhuta hi na ho

CHAIN KI CALIBRATION KA KYA:
Naap ke saath ek cheez aur jama hoti hai - chain ko gain=0 par chala kar
li gayi naap (chain_lufs / seedha_lufs). Wo chain par nirbhar hai, isliye
chain badalne par wo jhoothi ho jati hai.

Uske liye version nahi badhate. Uske saath us chain ki PEHCHAN bhi jama
hoti hai (chain_id - poori chain ke text ka hash). Chain me ek bhi number
badalne par pehchan badal jati hai aur sirf wo calibration bekaar maan li
jati hai - baki poori naap waisi hi chalti rehti hai.

Ye tarika haath wale version se behtar hai, kyunki yahan bhoolne ki
gunjaish nahi hai. Ek baar limiter ki chhat ek dB niche ki thi aur jama
hui purani calibration waisi hi padi rah gayi thi - pehchan ke baad wo
galti apne aap pakdi jati hai.
"""

from __future__ import annotations

from ..types import Measurement
from ..version import MEASUREMENT_SCHEMA

# Har version me kya badla - taki baad me samajh aaye ki kyun badha tha.
ITIHAAS: dict[int, str] = {
    1: "pehla - loudness, dynamics, spectrum, stereo, BPM",
}


def taza_hai(naap: Measurement | None) -> bool:
    """Ye naap abhi ke tarike se napi hui hai?"""
    if naap is None:
        return False
    return naap.schema >= MEASUREMENT_SCHEMA


def kyun_purani(naap: Measurement) -> str:
    """Purani kyun hai - log me likhne ke liye."""
    if taza_hai(naap):
        return ""
    purana = ITIHAAS.get(naap.schema, "anjaan")
    naya = ITIHAAS.get(MEASUREMENT_SCHEMA, "abhi ka")
    return (
        f"naap version {naap.schema} ({purana}) par hai, "
        f"abhi {MEASUREMENT_SCHEMA} ({naya}) chal raha hai - dobara napenge"
    )


def ab_ka_version() -> int:
    return MEASUREMENT_SCHEMA


def itihaas() -> str:
    """Saare version ek nazar me."""
    return "\n".join(f"  v{k}: {v}" for k, v in sorted(ITIHAAS.items()))
