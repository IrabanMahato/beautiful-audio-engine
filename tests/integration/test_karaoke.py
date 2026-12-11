# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Karaoke - purane tarike se kitna behtar hai, naap kar dekho.

Purana tarika: poore gaane se "beech ka hissa" ghata do. Gayak beech me
hota hai, to wo kam ho jata tha - par uske saath kick, snare aur bass bhi
chale jate the, kyunki wo bhi beech me hote hain. Nateeja: gaana khokhla,
patla, aur sunne layak nahi.

Naya tarika: 160 Hz par do hisse. Niche ka hissa chhua hi nahi jata,
isliye bass aur kick bache rehte hain; sirf upar se beech ka hissa hatta
hai.

Jaanch do cheezein naapti hai: gayak kitna hata (middle ka hissa) aur
bass kitna bacha. Dono chahiye - sirf gayak hatana aasan hai, bass bachate
hue hatana asli kaam hai.
"""

from __future__ import annotations

import shutil
import subprocess
import wave

import numpy as np
import pytest

from beautifulaudio.settings import DEFAULT
from beautifulaudio.vocals import quick

ffmpeg_hai = shutil.which("ffmpeg") is not None
pytestmark = [
    pytest.mark.skipif(not ffmpeg_hai, reason="ffmpeg nahi mila"),
    pytest.mark.dheema,
]


def pado(path: str):
    with wave.open(path) as w:
        sr = w.getframerate()
        ch = w.getnchannels()
        raw = w.readframes(w.getnframes())
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0
    if ch == 2:
        x = x.reshape(-1, 2)
    else:
        x = np.stack([x, x], axis=1)
    return x, sr


def mid_ka_star(path: str, lo: float = 300.0, hi: float = 4000.0) -> float:
    """Beech wali awaaz (mid) kitni hai - sirf gayak ke ilake me.

    Band laga kar naapna ZARURI hai. Poore mid ka star naapne par jawab
    galat aata hai, kyunki bass aur kick bhi beech me hote hain aur unhe
    hum JAANBUJH KAR bacha rahe hain - wahi is tarike ka poora maqsad
    hai. Pehli baar yahi galti ki thi: mid ka 82% "bacha hua" dikha, aur
    wo 82% zyadatar bass tha, gayak nahi.

    300-4000 Hz hi gayak ka asli ilaka hai.
    """
    x, sr = pado(path)
    mid = (x[:, 0] + x[:, 1]) / 2.0
    n = 8192
    if mid.size < n:
        return 0.0
    urja = np.zeros(n // 2 + 1)
    frames = 0
    for s in range(0, mid.size - n, n):
        urja += np.abs(np.fft.rfft(mid[s:s + n] * np.hanning(n))) ** 2
        frames += 1
    urja /= max(frames, 1)
    freqs = np.fft.rfftfreq(n, 1.0 / sr)
    return float(urja[(freqs >= lo) & (freqs <= hi)].sum())


def bass_ka_star(path: str) -> float:
    """160 Hz se niche kitni urja hai."""
    x, sr = pado(path)
    mono = x.mean(axis=1)
    n = 8192
    if mono.size < n:
        return 0.0
    urja = np.zeros(n // 2 + 1)
    frames = 0
    for s in range(0, mono.size - n, n):
        urja += np.abs(np.fft.rfft(mono[s:s + n] * np.hanning(n))) ** 2
        frames += 1
    urja /= max(frames, 1)
    freqs = np.fft.rfftfreq(n, 1.0 / sr)
    return float(urja[freqs < 160.0].sum())


def chalao(src: str, out: str, fc: str) -> None:
    r = subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", src,
         "-filter_complex", f"[0:a]{fc}[out]", "-map", "[out]", out],
        capture_output=True, text=True,
    )
    assert r.returncode == 0, r.stderr[-400:]


# Purana tarika - poore gaane se beech ka hissa ghata dena.
# (mlev ki seema 0.015625 hai, usse niche dene par ffmpeg poora
# filter_complex thukra deta hai - isliye 0.02 par rakha hai, wahi jo
# naye tarike ki bhi farsh hai.)
PURANA = "stereotools=mlev=0.02:slev=1.0:sbal=0:mpan=0:phase=0"


async def test_naya_karaoke_gayak_hatata_hai(gaana_stereo, naap_stereo, ghar):
    out = str(ghar / "kar_naya.wav")
    chalao(gaana_stereo, out, quick.filter_banao(naap_stereo, DEFAULT))
    pehle = mid_ka_star(gaana_stereo)
    baad = mid_ka_star(out)
    bacha = baad / pehle * 100.0
    assert bacha < 45.0, f"beech wali awaaz ka {bacha:.0f}% bacha hai"


async def test_naya_karaoke_bass_bachata_hai(gaana_stereo, naap_stereo, ghar):
    """Yahi asli farak hai. Purana tarika bass ka sirf 5% bachata tha."""
    out = str(ghar / "kar_bass.wav")
    chalao(gaana_stereo, out, quick.filter_banao(naap_stereo, DEFAULT))
    bacha = bass_ka_star(out) / bass_ka_star(gaana_stereo) * 100.0
    assert bacha > 60.0, f"bass ka sirf {bacha:.0f}% bacha"


async def test_purane_tarike_se_behtar_hai(gaana_stereo, naap_stereo, ghar):
    """Dono tarike chala kar seedha milao."""
    naya = str(ghar / "kar_cmp_naya.wav")
    purana = str(ghar / "kar_cmp_purana.wav")
    chalao(gaana_stereo, naya, quick.filter_banao(naap_stereo, DEFAULT))
    chalao(gaana_stereo, purana, PURANA)

    asli_bass = bass_ka_star(gaana_stereo)
    naya_bass = bass_ka_star(naya) / asli_bass * 100.0
    purana_bass = bass_ka_star(purana) / asli_bass * 100.0
    assert naya_bass > purana_bass * 2.0, (
        f"naya {naya_bass:.0f}% bass bachata hai, purana {purana_bass:.0f}% - "
        f"farak kaafi nahi"
    )


async def test_karaoke_ke_baad_bhi_awaaz_marti_nahi(gaana_stereo, naap_stereo,
                                                    ghar, napo_file):
    """Beech hatane ke baad poori awaaz dheemi ho jati hai - uska khayal
    rakha gaya hai ya nahi."""
    out = str(ghar / "kar_star.wav")
    chalao(gaana_stereo, out, quick.filter_banao(naap_stereo, DEFAULT))
    pehle = await napo_file(gaana_stereo)
    baad = await napo_file(out)
    gira = pehle.loudness.integrated - baad.loudness.integrated
    assert gira < 8.0, f"karaoke ke baad awaaz {gira:.1f} dB gir gayi"


async def test_acapella_ulta_kaam_karta_hai(gaana_stereo, naap_stereo, ghar):
    """Sirf gayak - yani mid rakho, side hatao."""
    out = str(ghar / "kar_acapella.wav")
    chalao(gaana_stereo, out, quick.sirf_gayak(naap_stereo, DEFAULT))
    x, _sr = pado(out)
    side = float(np.sqrt((((x[:, 0] - x[:, 1]) / 2.0) ** 2).mean()))
    mid = float(np.sqrt((((x[:, 0] + x[:, 1]) / 2.0) ** 2).mean()))
    assert mid > side * 5.0, "acapella me side bacha hua hai"


async def test_nakli_stereo_par_karaoke_mana_karta_hai(gaana, naap):
    """Mana karna behtar hai - warna gaana bajta hai aur usme awaaz hi
    nahi hoti."""
    from beautifulaudio.errors import BeautifulAudioError

    ho_sakta, wajah = quick.ho_sakta_hai(naap)
    if not ho_sakta:
        assert wajah
        with pytest.raises(BeautifulAudioError):
            quick.filter_banao(naap, DEFAULT)
