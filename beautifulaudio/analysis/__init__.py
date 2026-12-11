# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Gaane ko dekhna - bajane se pehle.

Poora engine isi folder par tika hai. Jab tak gaane ki naap na ho, chain
ko pata hi nahi hota ki kya karna hai - aur bina jaane kuch karna, yahi
purane engine ki sabse badi kami thi. Wahan har gaane par ek hi setting
lagti thi: jiske paas pehle se bass tha use bhi bass, jo pehle se kuchla
hua tha use bhi compressor.

Yahan pehle naapte hain, phir tay karte hain:

  loudness/   - kitni tez hai (LUFS, true peak, LRA)
  dynamics/   - saans le rahi hai ya kuchli hui (crest, clipping, DC)
  spectrum/   - bhaari ya chamakdaar, sub kitna, hawa kitni, bandwidth
  tempo/      - BPM
  key/        - kis sur me hai (A minor, C major...)
  stereo/     - stereo asli hai ya naam ka
  content/    - sangeet hai ya koi bol raha hai
  silence/    - shuru-ant me kitni chuppi hai
  quality/    - source kitna acha hai, aur chain ko kitni chhoot deni hai
  profile/    - sab ek saath, aur unse nikle faisle

Naap ek baar hoti hai aur MongoDB me pad jaati hai (memory/ dekho),
kyunki gaana badalta nahi. Faisle har baar nikalte hain, kyunki setting
badal sakti hai.
"""

from __future__ import annotations

from . import (
    content,
    dynamics,
    key,
    loudness,
    profile,
    quality,
    silence,
    spectrum,
    stereo,
    tempo,
)

__all__ = [
    "content",
    "dynamics",
    "key",
    "loudness",
    "profile",
    "quality",
    "silence",
    "spectrum",
    "stereo",
    "tempo",
]
