# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Sub-bass paida karna - jahan hai hi nahi.

EQ se bass badhane ki ek buniyadi seema hai: jo awaaz file me hai hi nahi,
use chadhaya nahi ja sakta. Shunya ko das se guna karo to bhi shunya hi
rehta hai.

Aur bahut se gaano me sach me sub hota hi nahi - purane recording, ghatiya
rip, ya aise master jo chhote speaker ke liye bane the. Un par "bass boost"
lagane par sirf 150-200 Hz ka hissa mota hota hai, aur gaana bhaari lagta
hai - par wo gehra 'thump' nahi aata jo log chahte hain.

Subharmonic generator asal me nayi awaaz BANATA hai: maujooda bass ke sur
ko dekh kar uska aadha sur paida karta hai. 100 Hz ka note hai to 50 Hz
jodega. Wo pehle se maujood awaaz se juda hua hota hai, isliye bemel nahi
lagta - bas gaana gehra ho jata hai.
"""

from __future__ import annotations

from ..settings import DEFAULT, Config
from ..types import Measurement
from ..ffmpeg.graph import Graph
from ..ffmpeg import detect

# Isse kam sub hone par hi banane ka matlab hai
SUB_KAM_HAI = 0.008


def chahiye_kya(m: Measurement) -> bool:
    return m.spectrum.sub_energy < SUB_KAM_HAI


def lagao(
    g: Graph,
    m: Measurement,
    *,
    amount: float = 1.0,
    config: Config = DEFAULT,
) -> Graph:
    """Sub paida karo - sirf un gaano me jinme wo hai hi nahi."""
    if not chahiye_kya(m):
        return g
    if not detect.hai("asubboost"):
        g._notes.append("asubboost nahi hai - sub paida nahi kiya ja saka")
        return g

    # Kitna kam hai, utna hi banana hai
    kami = (SUB_KAM_HAI - m.spectrum.sub_energy) / SUB_KAM_HAI
    wet = round(0.35 + 0.45 * kami * amount, 3)

    # dry=1   - asli awaaz poori rehti hai
    # cutoff  - isse upar kuch nahi chhedna
    # decay   - paida kiya hua sub kitni der tikta hai
    # feedback- zyada rakhne par 'boom' ban jata hai, 0.78 par sambhla rehta hai
    g.add(
        f"asubboost=dry=1:wet={wet}:decay=0.66:feedback=0.78:cutoff=90:slope=0.55:delay=20",
        why=f"sub paida kiya (wet {wet} - gaane me sub {m.spectrum.sub_energy:.4f} hi tha)",
    )
    return g
