# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Saare test ka saanjha saaman - gaane, naapein aur async ki vyavastha.

ASYNC KA JUGAAD:
Engine ka lagbhag poora kaam async hai, par pytest khud async test nahi
chala sakta - uske liye pytest-asyncio naam ka alag package lagta hai.

Hum wo package istemal nahi karte. Neeche wala chhota hook hi kaam kar
deta hai: jo test function coroutine lautaye, use asyncio.run se chala
do. Pandrah line ka ye jugaad ek poori dependency bachata hai, aur
dependency bachane ka matlab hai ki jis VPS par bot chalta hai wahan test
chalane ke liye kuch extra install nahi karna padta.

GAANE BANANE KI BAAT:
Test ke liye asli gaane nahi rakhte - na copyright ka jhanjhat, na repo ka
wazan badhta. Sab kuch numpy se banta hai, aur banane wala khud jaanta hai
ki usne kya banaya hai (kitni BPM, kitni awaaz). Isliye jaanch "lagbhag
theek lag raha hai" nahi, "jo banaya tha wahi nikla ya nahi" hoti hai.

Naap mehngi hai (lagbhag 1.5 second ek gaane ki), isliye session bhar me
ek baar hoti hai aur sab test usi ko istemal karte hain.
"""

from __future__ import annotations

import asyncio
import inspect
import os
import shutil
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "fixtures"))
sys.path.insert(0, os.path.dirname(HERE))

import make_audio as fx  # noqa: E402

from beautifulaudio.analysis import profile as analysis_profile  # noqa: E402
from beautifulaudio.ffmpeg import detect  # noqa: E402


# ---------------------------------------------------------------- async hook

def pytest_pyfunc_call(pyfuncitem):
    """Coroutine lautane wale test ko chala do.

    pytest khud async function ko dekh kar chhod deta hai (aur chetawani
    deta hai ki kuch nahi chala). Ye hook usi ko pakad kar asyncio.run se
    chalata hai.
    """
    fn = pyfuncitem.obj
    if not inspect.iscoroutinefunction(fn):
        return None

    chahiye = {
        naam: pyfuncitem.funcargs[naam]
        for naam in pyfuncitem._fixtureinfo.argnames
    }
    asyncio.run(fn(**chahiye))
    return True      # pytest ko bata do ki test chal gaya


def pytest_configure(config):
    config.addinivalue_line(
        "markers", "ffmpeg: ye test ffmpeg ke bina nahi chalega"
    )
    config.addinivalue_line(
        "markers", "dheema: ye test waqt leta hai (ffmpeg chalata hai)"
    )


# ---------------------------------------------------------------- ffmpeg

def _ffmpeg_hai() -> bool:
    return shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None


ffmpeg_chahiye = pytest.mark.skipif(
    not _ffmpeg_hai(), reason="ffmpeg/ffprobe nahi mila"
)


@pytest.fixture(scope="session", autouse=True)
def filter_jaanch():
    """Session ke shuru me ek baar ffmpeg se poochho uske paas kya hai.

    autouse isliye hai ki detect.hai() jaanch se pehle hamesha True
    lautata hai - aur us haal me wo test jo "filter nahi hai" wala raasta
    dekhte hain, galat nateeja dete.
    """
    if _ffmpeg_hai():
        asyncio.run(detect.jaancho())
    return True


# ---------------------------------------------------------------- gaane

@pytest.fixture(scope="session")
def ghar(tmp_path_factory):
    """Session bhar ke liye ek jagah jahan bane hue gaane rakhe jayenge."""
    return tmp_path_factory.mktemp("bae")


@pytest.fixture(scope="session")
def gaana(ghar):
    """Aam gaana - 128 BPM, 8 bar, jaanbujh kar dheema (-34 LUFS)."""
    p = str(ghar / "gaana.wav")
    st, sach = fx.build_track(bpm=128.0, bars=8)
    fx.write_wav(p, st)
    return p


@pytest.fixture(scope="session")
def gaana_sach():
    """Us gaane ke bare me jo sach hum jaante hain."""
    _st, sach = fx.build_track(bpm=128.0, bars=8)
    return sach


@pytest.fixture(scope="session")
def gaana_stereo(ghar):
    """Asli stereo - gayak beech me, guitar baayein, keys daayein."""
    p = str(ghar / "stereo.wav")
    st, _ = fx.build_stereo_track(bpm=100.0, bars=8)
    fx.write_wav(p, st)
    return p


@pytest.fixture(scope="session")
def baat(ghar):
    """Bolne jaisi awaaz - formant, ruk-ruk kar, bina bass."""
    p = str(ghar / "baat.wav")
    fx.write_wav(p, fx.build_speech(seconds=14.0))
    return p


@pytest.fixture(scope="session")
def ghatiya(ghar, gaana):
    """Kam bitrate ka source - 48 kbps mp3 se hokar wapas.

    Nakli "ghatiya" (lowpass se) se kaam nahi chalta: ffmpeg ka lowpass
    sirf 12 dB/octave gira ta hai, isliye upar ka hissa katta hi nahi aur
    naap theek hi batati hai ki source saaf hai. Asli encode hi asli
    nuksaan karta hai.
    """
    mp3 = str(ghar / "ghatiya.mp3")
    out = str(ghar / "ghatiya.wav")
    r = subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", gaana,
         "-c:a", "libmp3lame", "-b:a", "48k", "-ar", "44100", mp3],
        capture_output=True,
    )
    if r.returncode != 0:
        pytest.skip("libmp3lame nahi hai - kam bitrate wala source nahi ban saka")
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", mp3, out],
        check=True, capture_output=True,
    )
    return out


@pytest.fixture(scope="session")
def chup_wala(ghar, gaana):
    """Shuru me 12s aur ant me 6s chuppi wala gaana."""
    p = str(ghar / "chuppi.wav")
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", gaana,
         "-af", "adelay=12000|12000,apad=pad_dur=6", p],
        check=True, capture_output=True,
    )
    return p


# ---------------------------------------------------------------- naapein

@pytest.fixture(scope="session")
def naap(gaana, filter_jaanch):
    """Aam gaane ki poori naap - session me ek baar."""
    return asyncio.run(analysis_profile.naapo(gaana))


@pytest.fixture(scope="session")
def naap_stereo(gaana_stereo, filter_jaanch):
    return asyncio.run(analysis_profile.naapo(gaana_stereo))


@pytest.fixture(scope="session")
def naap_baat(baat, filter_jaanch):
    return asyncio.run(analysis_profile.naapo(baat))


@pytest.fixture(scope="session")
def naap_ghatiya(ghatiya, filter_jaanch):
    return asyncio.run(analysis_profile.naapo(ghatiya))


@pytest.fixture
def faisla(naap):
    """Naap se nikle faisle. Har test ko apni copy milti hai, kyunki
    Profile par test likh bhi sakte hain (notes jodna waghairah)."""
    return analysis_profile.faisla(naap)


# ---------------------------------------------------------------- madad

@pytest.fixture
def chalao():
    """ffmpeg chalane wala chhota auzaar - filter laga kar file banao."""
    def _chalao(src: str, out: str, *, af: str | None = None,
                fc: str | None = None, extra: list[str] | None = None) -> bool:
        cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", src]
        if af:
            cmd += ["-af", af]
        if fc:
            cmd += ["-filter_complex", fc, "-map", "[out]"]
        cmd += (extra or []) + [out]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            print(r.stderr[-800:])
        return r.returncode == 0
    return _chalao


@pytest.fixture
def napo_file():
    """Bani hui file ko wapas naapo - 'chal gaya' se aage ki jaanch.

    Seedha naapne wala function lautate hain, usme asyncio.run lapet kar
    nahi - kyunki async test khud ek loop ke andar chalta hai aur wahan
    asyncio.run chalta hi nahi ("cannot be called from a running event
    loop"). Test ise await karta hai.
    """
    return analysis_profile.naapo
