# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""ffmpeg jo bolta hai use padhne wale.

ffmpeg apni naap insaan ke padhne layak likhta hai, machine ke liye nahi.
Isliye padhna thoda sambhal kar karna padta hai - aur ye saara sambhalna
yahin ek jagah rehta hai.
"""

from __future__ import annotations

import json
import re

# "I:         -14.2 LUFS" jaisi line. Value ke aage kabhi ek space hota hai,
# kabhi das - isliye \s+ chahiye.
_SUMMARY = re.compile(r"^\s*(I|LRA|Threshold|Peak|LRA low|LRA high)\s*:\s*(-?\d+(?:\.\d+)?)")

# loudnorm print_format=json poora JSON ugalta hai, par uske aage-peechhe
# ffmpeg ki apni baatein hoti hain. Isliye pehla '{' se aakhri '}' tak kaatte hain.
_JSON = re.compile(r"\{[^{}]*\"input_i\"[^{}]*\}", re.S)


def ebur128(stderr: str) -> dict[str, float]:
    """ebur128 ke summary se naap nikalo.

    Summary aakhir me aata hai, aur usse pehle ffmpeg har do second par
    chalte-firte naap bhi likhta hai. Isliye peeche se padhte hain - pehli
    baar jo mile wahi aakhri aur sahi hai.
    """
    got: dict[str, float] = {}
    want = {"I": "integrated", "LRA": "lra", "Threshold": "threshold", "Peak": "true_peak"}

    for line in reversed(stderr.splitlines()):
        m = _SUMMARY.match(line)
        if not m:
            continue
        key, val = m.group(1), float(m.group(2))
        name = want.get(key)
        if name and name not in got:
            got[name] = val
        if len(got) == len(want):
            break
    return got


def loudnorm_json(stderr: str) -> dict[str, float]:
    """loudnorm ke pehle pass ka JSON.

    Yahi do-pass ka asli faida hai: input_i, input_tp, input_lra aur
    target_offset. Inhe dusre pass me waapas dene se loudnorm andaza
    lagana band kar deta hai aur theek-theek kaam karta hai.
    """
    m = _JSON.search(stderr)
    if not m:
        return {}
    try:
        raw = json.loads(m.group(0))
    except json.JSONDecodeError:
        return {}

    out: dict[str, float] = {}
    for key in ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset"):
        val = raw.get(key)
        if val is None:
            continue
        try:
            num = float(val)
        except (TypeError, ValueError):
            continue
        # loudnorm bilkul chup file par -inf deta hai. Use aage le jaane se
        # poori chain zehrili ho jati hai, isliye yahin rok dete hain.
        if num != num or num in (float("inf"), float("-inf")):
            continue
        out[key] = num
    return out


def volumedetect(stderr: str) -> dict[str, float]:
    """volumedetect se mean aur max - crest factor isi se banta hai."""
    out: dict[str, float] = {}
    for line in stderr.splitlines():
        s = line.strip()
        if "mean_volume:" in s:
            out["mean_db"] = _num_after(s, "mean_volume:")
        elif "max_volume:" in s:
            out["max_db"] = _num_after(s, "max_volume:")
    return out


def silence_edges(stderr: str, duration: float) -> tuple[float, float]:
    """Shuruaat aur aakhir ki chuppi, second me.

    Bahut se YouTube gaane 10-20 second ki chuppi se shuru hote hain. Use
    jaane do to sunne wale ko lagta hai bot atak gaya.
    """
    starts: list[float] = []
    ends: list[float] = []
    for line in stderr.splitlines():
        s = line.strip()
        if "silence_start:" in s:
            starts.append(_num_after(s, "silence_start:"))
        elif "silence_end:" in s:
            ends.append(_num_after(s, "silence_end:"))

    lead = 0.0
    # Shuru ki chuppi tabhi ginti hai jab wo sach me shuru se ho
    if starts and starts[0] <= 0.25 and ends:
        lead = max(0.0, ends[0])

    tail = 0.0
    if starts and duration and starts[-1] > lead:
        # Ant ki chuppi do tarah dikhti hai, aur ye ffmpeg ke build par
        # nirbhar hai:
        #   - purane build file khatam hote hi chup ho jate hain, yani
        #     aakhri silence_start ka koi silence_end hi nahi aata
        #   - naye build EOF par silence_end bhi chhap dete hain
        # Pehle sirf pehli soorat dekhi thi, aur naye ffmpeg par ant ki
        # chuppi kabhi pakdi hi nahi jaati thi - jaanch me 6 second ki
        # saaf chuppi 0.00 bani rahi. Isliye dono soorat dekhte hain.
        ant_tak = len(ends) < len(starts) or (
            ends and ends[-1] >= duration - 0.3
        )
        if ant_tak:
            tail = max(0.0, duration - starts[-1])
    return lead, tail


def _num_after(line: str, label: str) -> float:
    try:
        rest = line.split(label, 1)[1].strip()
        token = rest.split()[0].rstrip(",")
        return float(token)
    except (IndexError, ValueError):
        return 0.0
