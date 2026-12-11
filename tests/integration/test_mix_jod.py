# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Do gaane jodna - asli ffmpeg se, aur nateeja naap kar.

mix/ folder ki khaas baat yahi hai ki uska poora kaam BPM aur sur par
tika hai. Jin bot me naap nahi hoti, un me ye ho hi nahi sakta - wahan
sirf saada fade hota hai.

Isliye jaanch bhi wahi dekhti hai jo naap se aata hai: jod ki lambai beat
ka poora guna hai ya nahi, raftaar sach me mili ya nahi, aur dohrav se
lambai utni hi badhi jitni honi chahiye thi.
"""

from __future__ import annotations

import shutil
import subprocess

import pytest

from beautifulaudio.mix import crossfade, gain, loop

ffmpeg_hai = shutil.which("ffmpeg") is not None
pytestmark = [
    pytest.mark.skipif(not ffmpeg_hai, reason="ffmpeg nahi mila"),
    pytest.mark.dheema,
]


def lambai(path: str) -> float:
    r = subprocess.run(
        ["ffprobe", "-hide_banner", "-loglevel", "error", "-show_entries",
         "format=duration", "-of", "csv=p=0", path],
        capture_output=True, text=True,
    )
    return float(r.stdout.strip())


@pytest.fixture(scope="module")
def dusra_gaana(tmp_path_factory):
    """132 BPM ka gaana - pehle se 3% tez, yani raftaar milayi ja sakti hai."""
    import make_audio as fx

    ghar = tmp_path_factory.mktemp("mix")
    p = str(ghar / "dusra.wav")
    st, _ = fx.build_track(bpm=132.0, bars=8, seed=77)
    fx.write_wav(p, st)
    return p


@pytest.fixture(scope="module")
def door_gaana(tmp_path_factory):
    """90 BPM - itna door ki raftaar milana sur bigad dega."""
    import make_audio as fx

    ghar = tmp_path_factory.mktemp("mix2")
    p = str(ghar / "door.wav")
    st, _ = fx.build_track(bpm=90.0, bars=6, seed=33)
    fx.write_wav(p, st)
    return p


async def test_mila_hua_jod_banta_hai(gaana, naap, dusra_gaana, ghar, napo_file):
    dusri = await napo_file(dusra_gaana)
    fc, notes = crossfade.filter_banao(naap, dusri, beat=8)
    out = str(ghar / "jod_mila.wav")
    r = subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
         "-i", gaana, "-i", dusra_gaana, "-filter_complex", fc,
         "-map", "[mixed]", out],
        capture_output=True, text=True,
    )
    assert r.returncode == 0, r.stderr[-400:]

    # Lambai: dono gaane, minus crossfade - aur raftaar badalne ka asar
    guna = crossfade.raftaar_guna(naap, dusri)
    dusri_lambai = dusri.duration / guna if guna != 1.0 else dusri.duration
    chahiye = naap.duration + dusri_lambai - crossfade.lambai(naap, 8)
    assert abs(lambai(out) - chahiye) < 0.4, (
        f"jod {lambai(out):.2f}s ka bana, {chahiye:.2f}s hona chahiye tha"
    )
    assert any("raftaar" in n for n in notes)


async def test_bemel_raftaar_par_jod_phir_bhi_banta_hai(gaana, naap, door_gaana,
                                                        ghar, napo_file):
    """6% se zyada farak par raftaar nahi milayi jati - par jod to banta
    hi hai, bas sirf lambai beat par milti hai."""
    dusri = await napo_file(door_gaana)
    fc, notes = crossfade.filter_banao(naap, dusri, beat=8)
    assert "atempo" not in fc
    assert any("6%" in n for n in notes)
    out = str(ghar / "jod_bemel.wav")
    r = subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
         "-i", gaana, "-i", door_gaana, "-filter_complex", fc,
         "-map", "[mixed]", out],
        capture_output=True, text=True,
    )
    assert r.returncode == 0, r.stderr[-400:]


async def test_jod_ke_beech_awaaz_dubti_nahi(gaana, naap, dusra_gaana, ghar,
                                             napo_file):
    """Do seedhi rekha jodne par beech me 6 dB ka gaddha banta hai. qsin
    curve se jod poore star par rehta hai."""
    dusri = await napo_file(dusra_gaana)
    fc, _ = crossfade.filter_banao(naap, dusri, beat=8)
    out = str(ghar / "jod_star.wav")
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
         "-i", gaana, "-i", dusra_gaana, "-filter_complex", fc,
         "-map", "[mixed]", out],
        check=True, capture_output=True,
    )
    jod = await napo_file(out)
    assert abs(jod.loudness.integrated - naap.loudness.integrated) < 2.0


async def test_raftaar_milane_se_lambai_badalti_hai(dusra_gaana, naap, ghar,
                                                    napo_file):
    """atempo sach me kaam karta hai ya nahi - lambai se pata chalta hai."""
    dusri = await napo_file(dusra_gaana)
    guna = crossfade.raftaar_guna(naap, dusri)
    assert guna != 1.0
    out = str(ghar / "tempo.wav")
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", dusra_gaana,
         "-af", f"atempo={guna:.6f}", out],
        check=True, capture_output=True,
    )
    # 132 ko 128 par lane se gaana LAMBA hota hai
    assert lambai(out) > dusri.duration + 0.1


@pytest.mark.parametrize("kaisa,beat", [("dohrao", 2), ("hakla", 0), ("tez_hakla", 0)])
async def test_dohrav_se_lambai_utni_hi_badhti_hai(kaisa, beat, gaana, naap, ghar):
    """aloop sach me laga ya nahi - ye sirf lambai se pata chalta hai."""
    bpm = naap.bpm
    kw = {"kitni_beat": beat, "kitni_baar": 3} if kaisa == "dohrao" else {
        "hissa": 4 if kaisa == "hakla" else 8, "kitni_baar": 7
    }
    f, wajah = loop.filter_banao(bpm, kaisa=kaisa, kahan_se=2.0, **kw)
    out = str(ghar / f"loop_{kaisa}.wav")
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", gaana,
         "-af", f, out],
        check=True, capture_output=True,
    )
    ek_beat = 60.0 / bpm
    if kaisa == "dohrao":
        chahiye = ek_beat * beat * 3
    else:
        hissa = 4 if kaisa == "hakla" else 8
        chahiye = ek_beat / hissa * 7
    badha = lambai(out) - naap.duration
    assert abs(badha - chahiye) < 0.05, (
        f"{kaisa}: lambai {badha:.3f}s badhi, {chahiye:.3f}s honi chahiye thi"
    )
    assert wajah


async def test_ulta_tukda_sach_me_ulta_hota_hai(gaana, naap, ghar):
    import wave

    import numpy as np

    bpm = naap.bpm
    kahan, kitna = 2.0, 1.0
    f = loop.ulta(kahan, kitna, bpm)
    ulta_out = str(ghar / "ulta.wav")
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", gaana,
         "-af", f, ulta_out],
        check=True, capture_output=True,
    )
    # Wahi tukda seedha bhi nikalo
    shuru = loop.beat_par_lao(kahan, bpm)
    lamba = max(loop.beat_ka_waqt(bpm), loop.beat_par_lao(kitna, bpm))
    seedha_out = str(ghar / "seedha.wav")
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", gaana,
         "-af", f"atrim=start={shuru:.6f}:end={shuru + lamba:.6f},asetpts=N/SR/TB",
         seedha_out],
        check=True, capture_output=True,
    )

    def pado(p):
        with wave.open(p) as w:
            return np.frombuffer(w.readframes(w.getnframes()),
                                 dtype=np.int16).astype(np.float64)

    a, b = pado(seedha_out), pado(ulta_out)
    n = min(a.size, b.size)
    milaan = float(np.corrcoef(a[:n], b[:n][::-1])[0, 1])
    assert milaan > 0.95, f"ulta kiya hua tukda seedhe se milta nahi ({milaan:.3f})"


async def test_awaaz_barabar_karne_ka_asar(gaana, naap, ghar, napo_file):
    """Dheeme gaane ko utha kar dekho - sach me barabar hua ya nahi."""
    dheema = str(ghar / "dheema.wav")
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", gaana,
         "-af", "volume=-4dB", dheema],
        check=True, capture_output=True,
    )
    dheemi_naap = await napo_file(dheema)
    db = gain.sudhaar(naap, dheemi_naap)
    assert db > 3.0

    theek = str(ghar / "theek.wav")
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", dheema,
         "-af", f"volume={db:.2f}dB", theek],
        check=True, capture_output=True,
    )
    baad = await napo_file(theek)
    assert abs(baad.loudness.integrated - naap.loudness.integrated) < 0.8
