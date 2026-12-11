# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""ffmpeg se baat karne wala hissa - sabse neeche ki parat.

Poora engine ffmpeg par chalta hai, par baaki kisi folder me ffmpeg ka
naam tak nahi aata. Sab kuch yahin se hokar jata hai. Faida ye hai ki
ffmpeg ki aadatein - uske jhande, uski chhapi hui lines, uske filter ke
naam - ek hi jagah par baithi hain, bikhri hui nahi.

  run/      ffmpeg aur ffprobe chalana. Timeout par process ko sach me
            maarna bhi, kyunki sirf intezar chhod dene se wo peechhe
            chalta rehta hai aur sau gaano par server beth jata hai.

  parse/    ffmpeg jo stderr par chhapta hai use padhna. Ye nazuk kaam
            hai: build badalne par lines ka roop thoda badal jata hai aur
            parse chup-chaap khali jawab de deta hai - yani engine andha
            ho jata hai aur kisi ko pata nahi chalta.

  probe/    file ka parichay - lambai, sample rate, channel.

  graph/    filter ki maala jodne wala. Khali filter apne aap gir jate
            hain, isliye baaki code me har jagah "agar ye chahiye to"
            wali if nahi likhni padti.

  detect/   is server ke ffmpeg me kaun-kaun se filter hain. Har distro
            ka build alag hota hai; engine ko peechhe hatna aata hai, par
            uske liye pehle jaanna padta hai ki kya maujood hai. Ye jaanch
            SIRF EK BAAR hoti hai aur yaad rakhi jaati hai.

EK BAAT JO YAHIN SEEKHI GAYI:
ffprobe aur ffmpeg ke jhande ALAG hote hain. `-nostats` sirf ffmpeg ka
hai; ffprobe use dekh kar ruk jata hai. Ye keeda bahut der chhupa raha -
ffprobe har baar fail hota tha, naap "surakshit setting" par girti thi,
aur duration 0.0 dikhti thi. Isliye run/ me dono ke jhande alag rakhe
gaye hain.
"""

from __future__ import annotations

from . import detect, graph, parse, probe, run

__all__ = ["detect", "graph", "parse", "probe", "run"]
