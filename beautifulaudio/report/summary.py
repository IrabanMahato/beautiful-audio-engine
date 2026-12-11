# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Insaan ke padhne layak report - "is gaane ke saath kya kiya gaya".

YE FILE KYUN BANI:
Purane engine me sabse badi dikkat ye nahi thi ki wo kuch galat karta tha.
Dikkat ye thi ki jab kuch galat lagta tha, pata karne ka koi rasta nahi
tha. Koi kehta "bass kam hai" - aur jawab me sirf andaza hota tha.

Ab engine har faisle ke saath uski wajah likhta hai (Profile.notes). Ye
file un wajahon ko aise sajati hai ki Telegram par seedha bheja ja sake.

Teen naap ke roop hain:
  chhota()  - do line, /play ke jawab me dikhane layak
  poora()   - saari naap aur saare faisle, /quality jaisa command
  markdown()- Telegram ke liye saja hua, monospace table ke saath
"""

from __future__ import annotations

from ..settings import DEFAULT, Config
from ..types import Measurement, Profile
from ..analysis import quality as quality_mod
from . import metrics


def chhota(m: Measurement, p: Profile | None = None) -> str:
    """Do line - jo gaana shuru hote hi dikh sakti hai."""
    pehli = metrics.ek_line(m)
    if p is None:
        return pehli

    kaam = []
    if abs(p.gain_db) > 0.1:
        kaam.append(f"{p.gain_db:+.1f} dB")
    if p.kick_db > 0:
        kaam.append(f"sub +{p.kick_db:.1f}")
    if p.air_db > 0:
        kaam.append(f"hawa +{p.air_db:.1f}")
    if p.needs_stabilize:
        kaam.append("sthir")
    if p.needs_declip:
        kaam.append("declip")
    if p.needs_denoise:
        kaam.append("denoise")
    if p.trim_lead > 0:
        kaam.append(f"shuru se {p.trim_lead:.0f}s kaata")
    if not kaam:
        kaam.append("kuch badalne ki zarurat nahi thi")
    return pehli + "\n" + " · ".join(kaam)


def poora(
    m: Measurement,
    p: Profile | None = None,
    *,
    config: Config = DEFAULT,
) -> str:
    """Poori report - naap, faisle aur wajahein."""
    t = config.targets
    q = quality_mod.se_naap(m)

    lines: list[str] = []
    lines.append("=== NAAP ===")
    lines.append(f"  lambai        : {m.duration:.1f}s")
    lines.append(f"  awaaz         : {m.loudness.integrated:.1f} LUFS "
                 f"(nishana {t.integrated_lufs:g})")
    lines.append(f"  true peak     : {m.loudness.true_peak:.1f} dBTP "
                 f"(chhat {t.true_peak_dbtp:g})")
    lines.append(f"  upar-niche    : LRA {m.loudness.lra:.1f}"
                 + ("  <- 8 se upar, sthir karna padega" if m.is_wild else ""))
    lines.append(f"  crest         : {m.dynamics.crest_db:.1f} dB"
                 + ("  <- pehle se kuchla hua" if m.is_squashed else ""))
    if m.dynamics.clipped_pct > 0.01:
        lines.append(f"  phata hua     : {m.dynamics.clipped_pct:.2f}% sample chhat par")
    lines.append(f"  rang          : centroid {m.spectrum.centroid_hz:.0f} Hz, "
                 f"sub {m.spectrum.sub_energy * 100:.1f}%, "
                 f"hawa {m.spectrum.air_energy * 100:.2f}%")
    lines.append(f"  source        : {m.spectrum.bandwidth_hz / 1000:.1f} kHz tak "
                 f"({quality_mod.darja(q)}, {q:.0f}/100)")
    lines.append(f"  stereo        : width {m.stereo.width:.2f}, "
                 f"correlation {m.stereo.correlation:.2f}"
                 + ("  <- nakli stereo" if m.stereo.is_fake_stereo else ""))
    if m.bpm:
        lines.append(f"  raftaar       : {m.bpm:.1f} BPM")
    if m.key:
        from ..mix import harmonic
        code = harmonic.camelot(m.key)
        lines.append(f"  sur           : {m.key}" + (f" (Camelot {code})" if code else ""))
    if m.content:
        lines.append(f"  kya hai       : {m.content}")
    if m.lead_silence > 0.5 or m.tail_silence > 0.5:
        lines.append(f"  chuppi        : shuru {m.lead_silence:.1f}s, "
                     f"ant {m.tail_silence:.1f}s")

    if p is None:
        return "\n".join(lines)

    lines.append("")
    lines.append("=== KYA KIYA, AUR KYUN ===")
    if p.notes:
        for n in p.notes:
            lines.append(f"  - {n}")
    else:
        lines.append("  - kuch badalne ki zarurat nahi thi")
    return "\n".join(lines)


def markdown(
    m: Measurement,
    p: Profile | None = None,
    *,
    config: Config = DEFAULT,
) -> str:
    """Telegram ke liye - monospace block me poori report.

    Telegram markdown me table nahi chalti, isliye monospace block
    (```) me daal dete hain. Usme jagah ginti hai aur sab kuch sidha
    dikhta hai, chahe phone ho ya laptop.
    """
    return "```\n" + poora(m, p, config=config) + "\n```"


def jhande_line(m: Measurement, config: Config = DEFAULT) -> str:
    """Sirf wo baatein jo dhyan maangti hain - ek line me.

    Jab sab theek hota hai to ye khaali rehti hai, aur yahi iska faida
    hai: log me sirf wahi gaane dikhte hain jin par kuch tha.
    """
    j = metrics.jhande(m, config)
    naam = {
        "dheema_hai": "dheema",
        "tez_hai": "bahut tez",
        "kuchla_hua": "kuchla hua",
        "upar_niche": "upar-niche",
        "phata_hua": "phata hua",
        "nakli_stereo": "nakli stereo",
        "ulti_phase": "ulti phase",
        "sub_kam": "sub kam",
        "kata_hua_source": "source kata hua",
        "baat_hai": "baat hai",
        "shuru_me_chuppi": "shuru me chuppi",
        "purani_naap": "purani naap",
    }
    mile = [naam[k] for k, v in j.items() if v and k in naam]
    return ", ".join(mile)
