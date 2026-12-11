# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Chalti yaad - memory/ram.

Jab gaana baj raha hota hai, uski naap baar-baar chahiye hoti hai (chain
banane, report dikhane, agle gaane se awaaz milane ke liye). Har baar
MongoDB se poochhna bekaar hai - wo ek network ka chakkar hai, aur jawab
badalta nahi.

Had rakhna zaruri hai: bina had ke ye dheere-dheere badhti rehti hai aur
ek din bot ki RAM kha jati hai.
"""

from __future__ import annotations

from beautifulaudio.memory.ram import HAD, RamYaad

from tests.madad import naap_banao


async def test_rakho_aur_lo():
    y = RamYaad()
    m = naap_banao()
    await y.rakho("k1", m)
    assert await y.lo("k1") == m


async def test_jo_nahi_hai_uspar_none():
    y = RamYaad()
    assert await y.lo("nahi-hai") is None


async def test_hatao_kaam_karta_hai():
    y = RamYaad()
    await y.rakho("k1", naap_banao())
    assert await y.hatao("k1")
    assert await y.lo("k1") is None
    assert not await y.hatao("k1")


async def test_ginti_sahi_rehti_hai():
    y = RamYaad()
    for i in range(5):
        await y.rakho(f"k{i}", naap_banao())
    assert await y.ginti() == 5


async def test_had_se_zyada_nahi_badhti():
    """Bina had ke ye ek din bot ki RAM kha jati hai."""
    y = RamYaad(had=10)
    for i in range(50):
        await y.rakho(f"k{i}", naap_banao())
    assert await y.ginti() <= 10


async def test_purani_pehle_nikalti_hai():
    """LRU - jo sabse der se nahi maangi gayi, wahi pehle jati hai."""
    y = RamYaad(had=3)
    for i in range(3):
        await y.rakho(f"k{i}", naap_banao())
    await y.lo("k0")                      # k0 ko chhua - ab wo naya hai
    await y.rakho("k3", naap_banao())     # jagah banani padegi
    assert await y.lo("k0") is not None
    assert await y.lo("k1") is None


async def test_hit_rate_ginti_karta_hai():
    y = RamYaad()
    await y.rakho("k1", naap_banao())
    await y.lo("k1")
    await y.lo("nahi-hai")
    assert 0.0 < y.hit_rate < 1.0


async def test_khali_karo_sab_hata_deta_hai():
    y = RamYaad()
    await y.rakho("k1", naap_banao())
    y.khali_karo()
    assert await y.ginti() == 0


def test_default_had_samajh_me_aane_wali_hai():
    """Ek naap lagbhag 535 byte ki hai - 400 naap matlab lagbhag 200 KB.
    Itna rakhna bot ke liye kuch nahi hai."""
    assert 100 <= HAD <= 2000
