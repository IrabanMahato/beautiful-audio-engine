# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Naap kahan rakhi jaye.

Teen parat hain, aur teeno saath kaam karti hain:

    ram/    bajte waqt memory me - sabse tez
    mongo/  asli ghar - har group, hamesha ke liye
    disk/   MongoDB na ho to - chhoti script aur jaanch ke liye

do_parat() dono ko jod deta hai: pehle memory me dekho, na mile to
MongoDB se lo aur memory me rakh lo.
"""

from .base import Yaad, file_chaabi, video_chaabi
from .disk import DiskYaad
from .mongo import MongoNahiHai, MongoYaad
from .ram import RamYaad
from .dono import DoParat, banao

__all__ = [
    "Yaad", "RamYaad", "MongoYaad", "DiskYaad", "DoParat",
    "MongoNahiHai", "video_chaabi", "file_chaabi", "banao",
]
