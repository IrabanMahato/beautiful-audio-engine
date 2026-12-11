# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Engine ne kya kiya, aur kyun - batane wala hissa.

Ye folder awaaz ko haath nahi lagata. Sirf batata hai.

  metrics/  - naap ko number ke roop me (machine ke liye)
  summary/  - insaan ke padhne layak report (Telegram ke liye)
  compare/  - pehle aur baad ki naap (jaanch ke liye)

compare/ ko halka samajhna galti hogi. Banane ke dauraan teen bade keede
usi ne pakde the - teeno aise the jisme ffmpeg bilkul theek chal raha tha
aur awaaz par koi asar nahi ho raha tha. "Chal gaya" dekhne se kuch pata
nahi chalta; naapne se turant pata chal jata hai.
"""

from __future__ import annotations

from . import compare, metrics, summary

__all__ = ["compare", "metrics", "summary"]
