# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Terminal se engine - cli.

Ye hissa bot ke liye nahi hai. Ye do kaam ke liye hai:

  - naya VPS set karne ke baad 'jaanch' chala kar dekhna ki ffmpeg me sab
    kuch hai ya nahi
  - jab kisi gaane me kuch ajeeb lage, usi file par 'napo' chala kar
    dekhna ki engine use kaisa dekh raha hai

Isliye jaanch ka tarika bhi wahi hai: asli command chala kar dekho ki
jawab aata hai aur exit code theek hai.
"""

from __future__ import annotations

import shutil
import subprocess
import sys

import pytest

ffmpeg_hai = shutil.which("ffmpeg") is not None
pytestmark = [
    pytest.mark.skipif(not ffmpeg_hai, reason="ffmpeg nahi mila"),
    pytest.mark.dheema,
]

JAD = str(__import__("pathlib").Path(__file__).resolve().parents[2])


def chalao(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", "beautifulaudio", *args],
        capture_output=True, text=True, cwd=JAD, timeout=600,
    )


def test_version_dikhta_hai():
    r = chalao("--version")
    assert r.returncode == 0
    assert "beautifulaudio" in r.stdout.lower()


def test_jaanch_chalti_hai():
    r = chalao("jaanch")
    assert r.returncode == 0, r.stderr[-400:]
    assert "ZARURI" in r.stdout
    assert "sab zaruri filter maujood hain" in r.stdout


def test_napo_poori_report_deta_hai(gaana):
    r = chalao("napo", gaana)
    assert r.returncode == 0, r.stderr[-400:]
    assert "NAAP" in r.stdout
    assert "LUFS" in r.stdout
    assert "BPM" in r.stdout or "raftaar" in r.stdout


def test_napo_json_bhi_de_sakta_hai(gaana):
    import json

    r = chalao("napo", gaana, "--json")
    assert r.returncode == 0, r.stderr[-400:]
    d = json.loads(r.stdout)
    assert "lufs" in d and "quality" in d


def test_effects_saari_soochi_dikhata_hai():
    r = chalao("effects")
    assert r.returncode == 0
    assert "Bass" in r.stdout
    assert "Party" in r.stdout


def test_chain_dono_roop_dikhata_hai(gaana):
    r = chalao("chain", gaana)
    assert r.returncode == 0, r.stderr[-400:]
    assert "POORA GRAPH" in r.stdout
    assert "SEEDHI MAALA" in r.stdout
    assert "KYA-KYA LAGA" in r.stdout


def test_banao_file_banata_hai_aur_jaanch_karta_hai(gaana, ghar):
    out = str(ghar / "cli_out.opus")
    r = chalao("banao", gaana, "-o", out, "--check")
    assert r.returncode == 0, r.stderr[-600:]
    assert "ban gaya" in r.stdout
    assert "PEHLE vs BAAD" in r.stdout
    assert "[OK]" in r.stdout
    import os
    assert os.path.getsize(out) > 1000


def test_banao_bass_ke_saath(gaana, ghar):
    out = str(ghar / "cli_bass.opus")
    r = chalao("banao", gaana, "-o", out, "--bass", "monster")
    assert r.returncode == 0, r.stderr[-600:]


def test_milao_do_file_ki_naap_milata_hai(gaana, ghar):
    out = str(ghar / "cli_cmp.opus")
    chalao("banao", gaana, "-o", out)
    r = chalao("milao", gaana, out)
    assert r.returncode == 0, r.stderr[-400:]
    assert "PEHLE vs BAAD" in r.stdout
    assert "JAANCH" in r.stdout


def test_jo_file_nahi_hai_uspar_saaf_galti():
    """Poora traceback dene se bulane wale ko kuch nahi milta - galti ka
    matlab milta hai."""
    r = chalao("napo", "aisi-koi-file-nahi.mp3")
    assert r.returncode != 0
    assert "Traceback" not in r.stderr
    assert "galti" in r.stderr.lower() or "nahi" in r.stderr.lower()


def test_anjaan_command_par_madad_dikhti_hai():
    r = chalao("aisa-koi-kaam-nahi")
    assert r.returncode != 0
    assert "usage" in (r.stderr + r.stdout).lower()
