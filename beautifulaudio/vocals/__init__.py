# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Gayak ki awaaz alag karna - do raste.

quick   - turant, par adhoora. Stereo ki ek chaal par tika hai.
neural  - Demucs se. Sach me kaam karta hai, par 30-60 second leta hai.

Jise jaldi chahiye wo quick le, jise sahi chahiye wo neural.
"""

from . import neural, quick, stems, worker  # noqa: F401
from .neural import DemucsNahiHai
from .worker import KataarBhari, kataar

__all__ = ["neural", "quick", "stems", "worker", "DemucsNahiHai", "KataarBhari", "kataar"]
