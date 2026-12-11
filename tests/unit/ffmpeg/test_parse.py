# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""ffmpeg ki baaton ko padhne wala - parse.

ffmpeg saari naap stderr par likhta hai, insaan ke padhne ke liye bani
lines me. Unhe padhna nazuk kaam hai: ffmpeg ke build badalte hain, lines
ka roop thoda badalta hai, aur parse chup-chaap khali jawab de deta hai.
Aur khali jawab ka matlab hota hai "surakshit setting" - yani engine
andha ho jata hai aur kisi ko pata nahi chalta.

Isliye yahan asli ffmpeg ki chhapi hui lines rakhi hain (dono roop me),
aur jaanch ki jati hai ki dono se sahi number nikalta hai.
"""

from __future__ import annotations

from beautifulaudio.ffmpeg import parse

EBUR128 = """
[Parsed_ebur128_0 @ 0x55] Summary:

  Integrated loudness:
    I:         -16.3 LUFS
    Threshold: -26.8 LUFS

  Loudness range:
    LRA:         5.4 LU
    Threshold: -36.9 LUFS
    LRA low:   -21.2 LUFS
    LRA high:  -15.8 LUFS

  True peak:
    Peak:       -2.1 dBFS
"""

LOUDNORM = """
[Parsed_loudnorm_0 @ 0x55]
{
	"input_i" : "-34.08",
	"input_tp" : "-19.10",
	"input_lra" : "1.20",
	"input_thresh" : "-44.20",
	"output_i" : "-16.00",
	"output_tp" : "-2.00",
	"output_lra" : "1.20",
	"output_thresh" : "-26.10",
	"normalization_type" : "dynamic",
	"target_offset" : "0.09"
}
"""

VOLUMEDETECT = """
[Parsed_volumedetect_0 @ 0x55] n_samples: 1440000
[Parsed_volumedetect_0 @ 0x55] mean_volume: -27.4 dB
[Parsed_volumedetect_0 @ 0x55] max_volume: -3.1 dB
"""


def test_ebur128_se_teeno_number():
    got = parse.ebur128(EBUR128)
    assert got["integrated"] == -16.3
    assert got["lra"] == 5.4
    assert got["true_peak"] == -2.1


def test_loudnorm_json_padhta_hai():
    got = parse.loudnorm_json(LOUDNORM)
    assert got["input_i"] == -34.08
    assert got["input_tp"] == -19.10
    assert got["input_lra"] == 1.20


def test_volumedetect():
    got = parse.volumedetect(VOLUMEDETECT)
    assert got["mean_db"] == -27.4
    assert got["max_db"] == -3.1


def test_kachra_dene_par_khali_jawab_par_girta_nahi():
    """Kachra aane par khali dict aana chahiye, galti nahi.

    Khali dict ko aage ka code pehchanta hai aur surakshit setting par
    girta hai. Galti phenkne se gaana bilkul nahi bajta.
    """
    assert parse.ebur128("kuch bhi nahi") == {}
    assert parse.loudnorm_json("{ adhoora") == {}


def test_chuppi_shuru_me_pakdi_jati_hai():
    err = """
[silencedetect @ 0x55] silence_start: 0
[silencedetect @ 0x55] silence_end: 12.0004 | silence_duration: 12.0004
"""
    lead, tail = parse.silence_edges(err, duration=34.0)
    assert 11.9 < lead < 12.1
    assert tail == 0.0


def test_ant_ki_chuppi_naye_ffmpeg_par_bhi_pakdi_jati_hai():
    """Naye build EOF par silence_end bhi chhapte hain.

    Pehle sirf "silence_end hi nahi aaya" wali soorat dekhi thi, aur naye
    ffmpeg par ant ki chuppi kabhi pakdi hi nahi jaati thi - jaanch me 6
    second ki saaf chuppi 0.00 bani rahi.
    """
    err = """
[silencedetect @ 0x55] silence_start: 0
[silencedetect @ 0x55] silence_end: 12.0004 | silence_duration: 12.0004
[silencedetect @ 0x55] silence_start: 28.0008
[silencedetect @ 0x55] silence_end: 34.0001 | silence_duration: 5.99931
"""
    lead, tail = parse.silence_edges(err, duration=34.0)
    assert 11.9 < lead < 12.1
    assert 5.8 < tail < 6.1


def test_ant_ki_chuppi_purane_ffmpeg_par_bhi():
    """Purane build file khatam hote hi chup ho jate hain - silence_end
    nahi aata."""
    err = """
[silencedetect @ 0x55] silence_start: 28.0008
"""
    lead, tail = parse.silence_edges(err, duration=34.0)
    assert lead == 0.0
    assert 5.8 < tail < 6.1


def test_beech_ki_chuppi_nahi_ginti():
    """Gaane ke beech ki chuppi kaatni nahi hoti - wo gaane ka hissa hai."""
    err = """
[silencedetect @ 0x55] silence_start: 45.2
[silencedetect @ 0x55] silence_end: 46.9 | silence_duration: 1.7
"""
    lead, tail = parse.silence_edges(err, duration=180.0)
    assert lead == 0.0
    assert tail == 0.0
