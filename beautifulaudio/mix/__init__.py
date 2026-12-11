# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Do gaano ke beech ka kaam - jodna, barabar karna, dohrana.

Ab tak jo folder bane hain wo ek gaane ke saath kaam karte hain. Ye
folder do gaano ke BEECH ka kaam karta hai:

  gain/       - dono ki awaaz barabar, taki jhatka na lage
  crossfade/  - beat par mila kar jodna (DJ wala jod)
  harmonic/   - sur ke mel ke hisaab se jod ki lambai
  loop/       - beat dohrana, hakla, ulti awaaz

Teen me se do cheezein BPM ke bina nahi hoti, aur sur ka kaam key ke
bina nahi hota. Dono hamare paas naap me pehle se hain - isi liye ye
folder ban saka. Jin bot me naap nahi hoti, un me ye sab ho hi nahi
sakta, bas saada fade hota hai.
"""

from __future__ import annotations

from . import crossfade, gain, harmonic, loop

__all__ = ["crossfade", "gain", "harmonic", "loop"]
