# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Saari naapein ek saath - yahi gaane ka poora parichay banata hai.

Do kaam hote hain yahan:

  naapo()   - saari naapein ek saath chalata hai aur ek Measurement banata
              hai. Yahi MongoDB me jata hai, ek baar, hamesha ke liye.

  faisla()  - us naap ko dekhkar tay karta hai ki kya-kya lagana hai.
              Ye har baar chalta hai (sasta hai), kyunki settings badal
              sakti hain bina gaane ke badle.

Dono alag isliye hain ki naap gaane ki apni cheez hai aur faisla hamari.
Kal hum chain badlenge to naap dobara nahi karni padegi.
"""

from __future__ import annotations

import asyncio

from ..errors import AnalysisFailed, AnalysisTimeout
from ..settings import DEFAULT, Config
from ..types import Measurement, Profile
from ..ffmpeg.probe import duration_aur_format
from . import content, dynamics, key, loudness, quality, silence, spectrum, stereo, tempo


async def naapo(
    source: str,
    *,
    config: Config = DEFAULT,
    with_tempo: bool = True,
    with_key: bool = True,
) -> Measurement:
    """Gaane ka poora parichay.

    Saari naapein SAATH-SAATH chalti hain, ek ke baad ek nahi. Alag-alag
    chalane par aath ffmpeg baari-baari chalte aur kul waqt teen guna ho
    jata. Saath chalane par sabse dheemi jitna hi lagta hai.

    Yahi wo das-pandrah second hai jo assistant VC me chadhne se PEHLE
    lagte hain. Baad me nahi - warna banda VC me chup baitha bot dekhta
    hai aur samajhta hai ki atak gaya.
    """
    tmo = config.analysis.timeout_s

    kaam = [
        duration_aur_format(source, timeout=tmo),
        loudness.poora_naap(source, config=config, timeout=tmo),
        dynamics.naapo(source, config=config, timeout=tmo),
        spectrum.naapo(source, config=config, timeout=tmo),
        stereo.naapo(source, config=config, timeout=tmo),
        content.naapo(source, config=config, timeout=tmo),
        silence.naapo(source, config=config, timeout=tmo),
    ]
    # Tempo aur key dono bhaari hain (poora PCM padhte hain), isliye inhe
    # band karne ka rasta rakha hai - radio jaisi jagah par jahan ek hi
    # gaana baar-baar nahi bajta, inka faayda kam hai.
    if with_tempo:
        kaam.append(tempo.naapo(source, config=config, timeout=tmo))
    if with_key:
        kaam.append(key.naapo(source, config=config, timeout=tmo))

    try:
        nateeje = await asyncio.wait_for(
            asyncio.gather(*kaam, return_exceptions=True),
            timeout=tmo,
        )
    except asyncio.TimeoutError:
        raise AnalysisTimeout(
            f"naap {tmo}s me poori nahi hui"
        ) from None

    info, loud, dyn, spec, st, kya, chup = nateeje[:7]
    aage = 7
    bpm = None
    sur = None
    if with_tempo:
        bpm = nateeje[aage] if len(nateeje) > aage else None
        aage += 1
    if with_key:
        sur = nateeje[aage] if len(nateeje) > aage else None

    # Loudness ke bina kuch nahi ho sakta - wahi poori chain chalati hai.
    # Baaki koi naap na mile to kaam chal jata hai, bas thoda andha ho jata hai.
    if isinstance(loud, BaseException):
        raise AnalysisFailed(f"loudness naap nahi hui: {loud}")

    if isinstance(info, BaseException):
        info = {"duration": 0.0, "sample_rate": config.analysis.sample_rate, "channels": 2}
    if isinstance(dyn, BaseException):
        dyn = _khaali_dynamics()
    if isinstance(spec, BaseException):
        spec = _khaali_spectrum()
    if isinstance(st, BaseException):
        st = _khaali_stereo()
    if isinstance(bpm, BaseException):
        bpm = None
    if isinstance(sur, BaseException):
        sur = None
    if isinstance(kya, BaseException):
        kya = None
    if isinstance(chup, BaseException):
        chup = (0.0, 0.0)

    return Measurement(
        duration=float(info.get("duration", 0.0)),
        sample_rate=int(info.get("sample_rate", config.analysis.sample_rate)),
        channels=int(info.get("channels", 2)),
        loudness=loud,
        dynamics=dyn,
        spectrum=spec,
        stereo=st,
        bpm=bpm,
        key=sur,
        content=kya,
        lead_silence=round(float(chup[0]), 3),
        tail_silence=round(float(chup[1]), 3),
        source=None,          # URL yahan nahi rakhte - wo badalta rehta hai
    )


def faisla(m: Measurement, config: Config = DEFAULT) -> Profile:
    """Naap dekhkar tay karo ki kya-kya lagana hai.

    Har faisle ke saath ek chhoti si wajah bhi likhte hain. Wo report me
    jati hai, aur jab kabhi kuch ajeeb lage to wahin se pata chalta hai ki
    engine ne aisa kyun kiya.
    """
    p = Profile()

    # --- sabse pehle source ka darja ---
    # Ye sabse pehle hona chahiye, kyunki iske nateeje par aage ke aadhe
    # faisle tike hain. Kharab source par chamkane wali cheezein lagana
    # ulta nuksaan karta hai - wo gaane ko nahi, uske shor ko chamkati hain.
    p.quality = quality.ank(m.spectrum, m.dynamics)
    chhoot = quality.chhoot(p.quality)
    p.allow_exciter = bool(chhoot["exciter"])
    p.allow_wide = bool(chhoot["stereo_wide"])
    p.compress_guna = float(chhoot["compress_guna"])
    p.notes.extend(quality.wajah(p.quality, m.spectrum, m.dynamics))

    # --- kya baj raha hai ---
    # Sangeet ke liye bani chain baat par ulti padti hai. Bass gadhla kar
    # deta hai, widening awaaz ko do taraf se aata hua bana deti hai.
    baat = m.content == content.SPEECH
    if baat:
        p.allow_wide = False
        p.notes.append(
            "baat lagti hai (sangeet nahi) - widening band ki, de-essing tez ki"
        )
    elif m.content == content.MIXED:
        p.notes.append("sangeet aur baat dono hain - narm setting li")

    # --- shuru-ant ki chuppi ---
    p.trim_lead, p.trim_tail = silence.kaatna_hai(m.lead_silence, m.tail_silence)
    if p.trim_lead > 0.0 or p.trim_tail > 0.0:
        p.notes.append(silence.wajah(m.lead_silence, m.tail_silence))

    # --- kitna uthana ---
    p.gain_db = loudness.kitna_uthana(m.loudness, config)
    if p.gain_db > 0:
        p.notes.append(f"{p.gain_db:+.1f} dB uthaya ({m.loudness.integrated:.1f} LUFS tha)")
    elif p.gain_db < 0:
        p.notes.append(f"{p.gain_db:.1f} dB giraya ({m.loudness.integrated:.1f} LUFS tha)")

    # --- sub-kick, gaane ke apne bass ko dekh kar ---
    p.kick_db = spectrum.kick_kitna(m.spectrum, config)
    if baat:
        # Bolne wali awaaz me sub jaisa kuch hota hi nahi. Usme sub daalne
        # se awaaz bhaari aur gadhli ho jaati hai - saaf nahi.
        p.kick_db = 0.0
        p.notes.append("sub-kick nahi lagaya (baat hai, usme sub ka kaam nahi)")
    elif chhoot["kick_guna"] != 1.0:
        p.kick_db = round(p.kick_db * float(chhoot["kick_guna"]), 2)
        if p.kick_db > 0:
            p.notes.append(f"sub-kick +{p.kick_db} dB (kamzor source hai, kam rakha)")
    elif p.kick_db > 0:
        p.notes.append(f"sub-kick +{p.kick_db} dB (sub kam tha)")
    else:
        p.notes.append("sub-kick nahi lagaya (bass pehle se bharpoor)")

    # --- upar ki hawa ---
    p.air_db = spectrum.air_kitna(m.spectrum, config)
    if p.air_db > 0 and not p.allow_exciter:
        # Yahi wo jagah hai jahan source ka darja sach me kaam aata hai.
        # Kamzor source par hawa badhane se gaana nahi khulta - uski
        # encoding ki ghar-ghar upar aa jaati hai.
        p.air_db = 0.0
        p.notes.append("hawa nahi badhai - source kamzor hai, usse sirf shor uthta")
    elif p.air_db > 0:
        p.notes.append(f"hawa +{p.air_db} dB {config.softness.air_hz/1000:.0f} kHz par")
    elif m.spectrum.bandwidth_hz < config.softness.air_hz + 1500:
        p.notes.append(
            f"hawa nahi badhai - source {m.spectrum.bandwidth_hz/1000:.1f} kHz par hi kat gaya hai"
        )

    # --- shor hatana ---
    # Kamzor source me lagbhag hamesha shor hota hai - purani recording ka
    # hiss, phone ka pankha, kam bitrate ka kachra. Ache source par denoise
    # lagana nuksaan karta hai, kyunki wo asli awaaz ka hissa bhi kha jata
    # hai. Isliye sirf kamzor par.
    p.needs_denoise = bool(chhoot["denoise"])
    if p.needs_denoise:
        p.notes.append("shor hatane wala lagaya (kamzor source hai)")

    # --- fati hui awaaz ---
    p.needs_declip = dynamics.kya_declip_chahiye(m.dynamics)
    if p.needs_declip:
        p.notes.append(f"declip lagaya ({m.dynamics.clipped_pct:.2f}% sample chhat par the)")

    # --- upar-niche jata gaana ---
    # Baat me iski zarurat sangeet se zyada hoti hai: bolne wala kabhi mic
    # ke paas aata hai, kabhi door chala jata hai, aur sunne wale ko
    # baar-baar volume chhuna padta hai. Isliye baat par had 6 rakhi hai.
    had = 6.0 if baat else 8.0
    p.needs_stabilize = m.loudness.lra > had
    if p.needs_stabilize:
        p.notes.append(
            f"sthir kiya (LRA {m.loudness.lra:.1f}, {had:.0f} se upar)"
        )

    # --- pehle se kuchla hua ---
    if m.is_squashed:
        p.notes.append(
            f"pehle se kuchla hua (crest {m.dynamics.crest_db:.1f} dB) - "
            f"compressor halka rakha"
        )

    # --- "sa" ki chubhan ---
    # Jo gaana pehle se chamakdaar hai usme de-essing zyada chahiye
    if m.spectrum.centroid_hz > 3200:
        p.deess_db = -2.0
        p.notes.append("de-essing lagai (gaana chamakdaar hai)")
    elif m.spectrum.centroid_hz > 2400:
        p.deess_db = -1.2

    if baat:
        # Bolte waqt "sa", "sha", "cha" seedhe mic me jate hain aur headphone
        # me kaan chubhte hain. Gaane me ye awaazein sangeet ke neeche dabi
        # rehti hain, baat me nangi hoti hain - isliye yahan zyada chahiye.
        p.deess_db = min(p.deess_db, -2.5)

    # --- phase ka khatra ---
    if stereo.kya_phase_kharab(m.stereo):
        p.notes.append(
            f"phase ulti hai (correlation {m.stereo.correlation:.2f}) - "
            f"mono me gayab ho jati, side dabaya"
        )

    if m.stereo.is_fake_stereo:
        p.notes.append("nakli stereo - widening nahi lagai")

    return p


def _khaali_dynamics():
    from ..types import Dynamics
    return Dynamics(crest_db=12.0, clipped_pct=0.0, dc_offset=0.0)


def _khaali_spectrum():
    from ..types import Spectrum
    return Spectrum(centroid_hz=2000.0, sub_energy=0.01, air_energy=0.001, bandwidth_hz=16000.0)


def _khaali_stereo():
    from ..types import StereoInfo
    return StereoInfo(correlation=0.7, width=0.3, is_fake_stereo=False)
