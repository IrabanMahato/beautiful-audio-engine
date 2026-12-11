# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Engine ki apni galtiyan.

Sab ek hi jad se nikalti hain, isliye bulane wala chahe to sirf
BeautifulAudioError pakad kar kaam chala sakta hai.
"""

from __future__ import annotations


class BeautifulAudioError(Exception):
    """Engine ki har galti ki jad."""


class FFmpegMissing(BeautifulAudioError):
    """ffmpeg ya ffprobe mila hi nahi.

    Engine ke niche sab kuch ffmpeg par tika hai. Ye galti shuru me hi
    saaf bata deni chahiye - gaana bajte waqt pata chalna sabse bura hai.
    """


class FilterMissing(BeautifulAudioError):
    """ffmpeg to hai, par usme wo filter nahi jiski zarurat hai.

    Alag-alag build me alag filter hote hain. Jaise purane build me
    asubboost nahi hota. Aise me engine ko peechhe hatna aata hai, par
    bulane wale ko pata hona chahiye ki kya nahi mila.
    """

    def __init__(self, name: str) -> None:
        super().__init__(f"ffmpeg me '{name}' filter nahi hai")
        self.name = name


class AnalysisFailed(BeautifulAudioError):
    """Naap poori nahi ho payi - file kharab, link toota, ya ffmpeg ruk gaya."""


class AnalysisTimeout(AnalysisFailed):
    """Naap me tay seema se zyada waqt lag gaya.

    Yahan rukna zaruri hai. Gaana der se bajna bura hai, par bilkul na
    bajna usse bahut zyada bura hai - isliye seema ke baad engine surakshit
    setting par gir jata hai.
    """


class InvalidPreset(BeautifulAudioError):
    """Aisa effect maanga gaya jo hai hi nahi, ya do effect jo saath nahi chal sakte."""


class GalatSetting(BeautifulAudioError):
    """Jo value di gayi hai wo seema ke bahar hai.

    Jaise BPM shunya, ya aath beat se bada loop. Aisi galti chupa dena
    bura hota hai - ffmpeg aage chal kar ajeeb awaaz banata hai aur wajah
    dhoondhna mushkil ho jata hai. Isliye yahin rok dete hain.
    """
