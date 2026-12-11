# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Bajte gaane ke beech badalne wale effect - live.

Kuch cheezein gaana band kiye bina badali ja sakti hain, kuch nahi.
Volume badalna ja sakta hai (ek number hai), par Nightcore nahi (wo poora
graph badal deta hai, aur graph badalne ka matlab stream dobara shuru
karna).

Ye farak saaf hona chahiye - warna user ko lagta hai ki command chali aur
awaaz me kuch nahi badla.
"""

from __future__ import annotations

from beautifulaudio.studio import live


def test_jo_live_badal_sakte_hain_wo_pehchane_gaye_hain():
    assert live.jeevit_hai("bass")


def test_jo_nahi_badal_sakte_unki_wajah_milti_hai():
    """Chup-chaap mana karna bura hai - wajah chahiye, taki bot user ko
    bata sake ki gaana dobara shuru karna padega."""
    for naam in ("nightcore", "slowed", "vaporwave"):
        if not live.jeevit_hai(naam):
            assert live.kyun_nahi(naam)


def test_command_ka_target_poora_hota_hai():
    """asendcmd me bare label par ffmpeg chup-chaap kuch nahi karta -
    'filter@label' poora chahiye."""
    slot = live.slot_banao("bass")
    cmd = live.command(slot, 4.0)
    assert "@" in cmd


def test_graph_ka_hissa_label_ke_saath_aata_hai():
    hissa = live.graph_hissa("bass")
    assert "@" in hissa
