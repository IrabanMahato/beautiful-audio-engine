# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""'Sa' aur 'sha' ki chubhan kam karna.

Gaane me jab gayak 's' bolta hai, to 5-8 kHz me ek tez urja ka jhonka
aata hai. Headphone par wo sui ki tarah chubhta hai - khaas kar jab gaana
tez bajaya gaya ho, kyunki compressor us jhonke ko aur ubhar deta hai.

Do tarike hain:

  halka()   - ek sakri ghanti 6.6 kHz par. Hamesha lagi rehti hai. Sasta
              aur zyadatar gaano ke liye kaafi.

  asli()    - sach me dynamic - sirf tab dabata hai jab 's' aata hai.
              Mehnga hai, isliye sirf un gaano par jo bahut chamakdaar hon.

Asli de-esser ffmpeg me seedha nahi milta. Par ek chaal hai: awaaz ko do
hisso me baanto, upar wale hisse par uski apni awaaz se compressor chalao
(sidechain), phir wapas jod do. Jab 's' aata hai tab upar wala hissa khud
ko daba leta hai, baki waqt kuch nahi hota.
"""

from __future__ import annotations

from ..settings import DEFAULT, Config
from ..types import Measurement, Profile
from ..ffmpeg.graph import Graph
from ..ffmpeg import detect

# Yahin 's' ki sabse tez urja hoti hai
SIBILANCE_HZ = 6600.0

# Isse upar centroid wala gaana itna chamakdaar hai ki asli de-esser chahiye
ASLI_CHAHIYE_CENTROID = 3200.0


def kitna(m: Measurement) -> float:
    """Kitne dB dabana hai - gaane ki chamak dekh kar."""
    if m.spectrum.centroid_hz > ASLI_CHAHIYE_CENTROID:
        return -2.0
    if m.spectrum.centroid_hz > 2400.0:
        return -1.2
    return 0.0


def halka(g: Graph, m: Measurement, p: Profile, config: Config = DEFAULT) -> Graph:
    """Sakri ghanti - hamesha lagi rehti hai.

    w=1.8 sakri rakhi hai taki aas-paas ki asli awaaz na mare. Chaudi
    ghanti lagane par gaana dabba-band lagne lagta hai.
    """
    if abs(p.deess_db) < 0.05:
        return g
    g.eq(SIBILANCE_HZ, p.deess_db, width_q=1.8,
         why=f"de-essing {p.deess_db} dB {SIBILANCE_HZ/1000:.1f} kHz par")
    return g


def asli_filter(m: Measurement, config: Config = DEFAULT) -> str | None:
    """Sach me dynamic de-esser - ek alag sub-graph.

    Seedhi maala me nahi aa sakta kyunki isme awaaz batni padti hai.
    Builder ise alag se jodta hai.

    Kaam kaise karta hai:
      1. awaaz ki do copy banao
      2. ek me sirf upar ka hissa rakho (6 kHz se upar)
      3. us upar wale hisse ko uski apni awaaz se dabao (sidechain)
      4. niche wale hisse ke saath wapas jod do

    Nateeja: 's' aane par hi upar ka hissa dabta hai, warna chhuta tak nahi.
    """
    if m.spectrum.centroid_hz <= ASLI_CHAHIYE_CENTROID:
        return None
    if not detect.hai("sidechaincompress"):
        return None

    # threshold 0.05 (lagbhag -26 dB) - 's' ki urja isse upar hi jati hai
    # ratio=4, attack=1 ms (jhonka pakadne ke liye tez), release=40 ms
    return (
        "asplit=3[dee_lo][dee_hi][dee_key];"
        f"[dee_lo]lowpass=f={SIBILANCE_HZ - 600:g}:p=1[dee_low];"
        f"[dee_hi]highpass=f={SIBILANCE_HZ - 600:g}:p=1[dee_high];"
        f"[dee_key]highpass=f={SIBILANCE_HZ:g}:p=2[dee_sc];"
        "[dee_high][dee_sc]sidechaincompress="
        "threshold=0.05:ratio=4:attack=1:release=40:makeup=1:detection=rms[dee_done];"
        "[dee_low][dee_done]amix=inputs=2:normalize=0"
    )
