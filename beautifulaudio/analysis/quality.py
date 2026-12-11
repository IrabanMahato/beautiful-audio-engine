# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Source kitna acha hai - aur uske hisaab se chain ko kitna chhoot deni hai.

Ye naap sabse zyada kaam ki hai aur sabse kam dikhti hai.

ASLI DIKKAT:
Bot ko source par koi chunav nahi hota. Jo mila wahi bajana hai. Aur jo
milta hai wo bahut alag-alag hota hai:

  - koi gaana 256 kbps ka saaf opus hai
  - koi 64 kbps ka purana mp3, jo 11 kHz par hi kat gaya hai
  - koi kisi ke phone se record kiya hua, jisme pankha bhi sunai deta hai
  - koi pehle hi teen baar re-encode ho chuka hai

In sab par ek hi chain chalana sabse badi galti hai. Ghatiya source par
chamak badhane se sirf uska shor chamakta hai. Us par stereo chaudi karne
se uski encoding ki gadbad khul kar saamne aa jaati hai. Jo cheez acha
source ko behtar banati hai, wahi kharab source ko aur kharab karti hai.

Isliye pehle source ko number dete hain - 0 se 100 - aur uske hisaab se
chain ko ya chhoot dete hain ya rok dete hain.

NUMBER KAHAN SE AATA HAI:
Chaar cheezein dekhte hain, aur chaaron ki apni saza hai:

  bandwidth  - asli awaaz kahan tak jaati hai. 20 kHz = poora, 15 kHz =
               thik-thak encode, 11 kHz = ghatiya. Yahi sabse bada gawah
               hai, kyunki encoder sabse pehle upar ka hissa kaatta hai.
  clipping   - kitne sample chhat se takra rahe hain. Takrane ka matlab
               hai ki awaaz pehle hi fat chuki hai, aur wo wapas nahi aati.
  crest      - choti aur ausat ka antar. Bahut kam ho to gaana pehle se
               kuchla hua hai (loudness war wala mastering).
  dc offset  - awaaz ka kendra shunya se hata hua. Ghatiya recording ki
               nishaani, aur headroom bhi khaata hai.
