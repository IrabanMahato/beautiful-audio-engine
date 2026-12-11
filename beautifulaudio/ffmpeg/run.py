# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""ffmpeg chalane ka ek hi darwaza.

Poore engine me kahin aur subprocess nahi khulta. Wajah: timeout, process ka
marna, aur stderr padhna - teeno ek hi jagah theek se ho jayein. Bikhre hue
subprocess sabse pehle timeout par dhokha dete hain.
"""

from __future__ import annotations

import asyncio
import shutil

from ..errors import AnalysisFailed, AnalysisTimeout, FFmpegMissing

# ffmpeg har baar banner aur progress ugalta hai. Hume uski zarurat nahi,
# aur uske bina stderr padhna bahut aasan ho jata hai.
#
# Dhyan: ffprobe '-nostats' nahi samajhta - wo sirf ffmpeg ka flag hai.
# Dono ko ek hi list dene par ffprobe har baar fail hota hai, aur wo fail
# chupchap default par gir jata hai. Isliye dono ke flags alag rakhe hain.
_QUIET = {
    "ffmpeg": ("-hide_banner", "-nostats", "-loglevel", "info"),
    "ffprobe": ("-hide_banner", "-loglevel", "error"),
}


def _quiet_for(binary: str) -> tuple[str, ...]:
    return _QUIET.get(binary, ("-hide_banner",))


def which(name: str) -> str:
    """ffmpeg/ffprobe ka pura rasta, warna saaf galti.

    Ye jaanch shuru me hoti hai, gaana bajte waqt nahi. Beech me pata chalna
    sabse bura haal hai.
    """
    path = shutil.which(name)
    if not path:
        raise FFmpegMissing(
            f"'{name}' nahi mila. Ubuntu par: sudo apt install -y ffmpeg"
        )
    return path


async def run(
    args: list[str],
    *,
    timeout: float | None = None,
    binary: str = "ffmpeg",
) -> tuple[int, bytes, bytes]:
    """ffmpeg chalao aur (code, stdout, stderr) lauta do.

    Timeout par process ko sach me maarte hain. Sirf wait chhod dene se
    ffmpeg peechhe chalta rehta hai aur CPU khata rehta hai - ek hi gaane
    ke liye ye theek hai, sau gaano ke liye server beth jata hai.
    """
    exe = which(binary)
    proc = await asyncio.create_subprocess_exec(
        exe, *_quiet_for(binary), *args,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )

    try:
        out, err = await asyncio.wait_for(proc.communicate(), timeout=timeout)
    except asyncio.TimeoutError:
        proc.kill()
        # Marne ke baad bhi uska intezar karna padta hai, warna zombie bachta hai
        try:
            await proc.wait()
        except Exception:
            pass
        raise AnalysisTimeout(
            f"{binary} {timeout}s me poora nahi hua"
        ) from None

    return proc.returncode or 0, out, err


async def run_checked(
    args: list[str],
    *,
    timeout: float | None = None,
    binary: str = "ffmpeg",
) -> str:
    """Wahi kaam, par galti par rukta hai. stderr lautata hai kyunki ffmpeg
    apni saari naap wahin likhta hai - stdout par nahi."""
    code, _out, err = await run(args, timeout=timeout, binary=binary)
    text = err.decode("utf-8", "replace")
    if code != 0:
        tail = "\n".join(text.strip().splitlines()[-6:])
        raise AnalysisFailed(f"{binary} code {code} ke saath ruka:\n{tail}")
    return text


async def read_pcm(
    source: str,
    *,
    sample_rate: int,
    mono: bool = True,
    seconds: float | None = None,
    timeout: float | None = None,
) -> bytes:
    """Audio ko kachche number me badal kar lao - numpy ke liye.

    Ye sirf un naapon ke liye hai jo ffmpeg khud nahi kar sakta, jaise BPM
    aur spectrum. Loudness jaisi cheezon ke liye ffmpeg ka apna filter kahin
    behtar hai - usme ye data idhar laana faltu hai.
    """
    args = ["-i", source]
    if seconds:
        # -t input ke baad, taki poori file padhe bina sirf shuruaat uthe
        args += ["-t", f"{seconds:.3f}"]
    args += [
        "-vn",                       # video chahiye hi nahi
        "-ac", "1" if mono else "2",
        "-ar", str(sample_rate),
        "-f", "f32le",               # seedha float, taki badalna na pade
        "-",
    ]
    code, out, err = await run(args, timeout=timeout)
    if code != 0 or not out:
        tail = "\n".join(err.decode("utf-8", "replace").strip().splitlines()[-6:])
        raise AnalysisFailed(f"audio padha nahi ja saka:\n{tail}")
    return out
