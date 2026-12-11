# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Filter ki maala banane wala - Graph.

Chhota hissa hai par poori chain isi par khadi hai. Ek comma idhar-udhar
aur ffmpeg poora graph thukra deta hai, aur uski galti padhkar samajh nahi
aata ki kahan se tooti.
"""

from __future__ import annotations

import pytest

from beautifulaudio.errors import FilterMissing
from beautifulaudio.ffmpeg.graph import Graph, chahiye, hai_kya, q, yaad_rakho


def test_khali_maala_khali_rehti_hai():
    g = Graph()
    assert len(g) == 0
    # Khali maala par "anull" aata hai, khali string nahi - kyunki ffmpeg
    # ko filter ki jagah khali string dena galti hai, aur anull ka matlab
    # hai "kuch mat karo, awaaz aage bhej do".
    assert g.build() == "anull"
    assert not g


def test_none_aur_khali_filter_apne_aap_gir_jate_hain():
    """Yahi bartav poore code se if hata deta hai.

    chain/ me har jagah 'agar ye chahiye to jodo' likha hai - bina iske
    har add() se pehle ek if lagta.
    """
    g = Graph()
    g.add(None)
    g.add("")
    assert len(g) == 0
    g.add("volume=2dB")
    assert len(g) == 1


def test_comma_se_judte_hain():
    g = Graph()
    g.add("highpass=f=28")
    g.add("volume=3dB")
    assert g.build() == "highpass=f=28,volume=3dB"


def test_wajah_saath_chalti_hai():
    g = Graph()
    g.add("volume=3dB", why="dheema tha")
    g.add("lowpass=f=15500")          # bina wajah
    assert g.notes == ["dheema tha"]


def test_eq_banata_hai():
    g = Graph()
    g.eq(3500.0, -1.8, width_q=1.6, why="chubhan")
    s = g.build()
    assert "equalizer=" in s and "f=3500" in s and "g=-1.80" in s


def test_shunya_gain_wali_eq_nahi_lagti():
    """Zero gain wali EQ bekaar nahi, nuksaandeh hai - har filter apna
    thoda phase ghumata hai, aur bina kaam ke phase ghumana galat hai."""
    g = Graph()
    g.eq(3500.0, 0.0)
    assert len(g) == 0


def test_volume_shunya_par_kuch_nahi_karta():
    g = Graph()
    g.volume(0.0)
    assert len(g) == 0
    g.volume(2.5)
    assert "volume=2.50dB" in g.build()


def test_q_khatarnak_akshar_bachata_hai():
    """aecho=0.8:0.9:1000:0.3 jaisi keemat bina bachaye graph tod deti hai."""
    bacha = q("0.8:0.9:1000,0.3")
    assert ":" not in bacha.replace("\\:", "")
    assert "," not in bacha.replace("\\,", "")


def test_extend_list_jodta_hai():
    g = Graph()
    g.extend(["volume=1dB", None, "", "highpass=f=20"])
    assert len(g) == 2
    g.extend(None)
    assert len(g) == 2


def test_jo_filter_nahi_hai_uspar_saaf_galti():
    """Filter na ho to engine ko peechhe hatna aata hai - par jab koi
    zaruri maang le, to galti saaf aani chahiye."""
    yaad_rakho("koi_nahi_wala_filter", False)
    assert hai_kya("koi_nahi_wala_filter") is False
    with pytest.raises(FilterMissing):
        chahiye("koi_nahi_wala_filter")


def test_jiske_bare_me_pata_nahi_uspar_rukte_nahi():
    """Jaanch se pehle ya anjaan filter par rokna galat hoga - engine ko
    shuruaat me rokna nahi chahiye. ffmpeg khud saaf galti de dega."""
    assert hai_kya("aisa_koi_filter_nahi") is None
    chahiye("aisa_koi_filter_nahi")      # galti nahi aani chahiye
