# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""python -m beautifulaudio - terminal se engine chalana.

Yahan sirf argument padhne ka kaam hai. Asli kaam commands.py me hai.
"""

from __future__ import annotations

import argparse
import asyncio
import sys

from ..errors import BeautifulAudioError
from ..version import __version__
from . import commands


def parser_banao() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="beautifulaudio",
        description="Beautiful Audio Engine - gaane ko naapne aur sudharne wala",
    )
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = p.add_subparsers(dest="kaam", required=True)

    # --- napo ---
    n = sub.add_parser("napo", help="gaane ki naap dikhao")
    n.add_argument("source", help="file ya URL")
    n.add_argument("--json", action="store_true", help="naap JSON me")
    n.set_defaults(fn=commands.napo)

    # --- banao ---
    b = sub.add_parser("banao", help="gaana process karke nayi file banao")
    b.add_argument("source", help="file ya URL")
    b.add_argument("-o", "--out", required=True, help="nayi file ka naam")
    b.add_argument("--bass", choices=("gentle", "strong", "monster"),
                   default=None, help="bass boost ka star")
    b.add_argument("--effect", action="append", default=[],
                   help="effect ka naam (kai baar de sakte hain)")
    b.add_argument("--preset", default=None, help="bana banaya preset")
    b.add_argument("--bitrate", type=int, default=128000, help="opus bitrate")
    b.add_argument("--check", action="store_true",
                   help="banane ke baad naap kar milao (sifarish hai)")
    b.set_defaults(fn=commands.banao)

    # --- milao ---
    m = sub.add_parser("milao", help="do file ki naap milao")
    m.add_argument("pehle", help="purani file")
    m.add_argument("baad", help="nayi file")
    m.set_defaults(fn=commands.milao)

    # --- chain ---
    c = sub.add_parser("chain", help="sirf filter chain dikhao")
    c.add_argument("source", help="file ya URL")
    c.add_argument("--bass", choices=("gentle", "strong", "monster"), default=None)
    c.add_argument("--effect", action="append", default=[])
    c.set_defaults(fn=commands.chain)

    # --- effects ---
    e = sub.add_parser("effects", help="saare effect aur preset dikhao")
    e.set_defaults(fn=commands.effects)

    # --- jaanch ---
    j = sub.add_parser("jaanch", help="ffmpeg me kya hai, kya nahi")
    j.set_defaults(fn=commands.jaanch)

    return p


def main(argv: list[str] | None = None) -> int:
    args = parser_banao().parse_args(argv)
    try:
        return asyncio.run(args.fn(args))
    except KeyboardInterrupt:
        print("\nruk gaya", file=sys.stderr)
        return 130
    except BeautifulAudioError as e:
        # Engine ki apni galti - saaf likho, poora traceback nahi.
        # Traceback se bulane wale ko kuch nahi milta; galti ka matlab
        # milta hai.
        print(f"galti: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
