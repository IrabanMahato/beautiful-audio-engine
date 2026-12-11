# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Bane banaye preset - presets.

Preset me taakat soch kar rakhi hai. Sab effect poore par lagane se wo ek
dusre ko kha jate hain - jaise bass poora aur 8D poora saath me: bass
ghoomta hua sunai deta hai aur dono bekaar lagte hain.
"""

from __future__ import annotations

import pytest

from beautifulaudio.errors import InvalidPreset
from beautifulaudio.studio import presets, rack


def test_saat_preset_hain():
    assert len(presets.sab_preset()) >= 7


def test_har_preset_ke_effect_sach_me_maujood_hain():
    for p in presets.sab_preset():
        for e in p.effects:
            assert rack.hai_kya(e), f"preset {p.naam} me {e} nahi hai"


def test_koi_preset_apne_hi_andar_takrav_nahi_rakhta():
    """Preset banate waqt hi pakad lena chahiye - chalane par nahi."""
    for p in presets.sab_preset():
        p.jaancho()


def test_naam_se_preset_milta_hai():
    p = presets.lo_preset("party")
    assert p.effects
    assert p.dikhao


def test_jo_preset_nahi_hai_uspar_saaf_galti():
    with pytest.raises(InvalidPreset):
        presets.lo_preset("aisa-koi-preset-nahi")


def test_dict_me_jakar_wapas_aata_hai():
    p = presets.lo_preset("party")
    wapas = presets.Preset.from_dict(p.to_dict())
    assert wapas.naam == p.naam
    assert wapas.effects == p.effects
    assert wapas.taakat == p.taakat


def test_apna_preset_bana_sakte_hain():
    p = presets.apna_banao("mera", ["bass", "reverb"], taakat={"bass": 0.8})
    assert p.effects == ["bass", "reverb"]
    p.jaancho()


def test_galat_apna_preset_banate_waqt_hi_rukta_hai():
    with pytest.raises(InvalidPreset):
        presets.apna_banao("bura", ["nightcore", "slowed"])


def test_taakat_poori_nahi_rakhi_gayi_hai():
    """Do bhaari effect saath me poore par lagane se dono bekaar lagte hain."""
    for p in presets.sab_preset():
        if len(p.effects) >= 2 and p.taakat:
            assert any(v < 1.0 for v in p.taakat.values()), (
                f"preset {p.naam} me sab kuch poore par hai"
            )


def test_har_preset_bana_sakta_hai(naap):
    for p in presets.sab_preset():
        filters, _notes = rack.banao(p.effects, naap, taakat=p.taakat)
        assert filters, f"preset {p.naam} se koi filter nahi bana"
