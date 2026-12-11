# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Naap ko number ke roop me nikalna - machine ke liye, insaan ke liye nahi.

Do jagah ye kaam aata hai:

  - bot ka /quality jaisa command, jo naap seedha dikhata hai
  - baad me kabhi jaanch karni ho ki "us din ye gaana aisa kyun baja tha"

Yahan koi faisla nahi hota, koi raay nahi hoti. Sirf jo napa gaya wo
saaf-saaf dict me rakh dete hain. Raay summary.py ka kaam hai.
"""

from __future__ import annotations

from ..settings import DEFAULT, Config
from ..types import Measurement, Profile
from ..analysis import content as content_mod
from ..analysis import quality as quality_mod


def naap_dict(m: Measurement) -> dict:
    """Poori naap, ek chapti dict me.

    Chapta (flat) jaanbujh kar rakha hai - JSON me daalna ho, log me
    likhna ho, ya kisi table me dikhana ho, teeno jagah chapta dhaancha
    aasan padta hai.
    """
    return {
        "duration_s": round(m.duration, 2),
        "sample_rate": m.sample_rate,
        "channels": m.channels,

        "lufs": m.loudness.integrated,
        "true_peak_dbtp": m.loudness.true_peak,
        "lra": m.loudness.lra,

        "crest_db": m.dynamics.crest_db,
        "clipped_pct": m.dynamics.clipped_pct,
        "dc_offset": m.dynamics.dc_offset,

        "centroid_hz": m.spectrum.centroid_hz,
        "sub_energy": m.spectrum.sub_energy,
        "air_energy": m.spectrum.air_energy,
        "bandwidth_hz": m.spectrum.bandwidth_hz,

        "correlation": m.stereo.correlation,
        "width": m.stereo.width,
        "fake_stereo": m.stereo.is_fake_stereo,

        "bpm": m.bpm,
        "key": m.key,
        "content": m.content,
        "lead_silence_s": m.lead_silence,
        "tail_silence_s": m.tail_silence,

        "quality": quality_mod.se_naap(m),
        "schema": m.schema,
    }


def faisla_dict(p: Profile) -> dict:
    """Jo faisle liye gaye - number ke roop me."""
    return {
        "gain_db": p.gain_db,
        "kick_db": p.kick_db,
        "air_db": p.air_db,
        "deess_db": p.deess_db,
        "declip": p.needs_declip,
        "stabilize": p.needs_stabilize,
        "denoise": p.needs_denoise,
        "quality": p.quality,
        "allow_exciter": p.allow_exciter,
        "allow_wide": p.allow_wide,
        "compress_guna": p.compress_guna,
        "trim_lead_s": p.trim_lead,
        "trim_tail_s": p.trim_tail,
    }


def jhande(m: Measurement, config: Config = DEFAULT) -> dict[str, bool]:
    """Haan/na wale jawab - jo seedha dikhane layak hain.

    Ye wahi sawal hain jo baar-baar poochhe jate hain jab kuch ajeeb lagta
    hai: "gaana dheema kyun hai", "bass kyun nahi hai", "awaaz phat kyun
    rahi hai". Har sawal ka jawab yahan ek haan ya na hai.
    """
    t = config.targets
    return {
        "dheema_hai": m.loudness.integrated < t.integrated_lufs - 3.0,
        "tez_hai": m.loudness.integrated > t.integrated_lufs + 3.0,
        "kuchla_hua": m.is_squashed,
        "upar_niche": m.is_wild,
        "phata_hua": m.dynamics.clipped_pct > 0.05,
        "nakli_stereo": m.stereo.is_fake_stereo,
        "ulti_phase": m.stereo.correlation < 0.0,
        "sub_kam": m.spectrum.sub_energy < 0.004,
        "kata_hua_source": m.spectrum.bandwidth_hz < 15500.0,
        "baat_hai": m.content == content_mod.SPEECH,
        "shuru_me_chuppi": m.lead_silence > 1.0,
        "purani_naap": m.is_stale,
    }


def ek_line(m: Measurement) -> str:
    """Log ki ek line - jo pm2 ke log me chhapegi.

    Jaanbujh kar chhoti rakhi hai. Log me lambi line kaam nahi aati,
    kyunki use koi padhta nahi - sirf jab kuch galat hota hai tab aankh
    daudai jaati hai, aur tab chhoti line hi dikhti hai.
    """
    hisse = [
        f"{m.duration:.0f}s",
        f"{m.loudness.integrated:.1f} LUFS",
        f"TP {m.loudness.true_peak:.1f}",
        f"LRA {m.loudness.lra:.1f}",
    ]
    if m.bpm:
        hisse.append(f"{m.bpm:.0f} BPM")
    if m.key:
        hisse.append(m.key)
    if m.content and m.content != content_mod.MUSIC:
        hisse.append(m.content)
    hisse.append(f"Q{quality_mod.se_naap(m):.0f}")
    return " | ".join(hisse)
