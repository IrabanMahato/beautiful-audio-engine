# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Dynamic EQ - jo sirf tab kaam kare jab zarurat ho.

Aam EQ hamesha ek jaisa kaam karta hai. 3 kHz par -2 dB lagaya to wo har
pal -2 dB hi rahega - chahe us pal awaaz chubh rahi ho ya na rahi ho.

Nuksan ye ki zyadatar gaano me chubhan sirf kuch hisson me aati hai -
jab gayak zor se gaata hai, ya jab jhanjh bajti hai. Baki poore gaane me
wo -2 dB bekaar me awaaz ki jaan nikalta rehta hai.

Dynamic EQ sirf us pal dabata hai jab wo ilaka sach me tez ho jaye.
Baki waqt wo wahan hai hi nahi.

ffmpeg me ye seedha nahi milta. Par ek chaal hai: us ilake ko alag karo,
use uski apni awaaz se dabao (sidechain), phir wapas jod do. Jab ilaka
tez hoga tabhi dabega.

Ye mehnga hai - har band ke liye teen filter. Isliye sirf wahan lagta
hai jahan naap bata rahi ho ki sach me zarurat hai.
"""

from __future__ import annotations

from ..settings import DEFAULT, Config
from ..types import Measurement
from ..ffmpeg import detect

# Chubhan ka ilaka - yahi sabse zyada pareshan karta hai
HARSH_HZ = 3200.0


def chahiye_kya(m: Measurement) -> bool:
    """Dynamic EQ tabhi jab gaana sach me chamakdaar ho.

    Jo gaana pehle se bhaari ya santulit hai, usme ye lagana bekaar hai -
    kharcha hoga aur farak kuch nahi.
    """
    if m.spectrum.centroid_hz < 2800.0:
        return False
    if not detect.hai("sidechaincompress"):
        return False
    return True


def filter_banao(m: Measurement, config: Config = DEFAULT) -> str | None:
    """Chubhan ke ilake par dynamic dabav - ek alag sub-graph.

    Kaam kaise karta hai:
      1. pehle 2 kHz par do hisse - niche aur baaki
      2. "baaki" ko phir 5 kHz par do hisse - beech aur upar
      3. beech wale (2-5 kHz) ko uski apni awaaz se dabao
      4. teeno wapas jod do

    Nateeja: chubhan aane par hi wo ilaka dabta hai. Warna chhuta tak nahi.

    TEEN HISSE EK SAATH KYUN NAHI BAANTE - YE ASLI GALTI THI:

    Pehle teen hisse ek hi baar me bante the: ek lowpass 2k, ek bandpass
    2k-5k, ek highpass 5k - aur teeno jod diye jate the. ffmpeg koi galti
    nahi deta tha aur sunne me bhi bura nahi lagta tha.

    Par naap ne pakda: dyneq lagane se chubhan ka ilaka (2-5 kHz) poore
    mix ke muqable +2.3 dB UPAR chala jata tha. Yani jo filter chubhan
    GHATANE ke liye tha, wahi use badha raha tha.

    Wajah ek-pole filter ki dhalaan hai. Ek-pole lowpass 2 kHz par sirf
    6 dB/octave girta hai - 4 kHz par wo abhi bhi -6 dB par hai, yani
    "niche wale" hisse me 2-5 kHz ki awaaz bhari padi hai. Usi tarah
    ek-pole highpass 5 kHz wale hisse me 3 kHz ki awaaz maujood hai. Teeno
    jodne par wo ilaka teen jagah se aata hai - aur chadh jata hai.

    Do hisse (lowpass + highpass ek hi frequency par) jodne par sapaat
    rehta hai - ye to pehle se maloom tha. Par teen hisse ek saath baantne
    par ye baat laagu nahi hoti.

    Ilaj: ek baar me do hisse. Pehle 2 kHz par do, phir unme se upar wale
    ko 5 kHz par do. Har baar do-do, isliye har jod sapaat rehta hai, aur
    teeno ka jod bhi sapaat rehta hai.
    """
    if not chahiye_kya(m):
        return None

    lo = 2000.0
    hi = 5000.0

    # Jitna chamakdaar gaana, utna sakht threshold
    if m.spectrum.centroid_hz > 3600.0:
        thresh, ratio = 0.055, 3.0
    else:
        thresh, ratio = 0.075, 2.2

    return (
        # Pehla baantwara - 2 kHz par. Teesri copy sirf key ke liye hai,
        # wo jod me nahi jaati, isliye usse jod par koi asar nahi padta.
        "asplit=3[dq_lo][dq_rest][dq_key];"
        f"[dq_lo]lowpass=f={lo:g}:p=1[dq_low];"
        # Doosra baantwara - "baaki" ko 5 kHz par
        f"[dq_rest]highpass=f={lo:g}:p=1,asplit=2[dq_m][dq_h];"
        f"[dq_m]lowpass=f={hi:g}:p=1[dq_band];"
        f"[dq_h]highpass=f={hi:g}:p=1[dq_high];"
        f"[dq_key]highpass=f={lo:g}:p=2,lowpass=f={hi:g}:p=2[dq_sc];"
        f"[dq_band][dq_sc]sidechaincompress="
        f"threshold={thresh:g}:ratio={ratio:g}:attack=3:release=90:"
        f"makeup=1:detection=rms[dq_done];"
        "[dq_low][dq_done][dq_high]amix=inputs=3:normalize=0"
    )
