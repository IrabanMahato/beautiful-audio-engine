# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""AI karaoke ki kataar - vocals/worker.

Demucs ek gaane par lagbhag 30-60 second aur poora CPU leta hai. Do gaane
ek saath alag karne par dono dheeme ho jate hain aur bot ka asli kaam
(gaana bajana) bhi atak jata hai. Isliye ek hi kataar hai.

Do baatein khaas jaanchi jaati hain:

  1. Ek hi gaane ki do maang ek hi kaam banni chahiye. Dobara banane se
     CPU dugna khayega aur nateeja wahi aayega.

  2. Kaam fail hone par "Future exception was never retrieved" nahi aana
     chahiye. Ye asli dikkat thi: galti Python ke log me stack trace ban
     kar girti thi aur kisi ko samajh nahi aata tha ki kahan se aayi.
"""

from __future__ import annotations

import asyncio

import pytest

from beautifulaudio.settings import DEFAULT
from beautifulaudio.vocals import neural, worker


def test_poore_engine_ke_liye_ek_hi_kataar():
    assert worker.kataar(DEFAULT) is worker.kataar(DEFAULT)


def test_haal_shuru_me_khali_hota_hai():
    k = worker.Kataar(DEFAULT)
    h = k.haal
    assert h.chal_raha is None
    assert h.kataar_me == 0
    assert h.poore_hue == 0


def test_ausat_samay_ka_shuruaati_andaza():
    """Pehla gaana alag hone se pehle bhi user ko kuch batana padta hai."""
    k = worker.Kataar(DEFAULT)
    assert k.haal.ausat_samay > 0.0
    assert k.kitna_intezar() == 0.0


async def test_ek_hi_gaane_ki_do_maang_ek_hi_kaam_banti_hai(monkeypatch, tmp_path):
    ginti = []

    async def nakli(source, *, config=None, model=neural.MODEL, timeout=600.0):
        ginti.append(source)
        await asyncio.sleep(0.05)
        return str(tmp_path / "jagah")

    monkeypatch.setattr(neural, "pehle_se_hai", lambda *a, **kw: None)
    monkeypatch.setattr(neural, "alag_karo", nakli)

    k = worker.Kataar(DEFAULT)
    a, b = await asyncio.gather(k.alag_karo("gaana1"), k.alag_karo("gaana1"))
    assert a == b
    assert len(ginti) == 1, "ek hi gaana do baar alag kiya gaya"
    assert k.haal.poore_hue == 1


async def test_pehle_se_bana_hua_dobara_nahi_banta(monkeypatch, tmp_path):
    monkeypatch.setattr(neural, "pehle_se_hai", lambda *a, **kw: str(tmp_path))

    async def mat_chalao(*a, **kw):
        raise AssertionError("pehle se bana hua hone par bhi Demucs chala")

    monkeypatch.setattr(neural, "alag_karo", mat_chalao)
    k = worker.Kataar(DEFAULT)
    assert await k.alag_karo("gaana1") == str(tmp_path)


async def test_kataar_bharne_par_saaf_galti(monkeypatch):
    """Chup-chaap intezar karwane se accha hai saaf kehna - user tab
    thodi der baad maangta hai, baar-baar command nahi maarta."""
    monkeypatch.setattr(neural, "pehle_se_hai", lambda *a, **kw: None)

    async def dher_tak(source, **kw):
        await asyncio.sleep(5.0)
        return "/jagah"

    monkeypatch.setattr(neural, "alag_karo", dher_tak)
    k = worker.Kataar(DEFAULT, max_kataar=2)
    kaam = [asyncio.create_task(k.alag_karo(f"g{i}")) for i in range(2)]
    await asyncio.sleep(0.05)
    with pytest.raises(worker.KataarBhari):
        await k.alag_karo("g99")
    for t in kaam:
        t.cancel()
    await asyncio.gather(*kaam, return_exceptions=True)


async def test_galti_intezar_karne_walon_tak_pahunchti_hai(monkeypatch):
    """Dono ko galti milni chahiye - aur Python ko shikayat nahi."""
    monkeypatch.setattr(neural, "pehle_se_hai", lambda *a, **kw: None)

    async def girta_hua(source, **kw):
        await asyncio.sleep(0.02)
        raise neural.DemucsNahiHai("test wali galti")

    monkeypatch.setattr(neural, "alag_karo", girta_hua)
    k = worker.Kataar(DEFAULT)
    nateeje = await asyncio.gather(
        k.alag_karo("g1"), k.alag_karo("g1"), return_exceptions=True
    )
    assert all(isinstance(n, neural.DemucsNahiHai) for n in nateeje)


async def test_galti_ke_baad_kataar_khali_ho_jati_hai(monkeypatch):
    """Warna ek fail hua gaana kataar me hamesha ke liye baith jata hai."""
    monkeypatch.setattr(neural, "pehle_se_hai", lambda *a, **kw: None)

    async def girta_hua(source, **kw):
        raise neural.DemucsNahiHai("test")

    monkeypatch.setattr(neural, "alag_karo", girta_hua)
    k = worker.Kataar(DEFAULT)
    with pytest.raises(neural.DemucsNahiHai):
        await k.alag_karo("g1")
    assert k.haal.kataar_me == 0
