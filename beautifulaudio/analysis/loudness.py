# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Gaana kitna tez hai - teen tarah se napna.

Yahi engine ka sabse zaruri naap hai. Isi par tay hota hai ki gaana kitna
uthana ya girana hai, aur isi ke bina dusra-pass chal hi nahi sakta.

Do tarike hain:

  poora_naap()  - poora gaana padhta hai. Sahi jawab deta hai. 4 minute ka
                  gaana 8-15 second me nap jata hai, kyunki ffmpeg bajane se
                  kai guna tez padhta hai.

  jhalak()      - sirf shuruaat padhta hai. 2-3 second. Tab kaam aata hai jab
                  poora naap seema paar kar gaya ho.
"""

from __future__ import annotations

from ..errors import AnalysisFailed
from ..settings import DEFAULT, Config
from ..types import Loudness
from ..ffmpeg import parse
from ..ffmpeg.run import run


async def poora_naap(
    source: str,
    *,
    config: Config = DEFAULT,
    timeout: float | None = None,
) -> Loudness:
    """Poore gaane ki asli naap.

    loudnorm ko print_format=json ke saath chalate hain. Isse wo kuch badalta
    nahi, sirf naap kar bata deta hai - aur wahi number dusre pass me wapas
    dene se do-pass poora hota hai.

    Saath me ebur128 bhi chalta hai, kyunki true peak wahi theek deta hai.
    Dono ek hi padhai me ho jate hain, isliye kharcha ek hi baar ka hai.
    """
    tmo = timeout if timeout is not None else config.analysis.timeout_s
    target = config.targets

    args = [
        "-i", source,
        "-vn",
        "-filter_complex",
        (
            f"[0:a]loudnorm="
            f"I={target.integrated_lufs}:"
            f"TP={target.true_peak_dbtp}:"
            f"LRA=11:"                       # naapne ke liye, badalne ke liye nahi
            f"print_format=json[ln];"
            f"[ln]ebur128=peak=true[out]"
        ),
        "-map", "[out]",
        "-f", "null", "-",
    ]

    code, _out, err_bytes = await run(args, timeout=tmo)
    err = err_bytes.decode("utf-8", "replace")

    if code != 0:
        tail = "\n".join(err.strip().splitlines()[-6:])
        raise AnalysisFailed(f"loudness naap nahi ho payi:\n{tail}")

    ln = parse.loudnorm_json(err)
    eb = parse.ebur128(err)

    if not ln and not eb:
        raise AnalysisFailed("ffmpeg ne koi naap hi nahi di")

    # loudnorm ka number zyada bharosemand hai (wo khaas isi ke liye bana hai).
    # Jahan wo na mile wahan ebur128 se kaam chalate hain.
    integrated = ln.get("input_i", eb.get("integrated", -23.0))
    lra = ln.get("input_lra", eb.get("lra", 7.0))
    true_peak = ln.get("input_tp", eb.get("true_peak", -1.0))
    threshold = ln.get("input_thresh", eb.get("threshold", -70.0))
    offset = ln.get("target_offset", 0.0)

    return Loudness(
        integrated=round(integrated, 2),
        true_peak=round(true_peak, 2),
        lra=round(lra, 2),
        threshold=round(threshold, 2),
        offset=round(offset, 2),
    )


async def jhalak(
    source: str,
    *,
    seconds: float = 45.0,
    config: Config = DEFAULT,
) -> Loudness:
    """Sirf shuruaat se andaza.

    Ye poore naap jitna sahi nahi hai - gaana aage chalkar tez ho sakta hai.
    Par ek-pass ke andhe andaze se kahin behtar hai, aur 2-3 second me ho
    jata hai. Tab kaam aata hai jab poore naap ne seema paar kar di ho.
    """
    tmo = min(config.analysis.timeout_s, seconds * 0.5 + 8.0)
    args = [
        "-t", f"{seconds:.1f}",
        "-i", source,
        "-vn",
        "-filter_complex",
        (
            f"[0:a]loudnorm="
            f"I={config.targets.integrated_lufs}:"
            f"TP={config.targets.true_peak_dbtp}:"
            f"LRA=11:print_format=json[ln];"
            f"[ln]ebur128=peak=true[out]"
        ),
        "-map", "[out]",
        "-f", "null", "-",
    ]
    code, _out, err_bytes = await run(args, timeout=tmo)
    err = err_bytes.decode("utf-8", "replace")
    if code != 0:
        raise AnalysisFailed("jhalak se bhi naap nahi ho payi")

    ln = parse.loudnorm_json(err)
    eb = parse.ebur128(err)
    return Loudness(
        integrated=round(ln.get("input_i", eb.get("integrated", -23.0)), 2),
        true_peak=round(ln.get("input_tp", eb.get("true_peak", -1.0)), 2),
        lra=round(ln.get("input_lra", eb.get("lra", 7.0)), 2),
        threshold=round(ln.get("input_thresh", eb.get("threshold", -70.0)), 2),
        offset=round(ln.get("target_offset", 0.0), 2),
    )


def kitna_uthana(loud: Loudness, config: Config = DEFAULT) -> float:
    """Gaane ko kitne dB upar ya niche laana hai.

    Seedha ghatana kaafi nahi hai - do baaton ka dhyan rakhna padta hai:

      1. Peak chhat se takrana nahi chahiye. Isliye jitna uthayenge usse
         peak bhi utna hi uthega - dekh lete hain ki -2 dBTP paar na ho.

      2. Bahut dheeme gaane ko poora uthane par shor bhi uth aata hai.
         Isliye 18 dB se zyada nahi uthate - thoda dheema rehna behtar hai.
    """
    t = config.targets
    chahiye = t.integrated_lufs - loud.integrated

    # Peak ki chhat - isse zyada uthaya to clip hoga
    peak_room = t.true_peak_dbtp - loud.true_peak
    if chahiye > peak_room:
        chahiye = peak_room

    if chahiye > t.max_gain_db:
        chahiye = t.max_gain_db
    elif chahiye < -t.max_cut_db:
        chahiye = -t.max_cut_db

    return round(chahiye, 2)
