# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Do parat wali yaad - memory/dono.

Niche asli ghar (MongoDB ya file), upar chalti yaad (RAM).

Gaane ke dauraan naap baar-baar chahiye hoti hai, aur har baar MongoDB
jana bekaar hai. Gaana khatam hone par chhodo() se wo RAM se nikal jati
hai, par MongoDB me padi rehti hai - yani dubara wahi gaana aane par naap
wahin se wapas aa jati hai.
"""

from __future__ import annotations

from beautifulaudio.memory.disk import DiskYaad
from beautifulaudio.memory.dono import DoParat, banao
from beautifulaudio.settings import DEFAULT

from tests.madad import naap_banao


def do_parat(tmp_path) -> DoParat:
    return DoParat(DiskYaad(str(tmp_path)))


async def test_rakhne_par_dono_jagah_jati_hai(tmp_path):
    y = do_parat(tmp_path)
    await y.rakho("k1", naap_banao())
    assert await y.ram.lo("k1") is not None
    assert await y.ghar.lo("k1") is not None


async def test_ram_se_pehle_jawab_aata_hai(tmp_path):
    y = do_parat(tmp_path)
    await y.rakho("k1", naap_banao())
    await y.ghar.hatao("k1")              # sirf ghar se hata
    assert await y.lo("k1") is not None   # RAM se phir bhi milna chahiye


async def test_ghar_se_mili_naap_ram_me_rakh_li_jati_hai(tmp_path):
    """Is gaane ke dauraan phir poochha jayega - isliye upar rakh lete hain."""
    ghar = DiskYaad(str(tmp_path))
    await ghar.rakho("k1", naap_banao())
    y = DoParat(ghar)
    assert await y.ram.lo("k1") is None
    await y.lo("k1")
    assert await y.ram.lo("k1") is not None


async def test_chhodo_sirf_ram_se_nikalta_hai(tmp_path):
    """Ye bhoolna nahi hai - agli baar wahi gaana aaye to naap wahin se
    wapas aa jati hai."""
    y = do_parat(tmp_path)
    await y.rakho("k1", naap_banao())
    y.chhodo("k1")
    assert await y.ram.lo("k1") is None
    assert await y.ghar.lo("k1") is not None
    assert await y.lo("k1") is not None


async def test_hatao_dono_jagah_se_hatata_hai(tmp_path):
    y = do_parat(tmp_path)
    await y.rakho("k1", naap_banao())
    assert await y.hatao("k1")
    assert await y.ram.lo("k1") is None
    assert await y.ghar.lo("k1") is None


async def test_ginti_ghar_ki_hoti_hai(tmp_path):
    """Asli ginti ghar me hai - RAM me to sirf chalte gaane hote hain."""
    y = do_parat(tmp_path)
    for i in range(3):
        await y.rakho(f"k{i}", naap_banao())
    y.chhodo("k0")
    assert await y.ginti() == 3


def test_uri_na_mile_to_file_par_girta_hai(tmp_path):
    """URI bulane wale se aata hai. Na mile to engine rukta nahi - naap
    file me jama hoti rehti hai."""
    from dataclasses import replace

    cfg = replace(DEFAULT, work_dir=str(tmp_path))
    y = banao(cfg, mongo_uri=None)
    assert isinstance(y.ghar, DiskYaad)


def test_repr_me_dono_parat_dikhti_hain(tmp_path):
    y = do_parat(tmp_path)
    s = repr(y)
    assert "ram" in s and "ghar" in s
