# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Aakhri pehredaar - guard.

Yahan do asli keede pakde ja chuke hain, aur dono par jaanch hai:

  1. TRUE PEAK vs SAMPLE PEAK: alimiter sirf wahi chotiyan dekhta hai jo
     sample par baithi hain. Do sample ke BEECH bhi choti hoti hai, aur wo
     analog bante waqt (ya Opus encode hote waqt) bahar aa jati hai.
     Nateeja: -2.0 par limit lagane par bhi asli true peak -1.5 nikalta
     tha. Ilaj - limiter ko 4 guna upar ki rate par chalana.

  2. CODEC HEADROOM: chain theek -2.0 dBTP par chhodti thi, aur usi awaaz
     ko Opus me encode karne par -1.5 nikalta tha; bhari preset par -0.8
     tak. Yani chhat sunne wale tak paar ki hui pahunch rahi thi. Ilaj -
     limiter ko ek dB niche rokna.
"""

from __future__ import annotations

from dataclasses import replace

from beautifulaudio.chain import guard
from beautifulaudio.ffmpeg.graph import Graph
from beautifulaudio.settings import DEFAULT


def test_limiter_4x_oversample_par_chalta_hai():
    """Oversample ke bina beech wali chotiyan dikhti hi nahi."""
    g = Graph()
    guard.limiter(g, DEFAULT)
    s = g.build()
    assert "alimiter" in s
    up = DEFAULT.analysis.sample_rate * guard.OVERSAMPLE
    assert f"aresample={up}" in s
    assert f"aresample={DEFAULT.analysis.sample_rate}" in s


def test_oversample_band_karne_par_bhi_limiter_lagta_hai():
    g = Graph()
    guard.limiter(g, DEFAULT, oversample=False)
    s = g.build()
    assert "alimiter" in s
    assert "aresample=192000" not in s


def test_limiter_ki_chhat_codec_headroom_ke_baad_hai():
    """Chhat sunne wale tak pahunchni chahiye, limiter tak nahi."""
    g = Graph()
    guard.limiter(g, DEFAULT)
    s = g.build()
    chahiye = 10 ** ((DEFAULT.targets.true_peak_dbtp
                      - DEFAULT.targets.codec_headroom_db) / 20.0)
    assert f"limit={chahiye:.6f}" in s


def test_headroom_badalne_par_chhat_badalti_hai():
    a = Graph(); guard.limiter(a, DEFAULT)
    cfg = replace(DEFAULT, targets=replace(DEFAULT.targets, codec_headroom_db=3.0))
    b = Graph(); guard.limiter(b, cfg)
    assert a.build() != b.build()


def test_limiter_apne_aap_normalise_nahi_karta():
    """level=disabled zaruri hai - warna limiter khud awaaz uthata hai aur
    -16 LUFS ka saara hisaab bekaar ho jata hai."""
    g = Graph()
    guard.limiter(g, DEFAULT)
    assert "level=disabled" in g.build()


def test_soft_clip_tanh_se_hota_hai_hard_clip_se_nahi():
    """Hard clip kona banata hai, aur kone ka matlab hai upari sur - yani
    chubhan. tanh gol mod deta hai."""
    g = Graph()
    guard.soft_clip(g, 1.0, DEFAULT)
    s = g.build()
    assert "tanh" in s


def test_fade_in_click_rokta_hai():
    g = Graph()
    guard.fade_in(g, 0.4)
    assert "afade=t=in" in g.build()
    g2 = Graph()
    guard.fade_in(g2, 0.0)
    assert len(g2) == 0


def test_aakhir_me_48k_stereo_par_aata_hai():
    g = Graph()
    guard.format_out(g, DEFAULT)
    s = g.build()
    assert "aformat" in s
    assert "48000" in s
