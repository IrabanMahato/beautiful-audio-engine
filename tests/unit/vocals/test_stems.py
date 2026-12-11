# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Stem ke mel - vocals/stems.

Demucs chaar hisse deta hai: vocals, drums, bass, other. Unhe alag-alag
jod kar kai kaam ki cheezein banti hain - karaoke (vocals ke bina),
acapella (sirf vocals), "bina drum" wala version, waghairah.

Yahan sirf ffmpeg ke argument bante hain; asli alag karna neural.py ka
kaam hai.
"""

from __future__ import annotations

import pytest

from beautifulaudio.errors import BeautifulAudioError
from beautifulaudio.vocals import stems


def test_saat_mel_hain():
    assert len(stems.MEL) >= 7


def test_har_mel_ke_hisse_asli_hain():
    """Demucs chaar hisse deta hai - unse bahar koi naam nahi hona chahiye."""
    asli = {"vocals", "drums", "bass", "other"}
    for naam, hisse in stems.MEL.items():
        assert set(hisse) <= asli, f"{naam} me anjaan hissa hai"
        assert hisse, f"{naam} me koi hissa nahi"


def test_karaoke_me_gayak_nahi_hota():
    assert "vocals" not in stems.MEL["karaoke"]
    assert "drums" in stems.MEL["karaoke"]
    assert "bass" in stems.MEL["karaoke"]


def test_acapella_me_sirf_gayak_hota_hai():
    assert stems.MEL["acapella"] == ("vocals",)


def hisse_banao(tmp_path):
    """Nakli stem file - ffmpeg_args pehle dekhta hai ki file hai ya nahi.

    Ye jaanch asli hai: file na hone par chup-chaap aage badhne se ffmpeg
    baad me "No such file" deta aur wajah dhoondhni padti.
    """
    for h in ("vocals", "drums", "bass", "other"):
        (tmp_path / f"{h}.wav").write_bytes(b"RIFF")
    return str(tmp_path)


def test_file_na_ho_to_pehle_hi_saaf_galti(tmp_path):
    with pytest.raises(BeautifulAudioError):
        stems.ffmpeg_args(str(tmp_path), "karaoke")


def test_ffmpeg_args_har_hisse_ko_input_banate_hain(tmp_path):
    hisse_banao(tmp_path)
    args, fc = stems.ffmpeg_args(str(tmp_path), "karaoke")
    assert args.count("-i") == len(stems.MEL["karaoke"])
    assert "amix=inputs=3" in fc
    assert "[mixed]" in fc


def test_amix_awaaz_ko_dheemi_nahi_karta(tmp_path):
    """normalize=0 zaruri hai. Bina iske amix har input ko 1/n par le
    aata hai - yani teen hisse jodne par awaaz teen guna dheemi."""
    hisse_banao(tmp_path)
    _args, fc = stems.ffmpeg_args(str(tmp_path), "karaoke")
    assert "normalize=0" in fc


def test_ek_hisse_par_bhi_chalta_hai(tmp_path):
    hisse_banao(tmp_path)
    args, fc = stems.ffmpeg_args(str(tmp_path), "acapella")
    assert args.count("-i") == 1
    assert "amix=inputs=1" in fc


def test_har_hisse_ka_apna_gain_de_sakte_hain(tmp_path):
    """Jaise drum thoda tez, bass thoda halka."""
    hisse_banao(tmp_path)
    _args, fc = stems.ffmpeg_args(str(tmp_path), "karaoke", gain={"drums": 2.0})
    assert "volume=2.00dB" in fc


def test_anjaan_mel_par_saaf_galti(tmp_path):
    with pytest.raises(BeautifulAudioError):
        stems.ffmpeg_args(str(tmp_path), "aisa-koi-mel-nahi")


def test_soochi_insaan_ke_padhne_layak_hai():
    s = stems.mel_soochi()
    assert "Karaoke" in s
    assert "Acapella" in s
