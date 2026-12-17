# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Awaaz ka rang badalne wale effect - bass, treble, gayak.

Bass ke teen star hain, aur yahi is engine ki sabse zyada maangi jane wali
cheez hogi.

Purane engine me "Bass Boost" tha par sunne me halka lagta tha - sirf
+5.5 dB ka EQ. Uski do kamiyan thi:

  1. EQ sirf wo badha sakta hai jo PEHLE SE HAI. Jis gaane me sub hai hi
     nahi, usme chadhane se kuch nahi milta - bas 150-200 Hz mota ho
     jata hai aur gaana bhaari lagta hai, gehra nahi.

  2. Bass badhane par awaaz chhat se takrane lagti hai, aur limiter use
     wapas daba deta hai. Nateeja: upar se dabi hui, niche se moti.

Dono ka ilaj yahan hai: asubboost sub BANATA hai, aur pehle se thoda
headroom banakar limiter ko pisne se bachate hain.
"""

from __future__ import annotations

from ..settings import DEFAULT, Config
from ..types import Measurement
from ..ffmpeg import detect
from .rack import register


def _bass(m: Measurement, config: Config, db: float, wet: float, naam: str) -> str:
    """Teeno star ka saanjha kaam."""
    hisse: list[str] = []

    # --- 1. sub banao ---
    # Sirf jo hai use chadhane se un gaano me kuch nahi milta jinme sub
    # hai hi nahi. asubboost naya sub paida karta hai.
    if detect.hai("asubboost"):
        # Jis gaane me sub pehle se bharpoor hai usme kam banao - warna
        # gaadha aur ghut-ta hua lagega
        kam = 1.0
        if m.spectrum.sub_energy > 0.025:
            kam = 0.55

        # DHYAN: asubboost me wet sirf 0 se 1 ke beech chalta hai. Seema se
        # bahar ki keemat par ffmpeg poore filter_complex ko "Numerical
        # result out of range" keh kar thukra deta hai - yani gaana bilkul
        # nahi bajta.
        #
        # Yahi keeda chain/low.py me bhi tha aur wahan theek kiya gaya tha,
        # par ye doosri jagah chhoot gayi thi. 'monster' star yahan 1.30
        # maangta hai; jab gaane me sub pehle se kam ho (kam = 1.0) to
        # seedhe 1.300 nikalta tha aur gaana ruk jata tha. Jis gaane me sub
        # bharpoor hota (kam = 0.55 -> 0.715) usme chal jata tha - isi liye
        # jaanch me bhi chhupa raha.
        #
        # Isliye yahan seema par rok lagti hai. Monster ki extra taakat
        # EQ se aati hai (monster_db strong_db se zyada hai), wet se nahi.
        asli_wet = min(wet * kam, 1.0)

        hisse.append(
            f"asubboost=dry=1:wet={asli_wet:.3f}:decay=0.68:feedback=0.80:"
            f"cutoff=100:slope=0.6:delay=20"
        )

    # --- 2. do ghanti ---
    # 50 Hz - mehsoos hone wala hissa (seene me)
    # 95 Hz - sunai dene wala punch (kick ka thump)
    hisse.append(f"equalizer=f=50:t=q:w=0.9:g={db * 0.75:.2f}")
    hisse.append(f"equalizer=f=95:t=q:w=1.3:g={db * 0.30:.2f}")

    # --- 3. gandlahat se bachna ---
    # Bass badhane par 250 Hz ke aas-paas ka hissa bhi uthta hai aur
    # gaana dabba-band lagne lagta hai. Use thoda dabana zaruri hai.
    hisse.append(f"equalizer=f=250:t=q:w=1.2:g={-db * 0.18:.2f}")

    # --- 4. jagah banao ---
    # Bina iske limiter ko sab kuch pisna padta hai, aur gaana upar se
    # dabi hui awaaz jaisa lagta hai.
    hisse.append(f"volume={-db * 0.35:.2f}dB")

    return ",".join(hisse)


@register("bass", "Bass Boost", "🔊", "halka sa gehra bass",
          takrav=("bass_strong", "bass_monster"), kram=30)
def bass(m: Measurement, config: Config = DEFAULT, taakat: float = 1.0) -> str | None:
    return _bass(m, config, config.bass.gentle_db * taakat, 0.55, "gentle")


@register("bass_strong", "Bass Boost+", "🔊", "tagda bass",
          takrav=("bass", "bass_monster"), kram=30)
def bass_strong(m: Measurement, config: Config = DEFAULT, taakat: float = 1.0) -> str | None:
    return _bass(m, config, config.bass.strong_db * taakat, 0.95, "strong")


@register("bass_monster", "Bass Monster", "💥", "jitna ho sake utna bass",
          takrav=("bass", "bass_strong"), kram=30)
def bass_monster(m: Measurement, config: Config = DEFAULT, taakat: float = 1.0) -> str | None:
    return _bass(m, config, config.bass.monster_db * taakat, 1.30, "monster")


@register("crisp", "Crisp", "✨", "upar ki awaaz saaf aur khuli", kram=40)
def crisp(m: Measurement, config: Config = DEFAULT, taakat: float = 1.0) -> str | None:
    """Chamak - par chubhan ke bina.

    Yahan bhi wahi usool: 4-6 kHz nahi chadhate (wahan chubhan hoti hai),
    11 kHz se upar chadhate hain (wahan khulapan hota hai).

    Aur sirf tab jab source me upar jagah bachi ho. Ghatiya bitrate wali
    file 15 kHz par kat jaati hai - uske upar chadhane se sirf shor uthega.
    """
    if m.spectrum.bandwidth_hz < 12500.0:
        return None
    db = 2.6 * taakat
    return (
        f"equalizer=f=11500:t=q:w=0.7:g={db:.2f},"
        f"equalizer=f=3200:t=q:w=1.5:g={-db * 0.35:.2f}"   # chubhan thodi aur kam
    )


@register("vocal", "Vocal Boost", "🎤", "gayak ki awaaz aage", kram=41)
def vocal(m: Measurement, config: Config = DEFAULT, taakat: float = 1.0) -> str | None:
    """Gayak ko aage laana - chillaye bina.

    Aam tarika hai 3 kHz chadha dena. Wahi sabse buri jagah hai - wahan
    chadhane se awaaz aage to aati hai, par chubhne lagti hai.

    Asli tarika alag hai:
      - 250 Hz ka gandla hissa dabao (gayak ke aas-paas jagah banti hai)
      - 1.8 kHz halka chadhao (yahan shabd saaf hote hain, chubhte nahi)
      - 180 Hz thoda dabao (gayak ki awaaz ka bhaaripan kam)

    Nateeja: gayak aage aata hai bina kisi cheez ke tez hue.
    """
    t = taakat
    return (
        f"equalizer=f=250:t=q:w=1.2:g={-1.8 * t:.2f},"
        f"equalizer=f=1800:t=q:w=1.4:g={1.6 * t:.2f},"
        f"equalizer=f=180:t=q:w=1.0:g={-1.0 * t:.2f}"
    )


@register("echo", "Echo", "🔁", "saaf sunai dene wali goonj", kram=74)
def echo(m: Measurement, config: Config = DEFAULT, taakat: float = 1.0) -> str | None:
    """Alag se sunai dene wali goonj - reverb se alag.

    Reverb me alag-alag goonj ghul kar kamra banati hai. Echo me har
    goonj alag sunai deti hai.

    Agar BPM pata ho to goonj ko beat par bithate hain - tab wo gaane ke
    saath chalti hai, uske khilaf nahi. Yahi wo chhoti si baat hai jo
    sasti goonj aur achhi goonj me farak laati hai.
    """
    if m.bpm:
        # Aadhi beat par - yahi sabse zyada sangeetmay lagta hai
        ms = int(60000.0 / m.bpm / 2)
        ms = max(60, min(600, ms))
    else:
        ms = 250
    d = 0.42 * taakat
    return f"aecho=0.8:0.85:{ms}|{ms * 2}:{d:.2f}|{d * 0.55:.2f}"
