# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Beat par mila hua crossfade - do gaane DJ ki tarah jodna.

Yahi is poore engine ki sabse alag cheez hai. Kisi music bot me nahi hai,
aur wajah ye hai ki iske liye BPM chahiye - jo zyadatar bot napte hi nahi.

AAM CROSSFADE KYA KARTA HAI:
Purana gaana dheere-dheere kam, naya dheere-dheere zyada. Teen second
dono saath bajte hain. Sunai acha deta hai par dono gaano ki dhadkan
aapas me nahi milti - do alag taal ek saath chalti hain aur kaan ko
ulajhan hoti hai. Isi ko "train wreck" kehte hain.

ASLI DJ KYA KARTA HAI:
Pehle dono gaano ki raftaar milata hai (beatmatching), phir aise waqt par
milaata hai ki dono ki beat ek saath gire. Tab do gaane ek hi gaane jaise
sunai dete hain.

HUM KYA KAR SAKTE HAIN:
Dono ki raftaar hamein pata hai (analysis/tempo.py se). Isliye:

  1. Agle gaane ki raftaar thodi badal kar chal rahe gaane se mila do
  2. Crossfade ki LAMBAI ko beat ka poora guna rakho - 8 ya 16 beat
  3. Tab dono ki beat ek saath girti hai

Teesri baat sabse zyada mayne rakhti hai aur sabse saste me milti hai.

