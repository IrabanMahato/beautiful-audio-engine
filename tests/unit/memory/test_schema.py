# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Naap ka version - memory/schema.

Ye chhoti si file ek badi samasya hal karti hai: jab engine ka naapne ka
tarika badlega, to MongoDB me padi laakhon purani naapon ka kya hoga?

Pehla jawab jo mann me aata hai - "har mahine sab mita do" - bahut mehnga
hai: jis thahrav ko hatane ke liye cache banaya tha, wahi mahine me ek
baar laut aata hai, har group me, har gaane par.

Sahi jawab version hai. Tarika badle to version badha do; phir sirf
purane version wali naapein dobara nap-ti hain.
"""

from __future__ import annotations

from beautifulaudio.memory import schema
from beautifulaudio.version import MEASUREMENT_SCHEMA

from tests.madad import naap_banao


def test_taza_naap_taza_hai():
    assert schema.taza_hai(naap_banao(schema=MEASUREMENT_SCHEMA))


def test_purani_naap_purani_hai():
    assert not schema.taza_hai(naap_banao(schema=MEASUREMENT_SCHEMA - 1))


def test_khali_naap_taza_nahi_hai():
    assert not schema.taza_hai(None)


def test_aage_ke_version_wali_naap_bhi_chalti_hai():
    """Purana bot nayi naap dekh le to use thukrana nahi chahiye - wo naap
    zyada jaanti hai, kam nahi."""
    assert schema.taza_hai(naap_banao(schema=MEASUREMENT_SCHEMA + 1))


def test_purani_kyun_hai_iski_wajah_milti_hai():
    w = schema.kyun_purani(naap_banao(schema=0))
    assert "version 0" in w
    assert str(MEASUREMENT_SCHEMA) in w


def test_taza_naap_ki_koi_wajah_nahi():
    assert schema.kyun_purani(naap_banao()) == ""


def test_itihaas_me_sab_version_hain():
    s = schema.itihaas()
    for n in range(1, MEASUREMENT_SCHEMA + 1):
        assert f"v{n}" in s
