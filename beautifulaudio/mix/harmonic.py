# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Sur ke hisaab se gaane jodna - taki jod kaan ko kadwa na lage.

Beat mila dene se aadha kaam hota hai. Baaki aadha sur ka hai.

DIKKAT:
Do gaane bilkul ek taal par hon, phir bhi jod bura lag sakta hai. Wajah
sur hai. Ek gaana A minor me hai, dusra C# minor me - dono ek saath bajne
par aisa lagta hai jaise koi bemel gaa raha hai. Kaan ko wajah samajh
nahi aati, bas bura lagta hai.

KAARAN:
Har sur ke apne swar hote hain. A minor me A, B, C, D, E, F, G. C# minor
me C#, D#, E, F#, G#, A, B. Beech me sirf teen swar saajhe hain - baaki
aapas me takrate hain, aur takrane wale do swar ke beech ki "beat"
sunai deti hai.

HAL - CAMELOT PAHIYA:
DJ log sur ko ek pahiye par rakhte hain, 1 se 12 tak, aur A/B se minor
aur major alag karte hain. Pahiye par paas-paas wale sur aapas me milte
hain:

  - wahi sur (8A -> 8A)             : sabse surakshit
  - paas wala (8A -> 7A ya 9A)      : ek swar ka farak, bahut acha
  - apna jodidar (8A -> 8B)         : relative major/minor, bahut acha
  - door wala (8A -> 2A)            : bura, kaan ko chubhta hai

Ye pahiya kisi ne banaya nahi - ye sangeet ke paanchwe swar ka chakkar
hai (circle of fifths), jo do hazaar saal se wahi hai. Camelot usi ko
ginne me aasan number de deta hai.

