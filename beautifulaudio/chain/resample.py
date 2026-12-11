# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Sample rate badalna - achchi tarah se.

Ye chhoti si cheez lagti hai, par ispar dhyan na dene se saara kaam kharab
ho sakta hai.

Jab 44.1 kHz ka gaana 48 kHz par laaya jata hai, to beech ke sample banane
padte hain. ffmpeg ka default tarika tez hai par uska filter chhota hota
hai - aur chhota filter upar ki awaaz me "aliasing" chhod deta hai. Wo
aliasing kaan ko dhaatu jaisi kharash lagti hai.

Yani: hum ek taraf chubhan hatane ki mehnat karte rahein, aur doosri taraf
ghatiya resample use wapas le aaye.

soxr alag hai. Wo dheere chalta hai par uska filter lamba hota hai aur
aliasing lagbhag shunya rehti hai. Gaane ke liye yahi chahiye.
"""

from __future__ import annotations

from ..settings import DEFAULT, Config
from ..ffmpeg.graph import Graph
from ..ffmpeg import detect


def lagao(g: Graph, se: int, tak: int | None = None, config: Config = DEFAULT) -> Graph:
    """Sahi tarike se rate badalna."""
    target = tak or config.analysis.sample_rate
    if se == target:
        return g

    if not detect.hai("aresample"):
        return g

    # resampler=soxr  - achcha wala tarika
    # precision=28    - 28 bit. 20 par halki si aliasing bach jati hai,
    #                   33 par kharcha badhta hai aur farak sunai nahi deta.
    # cheby=1         - chebyshev filter, tez dhalaan ke liye
    # dither_method   - 24 bit se 16 bit par aate waqt quantisation ka
    #                   shor sunai na de, isliye use upar ki taraf khisakna
    g.add(
        f"aresample={target}:resampler=soxr:precision=28:cheby=1:"
        f"dither_method=triangular_hp",
        why=f"{se} Hz se {target} Hz (soxr se - ghatiya resample chubhan laata hai)",
    )
    return g


def zarurat_hai(se: int, config: Config = DEFAULT) -> bool:
    return se != config.analysis.sample_rate
