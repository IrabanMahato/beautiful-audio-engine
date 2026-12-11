# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Sur ka mel - mix/harmonic.

Camelot pahiya kisi ne banaya nahi - ye paanchwe swar ka chakkar (circle
of fifths) hai, jo sangeet me do hazaar saal se wahi hai. Camelot usi ko
ginne me aasan number de deta hai.

Ek baat yahan khaas hai: do sur jo pitch me paas lagte hain, pahiye par
door ho sakte hain. G# minor (1A) aur A minor (8A) me sirf ek swar ka
farak lagta hai, par pahiye par wo paanch kadam door hain - aur saath
bajane par takrate hain. Yahi wo galti hai jo log pitch dekh kar karte
hain, aur Camelot usse bachata hai.
"""

from __future__ import annotations

from beautifulaudio.mix import harmonic


def test_camelot_naam_se_number_deta_hai():
    assert harmonic.camelot("A minor") == "8A"
    assert harmonic.camelot("C major") == "8B"
    assert harmonic.camelot("E minor") == "9A"


def test_anjaan_naam_par_none():
    assert harmonic.camelot("Z weird") is None
    assert harmonic.camelot(None) is None


def test_flat_aur_sharp_dono_naam_chalte_hain():
    assert harmonic.camelot("Db minor") == harmonic.camelot("C# minor")
    assert harmonic.camelot("Bb major") == harmonic.camelot("A# major")


def test_wahi_sur_sabse_surakshit():
    assert harmonic.mel("A minor", "A minor") == harmonic.BILKUL


def test_relative_major_minor_jodidar_hain():
    """8A aur 8B ek hi parivaar ke hain - unme swar wahi hote hain, bas
    ghar alag hota hai."""
    assert harmonic.mel("A minor", "C major") == harmonic.JODIDAR


def test_pahiye_par_ek_kadam_acha_hai():
    assert harmonic.mel("A minor", "E minor") == harmonic.PAAS
    assert harmonic.mel("A minor", "D minor") == harmonic.PAAS


def test_pahiya_barah_ke_baad_ek_par_aata_hai():
    """12A se 1A ki doori ek hai, gyarah nahi - ye ulta rasta dekhe bina
    galat nikalti hai."""
    assert harmonic.mel("C# minor", "G# minor") == harmonic.PAAS


def test_pitch_me_paas_par_pahiye_par_door():
    """Yahi wo galti hai jo Camelot bachata hai."""
    assert harmonic.mel("G# minor", "A minor") == harmonic.DOOR


def test_sur_pata_na_ho_to_na_haan_na_na():
    assert harmonic.mel(None, "A minor") == 0.5
    assert harmonic.mel("A minor", None) == 0.5


def test_mel_dono_taraf_ek_jaisa_hai():
    for a in ("A minor", "C major", "F# minor", "G major"):
        for b in ("A minor", "C major", "F# minor", "G major"):
            assert harmonic.mel(a, b) == harmonic.mel(b, a)


def test_dost_wahi_sur_dete_hain_jo_pahiye_par_paas_hain():
    dost = set(harmonic.dost("A minor"))
    assert dost == {"A minor", "C major", "E minor", "D minor"}


def test_mile_hue_sur_par_jod_lamba_hota_hai():
    """Mile to jee bhar ke mila do, takraye to jaldi nikal jao - yahi asli
    DJ bhi karta hai."""
    mila = harmonic.beat_sujhao("A minor", "E minor")
    bemel = harmonic.beat_sujhao("A minor", "C# minor")
    assert mila > bemel


def test_sur_pata_na_ho_to_aam_lambai():
    assert harmonic.beat_sujhao(None, None) == 8


def test_wajah_insaan_ke_padhne_layak_hai():
    assert "8A" in harmonic.mel_batao("A minor", "C# minor")
    assert "nahi hui" in harmonic.mel_batao(None, None)


def test_best_agla_sur_aur_raftaar_dono_dekhta_hai():
    from beautifulaudio.types import (
        Dynamics, Loudness, Measurement, Spectrum, StereoInfo,
    )

    def naap(bpm, key):
        return Measurement(
            duration=180.0, sample_rate=48000, channels=2,
            loudness=Loudness(integrated=-16.0, true_peak=-2.0, lra=5.0),
            dynamics=Dynamics(crest_db=12.0, clipped_pct=0.0, dc_offset=0.0),
            spectrum=Spectrum(centroid_hz=2000.0, sub_energy=0.01,
                              air_energy=0.001, bandwidth_hz=20000.0),
            stereo=StereoInfo(correlation=0.7, width=0.3, is_fake_stereo=False),
            bpm=bpm, key=key,
        )

    chal_raha = naap(128.0, "A minor")
    umeedwar = [
        naap(90.0, "C# minor"),    # bemel sur, door raftaar
        naap(129.0, "E minor"),    # mila sur, paas raftaar
        naap(128.0, "F major"),    # door sur, wahi raftaar
    ]
    assert harmonic.best_agla(chal_raha, umeedwar) == 1


def test_khali_list_par_none():
    from beautifulaudio.types import (
        Dynamics, Loudness, Measurement, Spectrum, StereoInfo,
    )
    m = Measurement(
        duration=1.0, sample_rate=48000, channels=2,
        loudness=Loudness(integrated=-16.0, true_peak=-2.0, lra=5.0),
        dynamics=Dynamics(crest_db=12.0, clipped_pct=0.0, dc_offset=0.0),
        spectrum=Spectrum(centroid_hz=2000.0, sub_energy=0.01,
                          air_energy=0.001, bandwidth_hz=20000.0),
        stereo=StereoInfo(correlation=0.7, width=0.3, is_fake_stereo=False),
    )
    assert harmonic.best_agla(m, []) is None
