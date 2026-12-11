# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Multiband compression - har ilake ko alag se sambhalna.

Aam compressor poori awaaz ko ek saath dekhta hai. Uski sabse badi kami
yahi hai: jab kick aata hai, to compressor poora gaana daba deta hai -
gayak ki awaaz bhi, jhanjh bhi. Isi ko "pumping" kehte hain, aur sasti
mastering ki yahi pehchaan hai.

Multiband me awaaz teen hisso me banti hai, aur har hissa apna khayal
rakhta hai. Kick aane par sirf niche wala hissa dabta hai. Upar sab
waisa ka waisa rehta hai.

Nateeja: gaana jyada "tay" aur sambhla hua lagta hai, bina kuchle.

Ye chain ka sabse mehnga hissa hai - teen crossover aur teen compressor.
Isliye ye sirf un gaano par chalta hai jinhe sach me zarurat hai.
"""

from __future__ import annotations

from ..settings import DEFAULT, Config
from ..types import Measurement
from ..ffmpeg import detect

# Crossover - kahan-kahan se baantna hai.
# 200 Hz: bass aur baki ke beech
# 3 kHz: beech ki awaaz aur upar ki chamak ke beech
LOW_HZ = 200.0
HIGH_HZ = 3000.0


def chahiye_kya(m: Measurement) -> bool:
    """Multiband tabhi jab sach me fayda ho.

    Teen haal me lagana banta hai:
      - gaana khula hua hai (crest zyada) - tab baandhne se fayda hai
      - bass aur baki ka santulan bigda hua hai
      - gaana upar-niche jata hai

    Pehle se kuchle hue gaane par lagana bekaar hai - wahan sambhalne ko
    kuch bacha hi nahi.
    """
    if m.is_squashed:
        return False
    if m.dynamics.crest_db > 16.0:
        return True
    if m.spectrum.sub_energy > 0.035:         # bass bahut bhaari
        return True
    return False


def filter_banao(m: Measurement, config: Config = DEFAULT) -> str | None:
    """Teen band ka compressor - ek alag sub-graph.

    Seedhi maala me nahi aata kyunki awaaz baantni padti hai. Builder ise
    alag se jodta hai.

    Har band ki apni setting hai, aur wajah alag-alag hai:

      NICHE (0-200 Hz)   - dhima attack (40 ms) taki kick ka thump poora
                           nikal jaye.

      BEECH (200-3k)     - yahan gayak aur zyadatar saaz hote hain. Sabse
                           halka sulook - yahi gaane ki jaan hai.

      UPAR (3k+)         - tez attack (5 ms) taki jhanjh ke jhonke pakde
                           jayein, par ratio kam taki chamak na mare.

    HAD (threshold) KA KHAAS DHYAN - YAHAN EK ASLI GALTI HO CHUKI HAI:

    Pehle teeno band ki had lagbhag ek jaisi thi (-20, -18, -16) aur niche
    wale band ka ratio sabse zyada (2.8). Sunne me theek lagta tha, aur
    ffmpeg koi galti nahi deta tha.

    Par naap ne pakda: multiband lagane par chubhan ka ilaka (2-5 kHz)
    poore mix ke muqable +4.2 dB UPAR chala jata tha, aur hawa +5.7 dB.
    Yani wo cheez jo is engine ka asli wada hai - awaaz narm rahegi, tez
    nahi - wahi yahan toot rahi thi.

    Wajah seedhi hai: kisi bhi gaane me bass sabse tez hota hai, upar ka
    hissa sabse dheema. Teeno par ek jaisi had rakhne ka matlab hai ki
    bass had se bahut upar hota hai aur poora dab jata hai, jabki upar ka
    hissa had tak pahunchta hi nahi aur bilkul nahi dabta. Teen band jod
    dene par nateeja ek jhuka hua (tilted) mix - chamakdaar aur teekha.

    Ilaj: har band ki had us band ke apne star ke hisaab se. Bass sabse
    tez hai, isliye uski had sabse UPAR (-12). Upar ka hissa sabse dheema
    hai, isliye uski had sabse NICHE (-24). Ratio bhi lagbhag barabar
    (1.8/1.6/1.8), kyunki ek band ko dusron se zyada dabana wahi jhukav
    paida karta hai.

    Naap ke baad: chubhan ka ilaka +0.5 dB, hawa +0.6 dB - yani lagbhag
    sapaat. Aur kaam phir bhi hota hai, kyunki pumping rukti band ALAG
    hone se hai, ratio ki gehrai se nahi.
    """
    if not chahiye_kya(m):
        return None
    if not detect.hai("acompressor"):
        return None

    def comp(thresh_db: float, ratio: float, attack: float, release: float) -> str:
        t = 10 ** (thresh_db / 20.0)
        return (
            f"acompressor=threshold={t:.6f}:ratio={ratio:g}:"
            f"attack={attack:g}:release={release:g}:"
            f"makeup=1:knee=6:detection=rms:link=average"
        )

    # Baantwara DO-DO ka hai, teen ek saath ka nahi.
    #
    # Pehle 200 Hz par do hisse, phir upar wale ko 3 kHz par do. Har jod
    # me sirf do hisse - lowpass aur highpass ek hi frequency par, dono
    # p=1 - aur aisa jod sapaat rehta hai.
    #
    # Teen hisse ek saath baantna galat hai: ek-pole filter sirf
    # 6 dB/octave girta hai, isliye "niche" wale hisse me beech ki awaaz
    # bhi bhari padti hai aur "upar" wale me bhi. Teeno jodne par beech ka
    # ilaka teen jagah se aata hai aur chadh jata hai. Chain/dyneq.py me
    # isi galti ka poora hisaab likha hai - wahan +2.3 dB chadha tha.
    return (
        "asplit=2[mb_a][mb_b];"
        f"[mb_a]lowpass=f={LOW_HZ:g}:p=1,{comp(-12.0, 1.8, 40, 280)}[mb_low];"
        f"[mb_b]highpass=f={LOW_HZ:g}:p=1,asplit=2[mb_c][mb_d];"
        f"[mb_c]lowpass=f={HIGH_HZ:g}:p=1,{comp(-18.0, 1.6, 25, 220)}[mb_mid];"
        f"[mb_d]highpass=f={HIGH_HZ:g}:p=1,{comp(-24.0, 1.8, 5, 120)}[mb_high];"
        "[mb_low][mb_mid][mb_high]amix=inputs=3:normalize=0"
    )
