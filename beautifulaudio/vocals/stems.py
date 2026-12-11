# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Chaar hisse - aur unhe jod kar kuch bhi banana.

Demucs gaane ko chaar me baantta hai: vocals, drums, bass, other.

Isse sirf karaoke nahi banta. Jo chaho bana sakte ho:

  karaoke   = drums + bass + other            (gayak hata diya)
  acapella  = vocals                          (sirf gayak)
  sirf drum = drums                           (taal ki practice ke liye)
  bina drum = vocals + bass + other           (gayak + saaz)
  bass solo = bass

Yahi wo cheez hai jo is engine ko doosron se alag karti hai - karaoke
ek nateeja hai, par asli taakat ye hai ki awaaz chaar hisso me bat chuki
hai aur ab unka kuch bhi kiya ja sakta hai.

Har hisse par alag effect bhi lag sakte hain - jaise sirf drum tez,
sirf bass bhaari. Wo rasta bhi yahin se khulta hai.
"""

from __future__ import annotations

import os

from ..errors import BeautifulAudioError
from ..settings import DEFAULT, Config
from . import neural

# Jaane-pehchane mel - naam se maang lo
MEL: dict[str, tuple[str, ...]] = {
    "karaoke": ("drums", "bass", "other"),
    "acapella": ("vocals",),
    "instrumental": ("drums", "bass", "other"),
    "bina_drum": ("vocals", "bass", "other"),
    "sirf_drum": ("drums",),
    "sirf_bass": ("bass",),
    "taal": ("drums", "bass"),
}


def ffmpeg_args(
    jagah: str,
    hisse: tuple[str, ...] | str,
    *,
    gain: dict[str, float] | None = None,
) -> tuple[list[str], str]:
    """Chune hue hisson ko jodne ke liye ffmpeg ke input aur filter.

    Lautata hai: (input args, filter_complex ka hissa)

    gain me har hisse ka apna star diya ja sakta hai - jaise drum thoda
    tez, bass thoda halka.
    """
    if isinstance(hisse, str):
        if hisse not in MEL:
            maujood = ", ".join(sorted(MEL))
            raise BeautifulAudioError(f"'{hisse}' naam ka koi mel nahi hai. Hain: {maujood}")
        hisse = MEL[hisse]

    gain = gain or {}
    args: list[str] = []
    labels: list[str] = []

    for i, h in enumerate(hisse):
        rasta = neural.hissa_ka_rasta(jagah, h)
        args += ["-i", rasta]
        db = gain.get(h, 0.0)
        if abs(db) > 0.02:
            labels.append(f"[{i}:a]volume={db:.2f}dB[s{i}]")
        else:
            labels.append(f"[{i}:a]anull[s{i}]")

    mix_in = "".join(f"[s{i}]" for i in range(len(hisse)))

    # normalize=0 zaruri hai. Bina iske amix har input ko 1/n par le
    # aata hai - yani teen hisse jodne par awaaz teen guna dheemi.
    fc = ";".join(labels) + f";{mix_in}amix=inputs={len(hisse)}:normalize=0[mixed]"
    return args, fc


async def banao(
    source: str,
    mel: str,
    *,
    config: Config = DEFAULT,
    gain: dict[str, float] | None = None,
) -> tuple[list[str], str]:
    """Gaana alag karo aur maanga hua mel taiyar karo.

    Kataar ke zariye jata hai, taki ek baar me ek hi gaana alag ho.
    """
    from .worker import kataar

    jagah = await kataar(config).alag_karo(source)
    return ffmpeg_args(jagah, mel, gain=gain)


def mel_soochi() -> str:
    """Kaun-kaun se mel ban sakte hain - menu ke liye."""
    naam = {
        "karaoke": "🎤 Karaoke (gayak hata hua)",
        "acapella": "🗣 Acapella (sirf gayak)",
        "instrumental": "🎸 Instrumental",
        "bina_drum": "🥁 Bina drum ke",
        "sirf_drum": "🥁 Sirf drum",
        "sirf_bass": "🎸 Sirf bass",
        "taal": "🪘 Sirf taal (drum + bass)",
    }
    return "\n".join(naam.get(k, k) for k in MEL)


def jagah_ka_size(jagah: str) -> int:
    """Alag kiye hue hisse kitni jagah le rahe hain - byte me.

    Safai ke liye kaam aata hai: ek gaane ke chaar hisse lagbhag 40-60 MB
    lete hain, isliye jagah par nazar rakhni padti hai.
    """
    kul = 0
    for h in neural.HISSE:
        p = os.path.join(jagah, f"{h}.wav")
        if os.path.exists(p):
            kul += os.path.getsize(p)
    return kul
