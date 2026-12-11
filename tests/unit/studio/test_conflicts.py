# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Kaun kiske saath nahi chal sakta - conflicts.

Yahan ek asli keeda pakda gaya tha: samooh() aur jaancho() ek dusre se
asehmat the. samooh() transitive grouping kar raha tha, yani "a ka takrav
b se, b ka c se, to a-b-c sab ek saath nahi chal sakte" - jabki jaancho()
sirf jodi dekh kar a aur c ko saath chalne deta tha.

Nateeja: menu me dikhta tha ki crisp aur telephone saath nahi chal sakte,
par lagane par chal jate the. Ab samooh() sirf poore jude hue samooh
(clique) deta hai, aur dono ek hi baat kehte hain.
"""

from __future__ import annotations

import pytest

from beautifulaudio.errors import InvalidPreset
from beautifulaudio.studio import conflicts, rack


def test_takrane_wali_jodi_pakdi_jati_hai():
    with pytest.raises(InvalidPreset):
        conflicts.jaancho(["nightcore", "slowed"])


def test_na_takrane_wali_jodi_chal_jati_hai():
    conflicts.jaancho(["bass", "reverb"])


def test_khali_list_theek_hai():
    conflicts.jaancho([])


def test_chal_sakta_hai_jaancho_se_sehmat_hai():
    """Dono ek hi sach bolne chahiye - warna menu jhootha ho jata hai."""
    for e in rack.sab():
        for d in rack.sab():
            if e.naam == d.naam:
                continue
            chalega = conflicts.chal_sakta_hai(d.naam, [e.naam])
            try:
                conflicts.jaancho([e.naam, d.naam])
                jaancho_kehta = True
            except InvalidPreset:
                jaancho_kehta = False
            assert chalega == jaancho_kehta, f"{e.naam} + {d.naam} par asehmati"


def test_samooh_sirf_poore_jude_hue_dete_hain():
    """Yahi wo keeda tha.

    Har samooh me HAR jodi ka takrav hona chahiye - teen me se do ka nahi.
    """
    for s in conflicts.samooh():
        for a in s:
            for b in s:
                if a != b:
                    assert not conflicts.chal_sakta_hai(a, [b]), (
                        f"samooh me {a} aur {b} hain par wo saath chal sakte hain"
                    )


def test_kya_hatana_padega_sahi_naam_deta_hai():
    hatana = conflicts.kya_hatana_padega("slowed", ["nightcore", "bass"])
    assert "nightcore" in hatana
    assert "bass" not in hatana


def test_seedhe_takrav_dono_taraf_kaam_karte_hain():
    """Takrav ek taraf likha ho to dono taraf lagna chahiye - warna kram
    badalne se jaanch badal jati hai."""
    for e in rack.sab():
        for d in conflicts.seedhe_takrav(e.naam):
            assert e.naam in conflicts.seedhe_takrav(d), (
                f"{e.naam} -> {d} ek taraf hai, dusri taraf nahi"
            )
