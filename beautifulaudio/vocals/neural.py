# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Demucs se asli karaoke - AI awaaz ko sach me alag karta hai.

quick.py ka tarika stereo ki ek chaal par tika hai, aur isliye uski
seemayein hain. Demucs alag cheez hai: wo gaana SUNTA hai aur pehchanta
hai ki kaun si awaaz gayak ki hai, kaun si drum ki, kaun si bass ki.

Nateeja zameen-aasman ka farak hai. Gayak sach me hat jata hai, aur
saaz bache rehte hain - bass, kick, sab.

KEEMAT:
  - torch chahiye, aur uske saath lagbhag 2 GB ka installation
  - model lagbhag 300 MB ka, ek baar utarta hai
  - ek gaana alag karne me 8 core par 30-60 second
  - RAM lagbhag 2-4 GB

Isliye:
  1. ek baar me ek hi gaana (worker.py kataar sambhalta hai)
  2. saare core nahi - aadhe. Baaki bot ke liye bache rehne chahiye,
     warna bajta hua gaana atakne lagega.
  3. nateeja disk par jama - wahi gaana dobara aaye to turant

DHYAN: ye file is machine par jaanchi nahi ja saki, kyunki yahan torch
nahi hai aur install band hai. Code sambhal kar likha gaya hai, par
pehli asli jaanch VPS par hogi.
"""

from __future__ import annotations

import asyncio
import hashlib
import os
import shutil

from ..errors import BeautifulAudioError
from ..settings import DEFAULT, Config

# Demucs ke model. htdemucs sabse achcha nateeja deta hai aur chaar hisse
# deta hai: vocals, drums, bass, other.
MODEL = "htdemucs"
HISSE = ("vocals", "drums", "bass", "other")


class DemucsNahiHai(BeautifulAudioError):
    """Demucs install hi nahi hai.

    Ye koi gadbad nahi hai - engine bina iske bhi chalta hai, bas AI
    karaoke nahi milta. Isliye ise alag galti banaya hai, taki bulane
    wala ise chupchap sambhal sake aur tez tarike par gir jaye.
    """


def hai_kya() -> bool:
    """Demucs maujood hai?"""
    return shutil.which("demucs") is not None


async def install_ki_salah() -> str:
    return (
        "AI karaoke ke liye Demucs chahiye:\n"
        "    venv/bin/pip install 'beautifulaudio[separation]'\n"
        "Pehli baar chalane par lagbhag 300 MB ka model utrega."
    )


def _chaabi(source: str, model: str) -> str:
    """Ek gaane ki pehchan - nateeja jama karne ke liye.

    URL par bharosa nahi kar sakte, kyunki YouTube ka link har baar badal
    jata hai. Isliye jo bhi pehchan mile usi ka hash - aur bulane wala
    video id de to sabse achcha.
    """
    return hashlib.sha256(f"{model}:{source}".encode()).hexdigest()[:20]


def jama_jagah(source: str, config: Config = DEFAULT, model: str = MODEL) -> str:
    """Is gaane ke alag kiye hue hisse kahan rakhe jate hain."""
    return os.path.join(config.work_dir, "stems", _chaabi(source, model))


def pehle_se_hai(source: str, config: Config = DEFAULT, model: str = MODEL) -> str | None:
    """Pehle se alag kiya hua hai? To seedha rasta lauta do.

    Yahi wo cheez hai jo Demucs ko istemal layak banati hai. Pehli baar
    30-60 second lagte hain, uske baad har baar turant.
    """
    jagah = jama_jagah(source, config, model)
    sab_hain = all(
        os.path.exists(os.path.join(jagah, f"{h}.wav")) for h in HISSE
    )
    return jagah if sab_hain else None


async def alag_karo(
    source: str,
    *,
    config: Config = DEFAULT,
    model: str = MODEL,
    timeout: float = 600.0,
) -> str:
    """Gaane ko chaar hisso me baanto. Jahan rakhe gaye wo raasta lauta do.

    Pehle se kiya hua ho to turant lauta deta hai.
    """
    if not hai_kya():
        raise DemucsNahiHai(await install_ki_salah())

    purana = pehle_se_hai(source, config, model)
    if purana:
        return purana

    jagah = jama_jagah(source, config, model)
    kachcha = jagah + ".tmp"
    os.makedirs(kachcha, exist_ok=True)

    # --- demucs chalao ---
    # -j ke bajay OMP_NUM_THREADS - demucs ke -j ka matlab alag hai
    # (kitne gaane saath me), aur hume core ki seema chahiye.
    env = dict(os.environ)
    env["OMP_NUM_THREADS"] = str(config.karaoke.threads)
    env["MKL_NUM_THREADS"] = str(config.karaoke.threads)

    args = [
        "demucs",
        "-n", model,
        "--out", kachcha,
        "--filename", "{stem}.{ext}",
        "-d", "cpu",
        source,
    ]

    proc = await asyncio.create_subprocess_exec(
        *args,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        env=env,
    )
    try:
        _out, err = await asyncio.wait_for(proc.communicate(), timeout=timeout)
    except asyncio.TimeoutError:
        proc.kill()
        try:
            await proc.wait()
        except Exception:
            pass
        shutil.rmtree(kachcha, ignore_errors=True)
        raise BeautifulAudioError(
            f"demucs {timeout:.0f}s me poora nahi hua - gaana bahut lamba ho sakta hai"
        ) from None

    if proc.returncode != 0:
        tail = "\n".join(err.decode("utf-8", "replace").strip().splitlines()[-5:])
        shutil.rmtree(kachcha, ignore_errors=True)
        raise BeautifulAudioError(f"demucs ruk gaya:\n{tail}")

    # Demucs model ke naam ka ek folder banata hai, uske andar hisse.
    # Use dhoondh kar seedha apni jagah par le aate hain.
    mila = None
    for root, _dirs, files in os.walk(kachcha):
        if any(f.startswith("vocals.") for f in files):
            mila = root
            break
    if not mila:
        shutil.rmtree(kachcha, ignore_errors=True)
        raise BeautifulAudioError("demucs chala par hisse mile nahi")

    # Pehle temp me, phir ek saath move - taki aadha-adhura nateeja
    # kabhi "taiyar" na dikhe. Agar beech me kuch ruk jaye to agli baar
    # dobara banega, aadha nahi uthega.
    os.makedirs(os.path.dirname(jagah) or ".", exist_ok=True)
    shutil.rmtree(jagah, ignore_errors=True)
    shutil.move(mila, jagah)
    shutil.rmtree(kachcha, ignore_errors=True)

    return jagah


def hissa_ka_rasta(jagah: str, hissa: str) -> str:
    """Ek hisse ki file - 'vocals', 'drums', 'bass', ya 'other'."""
    if hissa not in HISSE:
        raise BeautifulAudioError(f"'{hissa}' naam ka koi hissa nahi hai. Hain: {HISSE}")
    rasta = os.path.join(jagah, f"{hissa}.wav")
    if not os.path.exists(rasta):
        raise BeautifulAudioError(f"{hissa} ki file nahi mili: {rasta}")
    return rasta
