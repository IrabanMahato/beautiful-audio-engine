# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Har effect filter banata hai ya nahi - aur banata hai to theek banata hai.

Ye jaanch sirf string dekhti hai, ffmpeg nahi chalati (wo integration me
hai). Phir bhi do asli keede yahin pakde ja sakte hain:

  1. asetrate ke saath atempo laga dena. Dono ek dusre ko kaat dete hain
     aur gaane ki lambai bilkul wahi rehti hai - yani Nightcore kuch karta
     hi nahi. ffmpeg exit code 0 deta hai, isliye ye chupa rehta hai.

  2. asendcmd ka adhoora target. Target poora 'filter@label' hona chahiye;
     bare label par ffmpeg chup-chaap kuch nahi karta.
"""

from __future__ import annotations

from beautifulaudio.settings import DEFAULT
from beautifulaudio.studio import rack


def test_har_effect_kuch_to_banata_hai(naap):
    for e in rack.sab():
        f = e.banao(naap, DEFAULT, 1.0)
        assert f, f"{e.naam} ne khali filter diya"


def test_speed_wale_effect_me_atempo_nahi_hota(naap):
    """Yahi wo keeda tha - atempo asetrate ko kaat deta tha.

    asetrate se sur AUR raftaar dono badalte hain; atempo raftaar wapas
    theek kar deta hai - yani gaane ki lambai nahi badalti aur nightcore
    sirf naam ka reh jata hai.
    """
    for naam in ("nightcore", "slowed", "vaporwave"):
        f = rack.lo(naam).banao(naap, DEFAULT, 1.0)
        assert "asetrate" in f, f"{naam} me asetrate hona chahiye"
        assert "atempo" not in f, f"{naam} me atempo hai - speed wapas ho jayegi"


def test_asendcmd_ka_target_poora_hota_hai(naap):
    """Bare label par ffmpeg chup-chaap kuch nahi karta.

    DJ Special ke sweep isi wajah se kabhi chale hi nahi the.
    """
    f = rack.lo("dj_special").banao(naap, DEFAULT, 1.0)
    if "asendcmd" not in f:
        return
    for hissa in f.split("asendcmd=")[1:]:
        # command aisi dikhti hai: 0.0 filter@label frequency 200
        for cmd in hissa.split("'")[1].split(";") if "'" in hissa else []:
            tukde = cmd.split()
            if len(tukde) >= 2:
                assert "@" in tukde[1], f"adhoora target: {cmd}"


def test_asendcmd_semicolon_se_judta_hai(naap):
    """Command ';' se judti hain, '|' se nahi - aur filter_complex ke
    andar use bachana padta hai."""
    f = rack.lo("dj_special").banao(naap, DEFAULT, 1.0)
    if "asendcmd" in f:
        assert "|" not in f.split("asendcmd=")[1].split(",")[0]


def test_asendcmd_apne_filter_se_pehle_aata_hai(naap):
    """Baad me rakhne par wo kisi ko command nahi bhejta."""
    f = rack.lo("dj_special").banao(naap, DEFAULT, 1.0)
    if "asendcmd" in f and "@" in f:
        pehla_at = f.index("@")
        assert f.index("asendcmd") < pehla_at or "asendcmd" in f[:pehla_at]


def test_taakat_shunya_par_bhi_filter_toota_nahi(naap):
    for e in rack.sab():
        f = e.banao(naap, DEFAULT, 0.0)
        assert f is None or isinstance(f, str)


def test_koi_effect_bhaari_nishaan_ke_saath_nahi_hai():
    """Naap kar dekha tha: 30 second ke gaane par sabse bhaari effect
    (lofi) 0.55 second leta hai, sabse halka 0.19. Yani koi bhi bhaari
    nahi hai, aur kisi par wo nishaan lagana jhooth hota.

    Agar kabhi sach me bhaari effect jude (rubberband se pitch shift,
    convolution reverb), to ye jaanch badalni hogi - aur tab wo badalni
    chahiye bhi, soch kar.
    """
    assert [e.naam for e in rack.sab() if e.bhari] == []