HUM KYA KARTE HAIN:
Agar sur mil rahe hain, to crossfade lamba rakho - dono gaane zyada der
saath bajenge aur sunai acha dega. Agar nahi mil rahe, crossfade chhota
rakho - jald nikal jao, kam der takraayenge. Yahi asli DJ bhi karta hai.
"""

from __future__ import annotations

from ..types import Measurement

# Camelot pahiya. Har sur ka number aur harf.
# Number paanchwe swar ke chakkar par jagah hai, harf minor (A) ya major (B).
CAMELOT: dict[str, str] = {
    # minor sur - A
    "A minor": "8A",
    "E minor": "9A",
    "B minor": "10A",
    "F# minor": "11A",
    "Gb minor": "11A",
    "C# minor": "12A",
    "Db minor": "12A",
    "G# minor": "1A",
    "Ab minor": "1A",
    "D# minor": "2A",
    "Eb minor": "2A",
    "A# minor": "3A",
    "Bb minor": "3A",
    "F minor": "4A",
    "C minor": "5A",
    "G minor": "6A",
    "D minor": "7A",
    # major sur - B
    "C major": "8B",
    "G major": "9B",
    "D major": "10B",
    "A major": "11B",
    "E major": "12B",
    "B major": "1B",
    "F# major": "2B",
    "Gb major": "2B",
    "C# major": "3B",
    "Db major": "3B",
    "G# major": "4B",
    "Ab major": "4B",
    "D# major": "5B",
    "Eb major": "5B",
    "A# major": "6B",
    "Bb major": "6B",
    "F major": "7B",
}

# Kitna milta hai - 0 se 1. Inhe maine DJ ke aam niyam se liya hai, aur
# number itne hi theek hain jitne kaam ke liye zaruri hain.
BILKUL = 1.00        # wahi sur
JODIDAR = 0.90       # relative major/minor - 8A aur 8B
PAAS = 0.85          # pahiye par ek kadam - 8A aur 7A/9A
DO_KADAM = 0.55      # do kadam - chalta hai, par dhyan se
DOOR = 0.20          # door - jod chhota rakho


def camelot(key: str | None) -> str | None:
    """Sur ka naam -> Camelot number. Na pehchane to None."""
    if not key:
        return None
    return CAMELOT.get(key.strip())


def _todo(code: str) -> tuple[int, str]:
    """"8A" -> (8, "A")"""
    return int(code[:-1]), code[-1]


def mel(pehla: str | None, dusra: str | None) -> float:
    """Do suron ka mel - 0 se 1 ke beech.

    Sur na pata ho to 0.5 - na haan na na. Us haal me hum na lamba jod
    karte hain na chhota, bas aam crossfade.
    """
    a, b = camelot(pehla), camelot(dusra)
    if a is None or b is None:
        return 0.5

    if a == b:
        return BILKUL

    na, ha = _todo(a)
    nb, hb = _todo(b)

    # Pahiye par doori. 12 ke baad 1 aata hai, isliye ulta rasta bhi
    # dekhna padta hai - 12 se 1 ki doori ek hai, gyarah nahi.
    doori = abs(na - nb)
    if doori > 6:
        doori = 12 - doori

    if ha == hb:
        if doori == 0:
            return BILKUL
        if doori == 1:
            return PAAS
        if doori == 2:
            return DO_KADAM
        return DOOR

    # Harf alag - minor se major ya ulta
    if doori == 0:
        return JODIDAR      # 8A aur 8B - ek hi parivaar
    if doori == 1:
        return DO_KADAM
    return DOOR


def mel_batao(pehla: str | None, dusra: str | None) -> str:
    """Insaan ke padhne layak - kitna milta hai aur kyun."""
    a, b = camelot(pehla), camelot(dusra)
    if a is None or b is None:
        kis = []
        if a is None and pehla:
            kis.append(f"'{pehla}'")
        if b is None and dusra:
            kis.append(f"'{dusra}'")
        if kis:
            return f"sur pehchana nahi gaya ({', '.join(kis)}) - aam crossfade"
        return "sur ki naap nahi hui - aam crossfade"

    m = mel(pehla, dusra)
    if m >= BILKUL:
        return f"dono ek hi sur me hain ({pehla}, {a}) - jod bilkul saaf hoga"
    if m >= JODIDAR:
        return f"{pehla} aur {dusra} ek hi parivaar ke hain ({a}/{b}) - jod acha hoga"
    if m >= PAAS:
        return f"{pehla} aur {dusra} pahiye par paas hain ({a}/{b}) - jod acha hoga"
    if m >= DO_KADAM:
        return f"{pehla} aur {dusra} me do kadam ka farak hai ({a}/{b}) - jod chalega"
    return (
        f"{pehla} aur {dusra} door hain ({a}/{b}) - jod chhota rakhenge "
        f"taki dono kam der saath bajein"
    )


def beat_sujhao(pehla: str | None, dusra: str | None, aam: int = 8) -> int:
    """Crossfade kitni beat ka ho - sur ke mel ke hisaab se.

    Sur mile to lamba, na mile to chhota. Lambai hamesha beat ka poora
    guna rehti hai (crossfade.py dekho), isliye yahan beat ginte hain,
    second nahi.
    """
    m = mel(pehla, dusra)
    if m >= PAAS:
        return aam * 2        # mil raha hai - jee bhar ke mila do
    if m >= DO_KADAM:
        return aam
    if m == 0.5:
        return aam            # pata nahi - aam rakho
    return max(2, aam // 2)   # takra raha hai - jaldi nikal jao


def dost(key: str | None) -> list[str]:
    """Is sur ke saath kaun-kaun se sur achhe lagte hain.

    Playlist banane me kaam aata hai - agle gaane ke liye chunav.
    """
    code = camelot(key)
    if code is None:
        return []
    n, h = _todo(code)
    dusra_harf = "B" if h == "A" else "A"
    chaahiye = {
        f"{n}{h}",
        f"{(n % 12) + 1}{h}",
        f"{((n - 2) % 12) + 1}{h}",
        f"{n}{dusra_harf}",
    }
    return sorted(
        {naam for naam, c in CAMELOT.items() if c in chaahiye},
        key=lambda s: (CAMELOT[s], s),
    )


def best_agla(chal_raha: Measurement, umeedwar: list[Measurement]) -> int | None:
    """Kai gaano me se kaun agla bajna chahiye.

    Sur aur raftaar dono dekhte hain. Sur ka wazan zyada hai kyunki
    raftaar hum badal sakte hain, sur nahi (badal sakte hain, par phir
    gaana apna nahi lagta).
    """
    if not umeedwar:
        return None

    sabse_acha = -1.0
    jeeta = 0
    for i, m in enumerate(umeedwar):
        ank = mel(chal_raha.key, m.key) * 2.0
        if chal_raha.bpm and m.bpm:
            # raftaar ka farak - 6% tak surakshit hai
            farak = abs(m.bpm - chal_raha.bpm) / chal_raha.bpm
            ank += max(0.0, 1.0 - farak / 0.06)
        if ank > sabse_acha:
            sabse_acha = ank
            jeeta = i
    return jeeta