SEEMA: raftaar 6% se zyada badalne par sur bhi badal jata hai aur gaana
ajeeb lagta hai. Isliye jin do gaano ki raftaar me usse zyada farak ho,
unhe sirf lambai mila kar jodte hain - raftaar nahi badalte.
"""

from __future__ import annotations

from ..settings import DEFAULT, Config
from ..types import Measurement
from ..ffmpeg import detect

# Raftaar itne se zyada badalne par sur bigadta hai aur gaana pehchana
# nahi jata. Asli DJ bhi lagbhag yahin tak rukte hain.
RAFTAAR_HAD = 0.06

# Kitni beat ka crossfade. 8 beat = 2 bar - itna hi jisme kaan dono ko
# ek saath sun le, par ubhe nahi.
BEAT = 8

# BPM na mile to itne second ka saada crossfade
SAADA_S = 3.0


def raftaar_mil_sakti(chal_raha: Measurement, agla: Measurement) -> bool:
    """Dono ki raftaar milayi ja sakti hai?"""
    if not chal_raha.bpm or not agla.bpm:
        return False
    guna = chal_raha.bpm / agla.bpm
    # Aadha ya dugna bhi theek hai - 70 BPM ka gaana 140 wale se mil
    # sakta hai, bas har doosri beat par
    for m in (0.5, 1.0, 2.0):
        if abs(guna * m - 1.0) <= RAFTAAR_HAD:
            return True
    return False


def raftaar_guna(chal_raha: Measurement, agla: Measurement) -> float:
    """Agle gaane ki raftaar kitne guna karni hai - 1.0 matlab kuch nahi."""
    if not chal_raha.bpm or not agla.bpm:
        return 1.0
    sabse_kam = 1.0
    sabse_achcha = 1.0
    for m in (0.5, 1.0, 2.0):
        guna = (chal_raha.bpm * m) / agla.bpm
        farak = abs(guna - 1.0)
        if farak < sabse_kam:
            sabse_kam = farak
            sabse_achcha = guna
    if sabse_kam > RAFTAAR_HAD:
        return 1.0
    return round(sabse_achcha, 6)


def lambai(chal_raha: Measurement, beat: int = BEAT) -> float:
    """Crossfade kitne second ka ho - beat ka poora guna.

    Yahi wo cheez hai jo saada crossfade ko DJ wale crossfade se alag
    karti hai. Agar crossfade ki lambai beat ka poora guna ho, to dono
    gaano ki beat ek saath girti rehti hai.
    """
    if not chal_raha.bpm:
        return SAADA_S
    ek_beat = 60.0 / chal_raha.bpm
    sec = ek_beat * beat
    # Bahut chhota ya bahut lamba dono bure hain
    return round(max(1.5, min(12.0, sec)), 3)


def filter_banao(
    chal_raha: Measurement,
    agla: Measurement,
    *,
    config: Config = DEFAULT,
    beat: int | None = None,
) -> tuple[str, list[str]]:
    """Do gaano ko jodne ka filter_complex aur wajahein.

    Do input chahiye: [0:a] chal raha gaana, [1:a] agla.
    Nateeja [mixed] par milta hai.

    beat na do to sur ke mel se khud tay hota hai - mile to lamba jod,
    takraye to chhota.
    """
    from . import harmonic

    notes: list[str] = []
    if beat is None:
        beat = harmonic.beat_sujhao(chal_raha.key, agla.key, BEAT)
        notes.append(harmonic.mel_batao(chal_raha.key, agla.key))
    sec = lambai(chal_raha, beat)

    # --- agle gaane ki raftaar milao ---
    guna = raftaar_guna(chal_raha, agla)
    agla_chain = []
    if abs(guna - 1.0) > 0.001:
        # atempo raftaar badalta hai par sur nahi - yahi chahiye.
        # asetrate (jo mood wale effect me hai) sur bhi badal deta, aur
        # yahan wo galat hoga: gaana pehchana jana chahiye.
        agla_chain.append(f"atempo={guna:.6f}")
        pct = (guna - 1.0) * 100
        notes.append(
            f"agle gaane ki raftaar {pct:+.1f}% badli "
            f"({agla.bpm:.0f} -> {chal_raha.bpm:.0f} BPM par milane ke liye)"
        )
    elif chal_raha.bpm and agla.bpm:
        notes.append(
            f"raftaar nahi milayi - {chal_raha.bpm:.0f} aur {agla.bpm:.0f} BPM me "
            f"{RAFTAAR_HAD*100:.0f}% se zyada farak hai (sur bigad jata)"
        )

    # --- awaaz barabar karo ---
    from . import gain as gain_mod
    db = gain_mod.sudhaar(chal_raha, agla, config=config)
    if abs(db) > 0.05:
        agla_chain.append(f"volume={db:.2f}dB")
        notes.append(gain_mod.wajah(chal_raha, agla, db))

    agla_part = ",".join(agla_chain) if agla_chain else "anull"

    if chal_raha.bpm:
        notes.append(
            f"crossfade {sec:.2f}s = {beat} beat ({chal_raha.bpm:.0f} BPM par) - "
            f"dono ki beat ek saath girti rahegi"
        )
    else:
        notes.append(f"crossfade {sec:.1f}s (BPM nahi mila - saada crossfade)")

    if not detect.hai("acrossfade"):
        # acrossfade na ho to haath se fade karke mix - nateeja lagbhag
        # wahi, bas curve itna sundar nahi
        notes.append("acrossfade nahi hai - haath se fade kiya")
        fc = (
            f"[0:a]afade=t=out:st=0:d={sec:.3f}[a0];"
            f"[1:a]{agla_part},afade=t=in:st=0:d={sec:.3f}[a1];"
            f"[a0][a1]amix=inputs=2:normalize=0[mixed]"
        )
        return fc, notes

    # c1/c2 = fade ka curve. tri (seedhi rekha) par beech me awaaz dub
    # jaati hai, kyunki do seedhi rekha jodne par beech me 6 dB ka gaddha
    # banta hai. 'tri' ki jagah 'qsin' (quarter sine) lagane se dono ka
    # jod poore star par rehta hai - yahi "equal power" crossfade hai.
    fc = (
        f"[1:a]{agla_part}[nxt];"
        f"[0:a][nxt]acrossfade=d={sec:.3f}:c1=qsin:c2=qsin[mixed]"
    )
    return fc, notes
