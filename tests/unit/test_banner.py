# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Kaam poora hone par chhapne wala banner - banner.py.

Banner sajawat hai, par uski do galtiyan asli nuksaan karti hain:

  1. `--json` ke saath banner stdout par chala jaye - tab JSON toot jata
     hai aur use koi program padh nahi pata. Isliye banner stderr par jata
     hai.

  2. Pipe ya log file me rang chale jayein - tab pm2 ke log me `\\033[92m`
     jaisa kachra bhar jata hai. Isliye rang sirf asli terminal par.

Teesri baat waqt ki hai: ek process me banner ek hi baar chahiye. Bot me
Engine ek hi banta hai, par koi do baar bana le to log me do banner nahi
dikhne chahiye.
"""

from __future__ import annotations

import io
import json
import subprocess
import sys

import pytest

from beautifulaudio import banner
from beautifulaudio.version import __version__


@pytest.fixture(autouse=True)
def taza_banner(monkeypatch):
    """Har test ke liye banner ki yaad saaf - warna pehla test hi use
    'chhap chuka' bana deta hai aur baaki sab chup rehte hain."""
    banner.bhool_jao()
    monkeypatch.delenv("BAE_NO_BANNER", raising=False)
    monkeypatch.delenv("NO_COLOR", raising=False)
    yield
    banner.bhool_jao()


# ---------------------------------------------------------------- shakal

def test_naam_teen_line_ka_hai():
    assert len(banner.NAAM) == 3


def test_poora_naam_likha_hai():
    """Pehle art me sirf "BAE" likha tha; poora naam chahiye tha.

    Art box ke akshar se banta hai, isliye usme "BEAUTIFUL" dhoondhna
    bekaar hai. Jo cheez sach batati hai wo CHAUDAI hai: isi font me
    "BAE" lagbhag 9 column leta hai, aur "BEAUTIFUL AUDIO ENGINE" 58.
    55 ki had dono ke beech saaf farak kar deti hai.
    """
    assert len(banner.NAAM[0]) >= 55, (
        f"art sirf {len(banner.NAAM[0])} column ki hai - itni me poora naam "
        f"aa hi nahi sakta, yani kisi ne use chhota kar diya"
    )


def test_asi_terminal_me_bhi_toota_nahi(capsys):
    """80 column wale terminal me poora aa jana chahiye - warna har line
    toot kar do line me aati hai aur banner bekaar lagta hai."""
    for line in banner.banao("setup complete · ffmpeg 7.1.2 · 318 filters"
                             " · all present").splitlines():
        assert len(line) <= 80, f"{len(line)} column ki line: {line}"


def test_teeno_line_ki_chaudai_ek_jaisi_hai():
    """Alag chaudai par art tedha dikhta hai."""
    assert len({len(l) for l in banner.NAAM}) == 1


def test_banner_me_zaruri_baatein_hain():
    s = banner.banao()
    assert __version__ in s
    assert "Iraban Mahato" in s
    assert "2026" in s
    assert "github.com/IrabanMahato" in s


def test_haal_ki_line_judti_hai():
    s = banner.banao("setup complete")
    assert "[BAE]" in s
    assert "setup complete" in s


def test_haal_na_ho_to_BAE_wali_line_nahi_aati():
    assert "[BAE]" not in banner.banao()


# ---------------------------------------------------------------- rang

def test_rang_bina_maange_nahi_aate():
    assert "\033[" not in banner.banao("kuch", rang=False)


def test_maangne_par_rang_aate_hain():
    assert "\033[" in banner.banao("kuch", rang=True)


def test_pipe_me_rang_nahi_jate():
    """io.StringIO terminal nahi hai - jaise pipe ya log file."""
    assert not banner.rang_chalega(io.StringIO())


def test_NO_COLOR_maana_jata_hai(monkeypatch):
    class NakliTTY(io.StringIO):
        def isatty(self):
            return True

    assert banner.rang_chalega(NakliTTY())
    monkeypatch.setenv("NO_COLOR", "1")
    assert not banner.rang_chalega(NakliTTY())


def test_TERM_dumb_par_rang_nahi(monkeypatch):
    class NakliTTY(io.StringIO):
        def isatty(self):
            return True

    monkeypatch.setenv("TERM", "dumb")
    assert not banner.rang_chalega(NakliTTY())


def test_ajeeb_stream_par_girta_nahi():
    class Ajeeb:
        def isatty(self):
            raise OSError("kuch bhi")

    assert not banner.rang_chalega(Ajeeb())


# ---------------------------------------------------------------- chhapna

def test_chhapta_hai():
    out = io.StringIO()
    assert banner.chhapo("test haal", stream=out)
    assert "[BAE]" in out.getvalue()


def test_ek_process_me_ek_hi_baar():
    a, b = io.StringIO(), io.StringIO()
    assert banner.chhapo("pehla", stream=a)
    assert not banner.chhapo("dusra", stream=b)
    assert b.getvalue() == ""


def test_dobara_maangne_par_phir_chhapta_hai():
    a, b = io.StringIO(), io.StringIO()
    banner.chhapo("pehla", stream=a)
    assert banner.chhapo("dusra", stream=b, dobara=True)
    assert "dusra" in b.getvalue()


def test_BAE_NO_BANNER_se_band_ho_jata_hai(monkeypatch):
    monkeypatch.setenv("BAE_NO_BANNER", "1")
    out = io.StringIO()
    assert not banner.chhapo("test", stream=out)
    assert out.getvalue() == ""


@pytest.mark.parametrize("value", ["1", "true", "TRUE", "yes", "on"])
def test_band_karne_ke_kai_tarike_chalte_hain(monkeypatch, value):
    monkeypatch.setenv("BAE_NO_BANNER", value)
    assert banner.band_hai()


def test_khali_value_se_band_nahi_hota(monkeypatch):
    monkeypatch.setenv("BAE_NO_BANNER", "")
    assert not banner.band_hai()


def test_toota_hua_stream_kaam_nahi_rokta():
    """Banner sajawat hai - uski wajah se kaam kabhi nahi rukna chahiye."""
    class Toota:
        def isatty(self):
            return False

        def write(self, _s):
            raise OSError("pipe band ho gaya")

        def flush(self):
            pass

    assert banner.chhapo("test", stream=Toota()) is False


# ---------------------------------------------------------------- haal lines

def test_setup_wali_line():
    s = banner.haal_setup("7.1.2", 318, [])
    assert "setup complete" in s and "7.1.2" in s and "318" in s


def test_kami_hone_par_line_sach_bolti_hai():
    """Jhootha "complete" likhna sabse bura hoga."""
    s = banner.haal_setup("7.1.2", 300, ["asubboost", "aexciter"])
    assert "complete" not in s.replace("incomplete", "")
    assert "2 missing" in s


def test_file_wali_line_me_asli_naap_hoti_hai():
    s = banner.haal_file("new.opus", -16.3, -2.6, 215.4)
    assert "new.opus" in s and "-16.3" in s and "-2.6" in s


def test_engine_wali_line():
    s = banner.haal_engine(318, 1284)
    assert "engine ready" in s
    assert "1,284" in s, "bade number me comma hona chahiye, padhne ke liye"


# ---------------------------------------------------------------- CLI

JAD = str(__import__("pathlib").Path(__file__).resolve().parents[2])


def cli(*args, **kw):
    return subprocess.run([sys.executable, "-m", "beautifulaudio", *args],
                          capture_output=True, text=True, cwd=JAD,
                          timeout=300, **kw)


@pytest.mark.dheema
def test_cli_banner_stderr_par_jata_hai_stdout_par_nahi(gaana):
    """Yahi wo baat hai jo JSON ko bachati hai."""
    r = cli("napo", gaana, "--json")
    assert r.returncode == 0, r.stderr[-300:]
    json.loads(r.stdout)                      # stdout saaf JSON hona chahiye
    assert "[BAE]" not in r.stdout


@pytest.mark.dheema
def test_json_ke_saath_banner_bilkul_nahi_aata(gaana):
    r = cli("napo", gaana, "--json")
    assert "[BAE]" not in r.stdout + r.stderr


@pytest.mark.dheema
def test_jaanch_ke_baad_banner_aata_hai():
    r = cli("jaanch")
    assert r.returncode == 0
    assert "[BAE] setup complete" in r.stderr


@pytest.mark.dheema
def test_pipe_me_rang_nahi_aate():
    """subprocess ka output pipe hai, terminal nahi."""
    r = cli("jaanch")
    assert "\033[" not in r.stderr


@pytest.mark.dheema
def test_env_se_CLI_ka_banner_bhi_band_hota_hai():
    import os

    env = dict(os.environ, BAE_NO_BANNER="1")
    r = cli("jaanch", env=env)
    assert r.returncode == 0
    assert "[BAE]" not in r.stderr
