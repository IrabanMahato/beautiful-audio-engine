# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Seedha stream karne par awaaz utni hi acchi aaye jitni file banane par.

YAHI IS ENGINE KA ASLI MAQSAD THA.

Purane engine me ek purani shikayat thi: jab gaana pehle download hota
tha aur phir bajta tha, awaaz acchi aati thi. Jab seedha stream hota tha,
wahi gaana phika lagta tha.

Wajah pata chalne par saaf ho gaya: py-tgcalls ke MediaStream me poora
filter_complex nahi diya ja sakta, sirf '-af' chalta hai. Aur '-af' me wo
hisse nahi chal sakte jo awaaz ko baantte hain (115 Hz se niche mono,
multiband, dynamic EQ, asli de-esser). Yani stream par aadhi chain hi
chalti thi - par gain ka hisaab POORI chain ka hota tha.

Nateeja: streaming 1.5 dB dheemi. Ilaj: dono raaston ki apni-apni naap
aur apna-apna gain.
"""

from __future__ import annotations

import shutil
import subprocess

import pytest

from beautifulaudio import Engine
from beautifulaudio.report import compare

ffmpeg_hai = shutil.which("ffmpeg") is not None
pytestmark = [
    pytest.mark.skipif(not ffmpeg_hai, reason="ffmpeg nahi mila"),
    pytest.mark.dheema,
]


def banao(src: str, out: str, *, af: str | None = None, fc: str | None = None) -> None:
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", src]
    if af:
        cmd += ["-af", af]
    else:
        cmd += ["-filter_complex", fc, "-map", "[out]"]
    cmd += ["-c:a", "libopus", "-b:a", "128k", out]
    r = subprocess.run(cmd, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-500:]


async def test_dono_raaste_ek_hi_awaaz_par_aate_hain(gaana, ghar, tmp_path, napo_file):
    from dataclasses import replace

    from beautifulaudio import DEFAULT

    eng = Engine(replace(DEFAULT, work_dir=str(tmp_path / "cache")))
    await eng.taiyar_ho_jao()
    t = await eng.taiyari(gaana, chaabi="svf1")

    af_out = str(ghar / "svf_af.opus")
    fc_out = str(ghar / "svf_fc.opus")
    banao(gaana, af_out, af=t.af)
    banao(gaana, fc_out, fc=t.filter_complex)

    a = await napo_file(af_out)
    b = await napo_file(fc_out)
    farak = abs(a.loudness.integrated - b.loudness.integrated)
    assert farak < 1.0, (
        f"streaming {a.loudness.integrated:.1f} LUFS, file "
        f"{b.loudness.integrated:.1f} LUFS - {farak:.1f} dB ka farak"
    )
    await eng.band_karo()


async def test_dono_raaste_nishane_par_aate_hain(gaana, ghar, tmp_path, napo_file):
    from dataclasses import replace

    from beautifulaudio import DEFAULT

    eng = Engine(replace(DEFAULT, work_dir=str(tmp_path / "cache")))
    await eng.taiyar_ho_jao()
    t = await eng.taiyari(gaana, chaabi="svf2")

    for naam, out, kw in (
        ("streaming", str(ghar / "svf2_af.opus"), {"af": t.af}),
        ("file", str(ghar / "svf2_fc.opus"), {"fc": t.filter_complex}),
    ):
        banao(gaana, out, **kw)
        m = await napo_file(out)
        assert abs(m.loudness.integrated + 16.0) < 1.5, (
            f"{naam}: {m.loudness.integrated:.1f} LUFS"
        )
        # Opus ke BAAD chhat ke andar - yahi asli wada hai, kyunki sunne
        # wale tak Opus se hokar hi pahunchta hai
        assert m.loudness.true_peak <= -1.8, f"{naam}: peak {m.loudness.true_peak}"
    await eng.band_karo()


async def test_dono_raaston_ki_naap_alag_jama_hoti_hai(gaana, tmp_path):
    from dataclasses import replace

    from beautifulaudio import DEFAULT

    eng = Engine(replace(DEFAULT, work_dir=str(tmp_path / "cache")))
    await eng.taiyar_ho_jao()
    t = await eng.taiyari(gaana, chaabi="svf3")
    m = t.naap
    assert m.chain_lufs is not None and m.seedha_lufs is not None
    assert m.chain_id != m.seedha_id
    # Dono ka asar sach me alag hona chahiye - warna do naap rakhne ka
    # koi matlab nahi tha
    assert abs(m.chain_lufs - m.seedha_lufs) > 0.2
    assert t.faisla.gain_db != t.faisla_file.gain_db
    await eng.band_karo()


async def test_streaming_wala_nateeja_bhi_narm_hota_hai(gaana, ghar, tmp_path,
                                                        napo_file):
    """Stream par aadhi chain chalti hai - phir bhi narmi bachni chahiye."""
    from dataclasses import replace

    from beautifulaudio import DEFAULT

    eng = Engine(replace(DEFAULT, work_dir=str(tmp_path / "cache")))
    await eng.taiyar_ho_jao()
    t = await eng.taiyari(gaana, chaabi="svf4")
    out = str(ghar / "svf4.wav")
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", gaana,
         "-af", t.af, out], check=True, capture_output=True,
    )
    baad = await napo_file(out)
    narm, wajah = compare.narm_hai(t.naap, baad)
    assert narm, wajah
    assert compare.kuch_badla(t.naap, baad)
    await eng.band_karo()
