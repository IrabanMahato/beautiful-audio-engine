# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""File me naap rakhne wala - MongoDB ke bina.

Ye engine ka asli ghar nahi hai - wo MongoDB hai. Par ye hona zaruri hai,
do wajah se:

  1. Jo log sirf engine istemal karna chahte hain, unhe MongoDB khada
     karne par majboor karna galat hai. Ek chhoti script ke liye poora
     database chalana bekaar hai.

  2. Jaanch (tests) ke liye. Har test se pehle MongoDB chalana mushkil
     hai; file se turant ho jata hai.

Har naap apni alag file me rehti hai, chaabi ke hash ke naam se. Ek badi
file me sab rakhne par do dikkat hoti: poori file har baar padhni padti,
aur do kaam ek saath likhne par wo kharab ho jati.
"""

from __future__ import annotations

import hashlib
import json
import os
import time

from ..settings import DEFAULT, Config
from ..types import Measurement
from ..version import MEASUREMENT_SCHEMA
from .base import Yaad


class DiskYaad(Yaad):
    """File me naap rakhne wala."""

    __slots__ = ("_jagah", "_mile", "_nahi_mile")

    def __init__(self, jagah: str | None = None, *, config: Config = DEFAULT) -> None:
        self._jagah = jagah or os.path.join(config.work_dir, "naap")
        os.makedirs(self._jagah, exist_ok=True)
        self._mile = 0
        self._nahi_mile = 0

    def _rasta(self, chaabi: str) -> str:
        """Chaabi se file ka rasta.

        Chaabi me ':' aur '/' ho sakte hain jo file ke naam me nahi chalte,
        isliye hash istemal karte hain. Do star ka folder banate hain
        (ab/cd1234...) - ek hi folder me lakh file hone par kuch file
        system dheeme pad jate hain.
        """
        h = hashlib.sha256(chaabi.encode()).hexdigest()
        folder = os.path.join(self._jagah, h[:2])
        return os.path.join(folder, f"{h[2:18]}.json")

    async def lo(self, chaabi: str) -> Measurement | None:
        rasta = self._rasta(chaabi)
        if not os.path.exists(rasta):
            self._nahi_mile += 1
            return None
        try:
            with open(rasta, encoding="utf-8") as f:
                doc = json.load(f)
            naap = Measurement.from_dict(doc["naap"])
        except (OSError, ValueError, KeyError, TypeError):
            # Kharab file - hata do, gaana dobara nap jayega
            try:
                os.remove(rasta)
            except OSError:
                pass
            self._nahi_mile += 1
            return None

        self._mile += 1
        return naap

    async def rakho(self, chaabi: str, naap: Measurement) -> None:
        rasta = self._rasta(chaabi)
        os.makedirs(os.path.dirname(rasta), exist_ok=True)

        doc = {
            "chaabi": chaabi,
            "naap": naap.to_dict(),
            "schema": naap.schema,
            "chhua": time.time(),
        }

        # Pehle temp file me, phir rename. Seedha likhne par agar beech
        # me kuch ruk jaye to aadhi file bachti hai - aur wo agli baar
        # padhne par kharab milti hai.
        #
        # rename ek hi file system me atomic hota hai, isliye ya to purani
        # file rehti hai ya poori nayi - beech ka haal kabhi nahi.
        kachcha = rasta + ".tmp"
        try:
            with open(kachcha, "w", encoding="utf-8") as f:
                json.dump(doc, f, separators=(",", ":"))
            os.replace(kachcha, rasta)
        except OSError:
            try:
                os.remove(kachcha)
            except OSError:
                pass
            raise

    async def hatao(self, chaabi: str) -> bool:
        rasta = self._rasta(chaabi)
        try:
            os.remove(rasta)
            return True
        except OSError:
            return False

    async def ginti(self) -> int:
        n = 0
        for _root, _dirs, files in os.walk(self._jagah):
            n += sum(1 for f in files if f.endswith(".json"))
        return n

    async def purani_hatao(self, se_purani_schema: int = MEASUREMENT_SCHEMA) -> int:
        """Purane tarike se napi hui naapein hata do."""
        hatayi = 0
        for root, _dirs, files in os.walk(self._jagah):
            for f in files:
                if not f.endswith(".json"):
                    continue
                p = os.path.join(root, f)
                try:
                    with open(p, encoding="utf-8") as fh:
                        doc = json.load(fh)
                    if int(doc.get("schema", 0)) < se_purani_schema:
                        os.remove(p)
                        hatayi += 1
                except (OSError, ValueError):
                    try:
                        os.remove(p)
                        hatayi += 1
                    except OSError:
                        pass
        return hatayi

    @property
    def hit_rate(self) -> float:
        kul = self._mile + self._nahi_mile
        return self._mile / kul if kul else 0.0

    def __repr__(self) -> str:
        return f"<DiskYaad {self._jagah} hit {self.hit_rate * 100:.0f}%>"
