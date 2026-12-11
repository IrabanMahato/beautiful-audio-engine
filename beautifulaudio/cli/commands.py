# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""CLI ke asli command - har ek alag function.

Ye terminal se chalta hai, bot se nahi. Faida ye hai ki engine ko bot ke
bina jaancha ja sakta hai:

    python -m beautifulaudio napo gaana.mp3
    python -m beautifulaudio banao gaana.mp3 -o naya.opus --bass high
    python -m beautifulaudio milao gaana.mp3 naya.opus
    python -m beautifulaudio effects
    python -m beautifulaudio jaanch

Jab kabhi kisi gaane ke saath kuch ajeeb ho, to pehla kadam yahi hota hai:
usi file par 'napo' chalao aur dekho ki engine use kaisa dekh raha hai.
"""

from __future__ import annotations

import asyncio
import json
import os
import sys

from .. import banner
from ..engine import Engine
from ..errors import BeautifulAudioError
from ..analysis import profile as analysis_profile
from ..chain import builder
from ..ffmpeg import detect
from ..ffmpeg.run import run, which
from ..report import compare, metrics, summary
from ..studio import presets, rack
from ..version import __version__


async def napo(args) -> int:
    """Gaane ki naap dikhao."""
    await detect.jaancho()
    m = await analysis_profile.naapo(args.source)

    if args.json:
        print(json.dumps(metrics.naap_dict(m), indent=2))
        return 0

    p = analysis_profile.faisla(m)
    print(summary.poora(m, p))
    jhande = summary.jhande_line(m)
    if jhande:
        print(f"\ndhyan dene layak: {jhande}")
    return 0


async def banao(args) -> int:
    """Gaana process karke nayi file banao."""
    eng = Engine()
    # Engine ka apna start wala banner yahan band - CLI ant me apna banner
    # dikhata hai, aur ek hi kaam par do banner bekaar hain.
    kami = await eng.taiyar_ho_jao(banner_dikhao=False)
    if kami:
        print(f"chetawani: ffmpeg me ye filter nahi mile: {', '.join(kami)}",
              file=sys.stderr)

    t = await eng.taiyari(
        args.source,
        bass_level=args.bass,
        effects=args.effect or None,
        preset=args.preset,
    )

    print(t.report())
    print()

    which("ffmpeg")
    cmd = [
        "-i", args.source,
        "-filter_complex", t.filter_complex,
        "-map", "[out]",
        "-c:a", "libopus", "-b:a", str(args.bitrate),
        "-vbr", "on", "-compression_level", "10",
        "-y", args.out,
    ]
    code, _out, err = await run(cmd, timeout=600.0)
    if code != 0:
        tail = "\n".join(err.decode("utf-8", "replace").strip().splitlines()[-8:])
        print(f"ffmpeg ruk gaya:\n{tail}", file=sys.stderr)
        return 1

    print(f"ban gaya: {args.out}")

    bani = await analysis_profile.naapo(args.out)
    banner.chhapo(banner.haal_file(
        os.path.basename(args.out),
        bani.loudness.integrated,
        bani.loudness.true_peak,
        bani.duration,
    ))

    if args.check:
        # Sirf "ban gaya" kaafi nahi hota. Banane ke baad naap kar dekhna
        # ki sach me kya hua - yahi tarika hai jisse teen bade keede pakde
        # gaye the (report/compare.py me likha hai).
        print()
        print(compare.report(t.naap, bani))
    return 0


async def milao(args) -> int:
    """Do file ki naap milao - pehle aur baad ki."""
    await detect.jaancho()
    pehle, baad = await asyncio.gather(
        analysis_profile.naapo(args.pehle),
        analysis_profile.naapo(args.baad),
    )
    print(compare.report(pehle, baad))
    return 0


async def effects(args) -> int:
    """Saare effect aur preset dikhao."""
    print(rack.soochi())
    print()
    print(presets.soochi())
    return 0


async def jaanch(args) -> int:
    """ffmpeg me kya hai aur kya nahi - ye sabse pehle chalana chahiye."""
    try:
        mila = await detect.jaancho()
    except BeautifulAudioError as e:
        print(f"ffmpeg ki jaanch nahi ho payi: {e}", file=sys.stderr)
        return 1

    kami = await detect.kami_batao()
    print(f"Beautiful Audio Engine v{__version__}")
    print(f"ffmpeg me kul {len(mila)} filter mile\n")

    print("ZARURI:")
    for f in detect.ZARURI:
        print(f"  [{'OK' if f in mila else '!!'}] {f}")

    print("\nACHCHA HO TO:")
    for f in detect.ACHCHA_HO_TO:
        print(f"  [{'OK' if f in mila else '--'}] {f}")

    if kami:
        print(f"\n!! {len(kami)} zaruri filter nahi mile: {', '.join(kami)}")
        print("   engine chalega par poora nahi. ffmpeg naye build se badlo.")
        print()
        banner.chhapo(banner.haal_setup(await detect.ffmpeg_version(),
                                        len(mila), kami))
        return 1
    print("\nsab zaruri filter maujood hain.")
    print()
    # Setup poora ho gaya - yahi wo jagah hai jahan PM2 bhi apna banner
    # dikhata hai. Isme asli number jate hain, taki banner sirf naam nahi,
    # nateeja bhi bataye.
    banner.chhapo(banner.haal_setup(await detect.ffmpeg_version(), len(mila), []))
    return 0


async def chain(args) -> int:
    """Sirf filter chain dikhao - banaye bina.

    Jab chain me kuch galat lage to seedha yahan se dekh lete hain ki
    engine kya bana raha hai. ffmpeg chalane ki zarurat nahi padti.
    """
    await detect.jaancho()
    m = await analysis_profile.naapo(args.source)
    p = analysis_profile.faisla(m)

    extra = []
    if args.effect:
        extra, notes = rack.banao(args.effect, m)
        p.notes.extend(notes)

    fc, wajahein = builder.banao(m, p, bass_level=args.bass, extra=extra)
    af, _ = builder.seedhi_maala(m, p, bass_level=args.bass, extra=extra)

    print("=== POORA GRAPH (filter_complex) ===")
    print(fc)
    print("\n=== SEEDHI MAALA (-af, streaming ke liye) ===")
    print(af)
    print("\n=== KYA-KYA LAGA ===")
    for w in wajahein:
        print(f"  - {w}")
    return 0
