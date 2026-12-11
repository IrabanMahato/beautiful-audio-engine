# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Mastering ki maala - gaane par kya-kya lagta hai, aur kis kram me.

Ye folder engine ka dil hai. Naap (analysis/) batati hai gaana kaisa hai;
ye folder uske hisaab se filter ki maala jodta hai.

KRAM UTNA HI ZARURI HAI JITNI SETTING. Ek hi filter alag jagah rakhne se
nateeja poori tarah badal jata hai:

   1. cleanup     jo sunai nahi deta use pehle hatao (28 Hz se niche, DC)
   2. declip      fati awaaz pehle sudharo - warna aage har filter usi
                  fatan ko chamka kar bhejta hai
   3. denoise     shor (sirf kamzor source par)
   4. tone        gandlahat (260 Hz) aur chubhan (3.5 kHz) ghatao
   5. dyneq       chubhan sirf jab aaye tab dabao
   6. low         sub-kick - gaane ke apne bass ko dekh kar
      subharmonic jahan sub hai hi nahi, wahan banao
   7. (mono low)  115 Hz se niche dono taraf ek jaisa
   8. stabilize   lambe daur ki awaaz barabar - COMPRESSOR SE PEHLE
   9. multiband   har ilaka alag se sambhalo
  10. dynamics    halka sa jodne wala compressor
  11. deess       "sa" ki chubhan
  12. stereo      chaudai - par mono me bache rehne ki shart par
  13. exciter     khulapan - SAB JUD JAANE KE BAAD
  14. (gain)      ab -16 LUFS par le aao
  15. guard       chhat ke paas gol mod, phir limiter
  16. resample    48 kHz par
  17. opus        Telegram ke liye aakhri shakal

Teen jagah kram sabse zyada mayne rakhta hai, aur teeno ki wajah upar
likhi hai: declip pehle, sthir karna compressor se pehle, exciter sabse
aakhir me.

  builder/      sab kuch jod kar poori maala banata hai
  calibrate/    chain ka apna asar naap kar gain theek karta hai -
                yahi kadam -17.3 ko -16.0 banata hai
  guard/        aakhri pehredaar - soft clip aur 4x oversampled limiter

Baaki har file ek kadam hai, aur har file apne number ki wajah bhi likhti
hai.
"""

from __future__ import annotations

from . import (
    builder,
    calibrate,
    cleanup,
    declip,
    deess,
    denoise,
    dyneq,
    dynamics,
    exciter,
    guard,
    low,
    multiband,
    opus,
    resample,
    stabilize,
    stereo,
    subharmonic,
    tone,
)

__all__ = [
    "builder",
    "calibrate",
    "cleanup",
    "declip",
    "deess",
    "denoise",
    "dyneq",
    "dynamics",
    "exciter",
    "guard",
    "low",
    "multiband",
    "opus",
    "resample",
    "stabilize",
    "stereo",
    "subharmonic",
    "tone",
]
