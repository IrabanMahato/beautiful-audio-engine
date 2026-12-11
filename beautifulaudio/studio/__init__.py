# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Effect rack - import karte hi saare effect register ho jate hain.

Niche ke import sirf isliye hain ki har file ka @register chal jaye.
Unhe hata dene par rack khali rahega - isliye linter kuch bhi kahe,
ye yahin rehne chahiye.
"""

from . import character, dj_party, dj_special, mood, space, tone  # noqa: F401
from . import conflicts, live, presets  # noqa: F401
from .rack import Effect, banao, hai_kya, lo, sab, soochi, takrav_jaancho

__all__ = ["Effect", "banao", "hai_kya", "lo", "sab", "soochi", "takrav_jaancho"]