"""

from __future__ import annotations

from ..types import Dynamics, Measurement, Spectrum

# Bandwidth ke paDaav. Inhe maine ffmpeg se khud naap kar tay kiya:
# 128 kbps mp3 lagbhag 16 kHz par kat ta hai, 64 kbps 11 kHz par.
POORA_HZ = 19000.0      # isse upar - kuch nahi kata, ya lossless hai
ACHA_HZ = 15500.0       # thik-thak encode (128 kbps ke aas-paas)
CHALAU_HZ = 13000.0     # kam bitrate, par chal jata hai
GHATIYA_HZ = 11000.0    # isse niche - saaf dikhta hai ki bahut kata hai

# Isse niche number ho to chain ko sambhal kar chalna hai
SAMBHAL_KE = 55.0
# Isse niche - source itna bura hai ki chamkane wali koi cheez nahi lagani
KHARAB = 35.0


def ank(
    spectrum: Spectrum,
    dynamics: Dynamics,
    *,
    bitrate: int | None = None,
) -> float:
    """Source ka number - 0 (bekaar) se 100 (saaf).

    bitrate pata ho to de dein. Par uspar poora bharosa nahi karte: file
    256 kbps ki ho sakti hai aur andar 64 kbps wala gaana re-encode kiya
    gaya ho. Aisa aam hai. Spectrum jhooth nahi bolta, header bolta hai -
    isliye bitrate ko sirf thoda wazan dete hain.
    """
    n = 100.0

    # --- bandwidth: sabse bada gawah ---
    bw = spectrum.bandwidth_hz
    if bw >= POORA_HZ:
        pass                                   # kuch nahi kata
    elif bw >= ACHA_HZ:
        n -= 6.0
    elif bw >= CHALAU_HZ:
        n -= 18.0
    elif bw >= GHATIYA_HZ:
        n -= 32.0
    else:
        n -= 48.0

    # --- clipping: fati hui awaaz wapas nahi aati ---
    c = dynamics.clipped_pct
    if c > 1.0:
        n -= 25.0
    elif c > 0.3:
        n -= 15.0
    elif c > 0.05:
        n -= 7.0

    # --- crest: pehle se kuchla hua ---
    cr = dynamics.crest_db
    if cr < 6.0:
        n -= 18.0
    elif cr < 8.0:
        n -= 10.0
    elif cr < 10.0:
        n -= 4.0

    # --- DC offset ---
    if abs(dynamics.dc_offset) > 0.01:
        n -= 8.0
    elif abs(dynamics.dc_offset) > 0.003:
        n -= 3.0

    # --- bitrate ki thodi gawahi ---
    if bitrate:
        kbps = bitrate / 1000.0
        if kbps < 80:
            n -= 6.0
        elif kbps < 128:
            n -= 2.0

    return round(max(0.0, min(100.0, n)), 1)


def se_naap(m: Measurement, bitrate: int | None = None) -> float:
    """Poori naap se seedha number."""
    return ank(m.spectrum, m.dynamics, bitrate=bitrate)


def darja(n: float) -> str:
    """Number ko naam - report me number se naam zyada kaam ka hai."""
    if n >= 85:
        return "saaf"
    if n >= 70:
        return "acha"
    if n >= SAMBHAL_KE:
        return "chalau"
    if n >= KHARAB:
        return "kamzor"
    return "bahut kharab"


def chhoot(n: float) -> dict[str, bool | float]:
    """Is source par chain ko kya karne dena hai aur kya nahi.

    Yahi is file ka asli kaam hai. Number sirf report ke liye hota, agar
    uske hisaab se kuch badalta na ho.
    """
    kamzor = n < SAMBHAL_KE
    kharab = n < KHARAB
    return {
        # Chamkane wali cheezein - kharab source par ye sirf shor chamkati hain
        "exciter": not kamzor,
        "air": not kamzor,
        # Stereo chaudi karna - kharab encode ki gadbad khol deta hai
        "stereo_wide": not kamzor,
        # Shor hatana - kharab source par iski zarurat zyada hai
        "denoise": kamzor,
        # Sub-kick - har source par theek hai, par kharab par kam
        "kick_guna": 0.6 if kamzor else 1.0,
        # Bahut kharab source par compressor halka - warna shor pump karta hai
        "compress_guna": 0.5 if kharab else (0.8 if kamzor else 1.0),
    }


def wajah(n: float, spectrum: Spectrum, dynamics: Dynamics) -> list[str]:
    """Number kyun itna aaya - ek-ek wajah alag line me."""
    baatein = [f"source ka darja: {darja(n)} ({n:.0f}/100)"]

    bw = spectrum.bandwidth_hz
    if bw < GHATIYA_HZ:
        baatein.append(
            f"asli awaaz sirf {bw / 1000:.1f} kHz tak hai - bahut kam bitrate "
            f"ka source, upar chamkane layak kuch nahi"
        )
    elif bw < ACHA_HZ:
        baatein.append(f"asli awaaz {bw / 1000:.1f} kHz par kat gayi hai")

    if dynamics.clipped_pct > 0.05:
        baatein.append(
            f"{dynamics.clipped_pct:.2f}% sample chhat par the - awaaz pehle se "
            f"fati hui hai"
        )
    if dynamics.crest_db < 8.0:
        baatein.append(
            f"crest sirf {dynamics.crest_db:.1f} dB - gaana pehle se kuchla hua "
            f"hai, compressor halka rakha"
        )
    if abs(dynamics.dc_offset) > 0.003:
        baatein.append(
            f"DC offset {dynamics.dc_offset:+.4f} - ghatiya recording, headroom "
            f"kha raha tha, hata diya"
        )

    if n < SAMBHAL_KE:
        baatein.append(
            "source kamzor hai - exciter, hawa aur widening band kar di, "
            "warna inse sirf iska shor ubharta"
        )
    return baatein
