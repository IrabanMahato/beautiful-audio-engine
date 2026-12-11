# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Effect rack - studio/rack.

Rack ka faida yahi hai ki naya effect jodna ek function likhne jitna kaam
hai - @register laga do, aur list dikhana, naam se dhoondhna, takrav
jaanchna sab apne aap chalta hai.

Kram ka dhyan rack rakhta hai, user nahi. User chahe jis kram me effect
maange, chain me wahi kram lagta hai jo awaaz ke liye theek hai - speed
badalna hamesha pehle, reverb hamesha baad me.
"""

from __future__ import annotations

import pytest

from beautifulaudio.errors import InvalidPreset
from beautifulaudio.studio import rack


def test_sabhi_effect_register_hue_hain():
    sab = rack.sab()
    assert len(sab) >= 17, f"sirf {len(sab)} effect mile"


def test_har_effect_ka_poora_parichay_hai():
    """Naam, dikhane wala naam, emoji aur ek line - chaaron chahiye, kyunki
    menu usi se banta hai."""
    for e in rack.sab():
        assert e.naam and e.naam.islower()
        assert e.dikhao
        assert e.emoji
        assert e.kya_karta_hai
        assert callable(e.banao)


def test_naam_se_dhoondh_lete_hain():
    e = rack.lo("bass")
    assert e.naam == "bass"
    assert rack.hai_kya("bass")
    assert not rack.hai_kya("aisa-koi-effect-nahi")


def test_jo_effect_nahi_hai_uspar_saaf_galti():
    with pytest.raises(InvalidPreset):
        rack.lo("aisa-koi-effect-nahi")


def test_kram_apne_aap_theek_hota_hai(naap):
    """User ulte kram me maange to bhi chain me kram theek hona chahiye."""
    seedha, _ = rack.banao(["bass", "reverb"], naap)
    ulta, _ = rack.banao(["reverb", "bass"], naap)
    assert seedha == ulta


def test_speed_wale_effect_pehle_aate_hain(naap):
    """Speed badalne ke baad sab kuch us nayi speed par chalna chahiye."""
    n = rack.lo("nightcore")
    r = rack.lo("reverb")
    assert n.kram < r.kram


def test_do_effect_ek_saath_lagte_hain(naap):
    filters, notes = rack.banao(["bass", "reverb"], naap)
    assert len(filters) == 2
    assert len(notes) == 2


def test_taakat_filter_ko_badalti_hai(naap):
    aadha, _ = rack.banao(["bass"], naap, taakat={"bass": 0.5})
    poora, _ = rack.banao(["bass"], naap, taakat={"bass": 1.0})
    assert aadha != poora


def test_takrane_wale_effect_saath_nahi_lagte(naap):
    with pytest.raises(InvalidPreset):
        rack.banao(["nightcore", "slowed"], naap)


def test_soochi_insaan_ke_padhne_layak_hai():
    s = rack.soochi()
    assert "Bass" in s
    assert "\n" in s
