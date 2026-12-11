# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Saari naapein ek saath, aur unse nikle faisle - profile.

Do kaam yahan hote hain aur dono jaanbujh kar alag hain:

  naapo()  - gaane ki apni cheez. Ek baar hoti hai, hamesha ke liye.
  faisla() - hamari cheez. Har baar nikalti hai, kyunki setting badal
             sakti hai bina gaane ke badle.

Dono alag hone ka faida: kal chain badlegi to naap dobara nahi karni
padegi.
"""

from __future__ import annotations

import shutil

import pytest

from beautifulaudio.analysis import content, profile, quality

ffmpeg_hai = shutil.which("ffmpeg") is not None
pytestmark = pytest.mark.skipif(not ffmpeg_hai, reason="ffmpeg nahi mila")


async def test_naap_me_sab_kuch_aata_hai(naap, gaana_sach):
    assert abs(naap.duration - gaana_sach["seconds"]) < 0.3
    assert naap.sample_rate == 48000
    assert naap.channels == 2
    assert naap.loudness.integrated < 0.0
    assert naap.dynamics.crest_db > 0.0
    assert naap.spectrum.bandwidth_hz > 0.0
    assert naap.bpm is not None
    assert naap.content is not None


async def test_saari_naapein_saath_chalti_hain(gaana, monkeypatch):
    """Alag-alag chalane par aath ffmpeg baari-baari chalte aur kul waqt
    teen guna ho jata. Saath chalane par sabse dheemi jitna hi lagta hai.

    JAANCH KA TARIKA - AUR WO PEHLE GALAT THA:

    Pehle ye ghadi se naapta tha: ek-ek naap ka waqt jod kar poori naap se
    tulna. Wo galat tarika tha. Jis machine par kuch aur bhi chal raha ho,
    wahan waqt badal jata hai aur test bina kisi asli galti ke fail ho jata
    hai - CI par yahi sabse zyada pareshan karta hai.

    Ab seedha wahi dekhte hain jo dawa hai: ek hi waqt par kitni naap chal
    rahi thi. Har naap ko ek lapet me daal kar ginte hain ki andar kitni
    ek saath thin. Ye ghadi par nirbhar nahi hai.
    """
    import asyncio as _asyncio

    from beautifulaudio.analysis import (
        content as c, dynamics as d, key as k, loudness as l,
        silence as si, spectrum as sp, stereo as st, tempo as te,
    )

    abhi = 0
    sabse_zyada = 0

    def lapet(mod, naam):
        asli = getattr(mod, naam)

        async def naya(*a, **kw):
            nonlocal abhi, sabse_zyada
            abhi += 1
            sabse_zyada = max(sabse_zyada, abhi)
            try:
                # Ek chhota sa thahrav, taki sab ek dusre ko dekh saken -
                # warna tez wali naap dusri ke shuru hone se pehle hi
                # khatam ho jati hai aur ginti kam dikhti hai.
                await _asyncio.sleep(0.05)
                return await asli(*a, **kw)
            finally:
                abhi -= 1

        monkeypatch.setattr(mod, naam, naya)

    for mod, naam in ((l, "poora_naap"), (d, "naapo"), (sp, "naapo"),
                      (st, "naapo"), (c, "naapo"), (si, "naapo"),
                      (te, "naapo"), (k, "naapo")):
        lapet(mod, naam)

    m = await profile.naapo(gaana)
    assert m.loudness.integrated < 0.0          # nateeja phir bhi sahi aaya

    assert sabse_zyada >= 6, (
        f"ek waqt me sirf {sabse_zyada} naap chal rahi thi - saath nahi "
        f"chal rahi, baari-baari chal rahi hain"
    )


async def test_bina_tempo_aur_key_ke_naap_tez_hoti_hai(gaana):
    m = await profile.naapo(gaana, with_tempo=False, with_key=False)
    assert m.bpm is None
    assert m.key is None
    assert m.loudness.integrated < 0.0      # baki sab phir bhi aana chahiye


async def test_faisla_wajah_ke_saath_aata_hai(naap):
    """Har faisle ke saath ek chhoti si wajah - yahi report me jati hai,
    aur jab kuch ajeeb lage to wahin se pata chalta hai ki kyun."""
    p = profile.faisla(naap)
    assert p.notes, "ek bhi wajah nahi likhi gayi"
    assert any("darja" in n for n in p.notes)


async def test_dheeme_gaane_ko_uthane_ka_faisla(naap):
    p = profile.faisla(naap)
    assert p.gain_db > 5.0, "test gaana -34 LUFS par hai, uthana chahiye"


async def test_kamzor_source_par_chamkane_wale_band(naap_ghatiya):
    p = profile.faisla(naap_ghatiya)
    assert p.quality < quality.SAMBHAL_KE
    assert not p.allow_exciter
    assert not p.allow_wide
    assert p.needs_denoise
    assert p.air_db == 0.0
    assert p.compress_guna < 1.0


async def test_baat_par_sub_aur_widening_band(naap_baat):
    p = profile.faisla(naap_baat)
    assert naap_baat.content == content.SPEECH
    assert p.kick_db == 0.0, "baat me sub ka koi kaam nahi"
    assert not p.allow_wide
    assert p.deess_db <= -2.5, "bolte waqt 'sa' zyada chubhta hai"


async def test_faisla_naap_ko_nahi_badalta(naap):
    """Naap gaane ki cheez hai - faisla lene se wo badalni nahi chahiye."""
    pehle = naap.to_dict()
    profile.faisla(naap)
    assert naap.to_dict() == pehle


async def test_ek_naap_se_do_faisle_alag_alag_hote_hain(naap):
    """Dono ki notes alag honi chahiye - warna ek ki wajah dusre me dikhti."""
    a = profile.faisla(naap)
    b = profile.faisla(naap)
    a.notes.append("test")
    assert "test" not in b.notes
