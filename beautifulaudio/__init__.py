# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Beautiful Audio Engine - gaane ko naap kar bajane wala audio engine.

Banane ki wajah ek hi thi: music bot ka audio hamesha "theek-theek" rehta
hai, acha nahi. Har gaane par ek hi setting lagti hai, chahe wo gaana
dheema ho ya tez, bhaari ho ya patla, saaf ho ya ghatiya. Ek hi setting
sab par theek baithti hi nahi.

Ye engine ulta karta hai: pehle gaana naapta hai, phir uske hisaab se
setting banata hai. Aur naap VC me chadhne se PEHLE hoti hai, taki
assistant chadhte hi bajana shuru kar de.

Sabse chhota istemal:

    from beautifulaudio import Engine

    eng = Engine(mongo_uri=config.MONGO_DB_URI)
    await eng.taiyar_ho_jao()                       # bot start par, ek baar

    t = await eng.taiyari(url, chaabi=video_id)     # VC JOIN SE PEHLE
    # ... ab assistant ko VC me bhejo aur t.af ke saath bajao ...
    eng.chhodo(video_id)                            # gaana khatam

Poora dhaancha:

    analysis/   gaane ko naapna - awaaz, raftaar, sur, source ka darja
    chain/      mastering ki maala - 17 kadam, kram ke saath
    studio/     17 effect aur 7 preset (DJ Party, 8D, Nightcore...)
    vocals/     karaoke - do tarike, ek tez aur ek AI wala
    mix/        do gaano ke beech - beat-matched crossfade, sur ka mel
    memory/     naap jama karna - RAM aur MongoDB, dono
    report/     kya kiya aur kyun - padhne layak
    ffmpeg/     ffmpeg se baat karne wala neeche ka hissa
    cli/        terminal se jaanch
"""

from __future__ import annotations

from .engine import Engine, Taiyari
from .errors import (
    AnalysisFailed,
    AnalysisTimeout,
    BeautifulAudioError,
    FFmpegMissing,
    FilterMissing,
    GalatSetting,
    InvalidPreset,
)
from .settings import (
    DEFAULT,
    Analysis,
    Bass,
    Config,
    Karaoke,
    Softness,
    Targets,
)
from .types import (
    Dynamics,
    Loudness,
    Measurement,
    Profile,
    Spectrum,
    StereoInfo,
)
from .version import MEASUREMENT_SCHEMA, __version__

__all__ = [
    # mukh dwar
    "Engine",
    "Taiyari",
    # dhaanche
    "Measurement",
    "Profile",
    "Loudness",
    "Dynamics",
    "Spectrum",
    "StereoInfo",
    # setting
    "Config",
    "DEFAULT",
    "Targets",
    "Analysis",
    "Softness",
    "Bass",
    "Karaoke",
    # galtiyan
    "BeautifulAudioError",
    "FFmpegMissing",
    "FilterMissing",
    "AnalysisFailed",
    "AnalysisTimeout",
    "InvalidPreset",
    "GalatSetting",
    # version
    "__version__",
    "MEASUREMENT_SCHEMA",
]
