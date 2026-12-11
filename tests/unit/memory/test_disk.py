# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""File wali yaad - memory/disk.

MongoDB na ho to naap file me jama hoti hai. Ye kam sundar hai par kaam
karta hai, aur isi wajah se library bina MongoDB ke bhi poora chalti hai.

Do baatein khaas:

  LIKHNE KA TARIKA: pehle temp file me likhte hain, phir rename karte
  hain. Rename ek hi kadam me hota hai (atomic), isliye bot beech me band
  ho jaye to aadhi likhi hui file nahi bachti. Seedha likhne par aadhi
  file bachti hai aur agli baar padhne par galti aati hai.

  FOLDER BAANTNA: chaabi ke pehle do akshar ka folder. Ek hi folder me
  laakh file rakhne par filesystem dheema pad jata hai.
"""

from __future__ import annotations

import os

from beautifulaudio.memory.disk import DiskYaad
from beautifulaudio.version import MEASUREMENT_SCHEMA

from tests.madad import naap_banao


async def test_rakho_aur_lo(tmp_path):
    y = DiskYaad(str(tmp_path))
    m = naap_banao()
    await y.rakho("abc123", m)
    assert await y.lo("abc123") == m


async def test_naya_object_bhi_padh_leta_hai(tmp_path):
    """Restart ke baad bhi naap milni chahiye - yahi iska poora matlab hai."""
    y1 = DiskYaad(str(tmp_path))
    await y1.rakho("abc123", naap_banao())
    y2 = DiskYaad(str(tmp_path))
    assert await y2.lo("abc123") is not None


async def test_folder_do_akshar_me_banta_hai(tmp_path):
    """Chaabi me ':' aur '/' ho sakte hain jo file ke naam me nahi chalte,
    isliye uska hash liya jata hai - aur folder hash ke pehle do akshar
    ka banta hai."""
    import hashlib

    y = DiskYaad(str(tmp_path))
    await y.rakho("abcdef", naap_banao())
    mile = []
    for root, _dirs, files in os.walk(tmp_path):
        for f in files:
            mile.append(os.path.join(root, f))
    assert mile
    h = hashlib.sha256(b"abcdef").hexdigest()
    assert os.path.basename(os.path.dirname(mile[0])) == h[:2]
    assert len(os.path.basename(os.path.dirname(mile[0]))) == 2


async def test_khatarnak_chaabi_bhi_chal_jati_hai(tmp_path):
    """Chaabi me '/' aane par seedha naam banane se file galat jagah
    banti - ya banti hi nahi."""
    y = DiskYaad(str(tmp_path))
    m = naap_banao()
    await y.rakho("video:../../etc/passwd", m)
    assert await y.lo("video:../../etc/passwd") == m


async def test_adhoori_file_peechhe_nahi_bachti(tmp_path):
    """Likhne ke baad koi temp file nahi bachni chahiye."""
    y = DiskYaad(str(tmp_path))
    await y.rakho("abc123", naap_banao())
    for root, _dirs, files in os.walk(tmp_path):
        for f in files:
            assert not f.endswith(".tmp"), f"temp file bachi hai: {f}"


async def test_kharab_file_par_girta_nahi(tmp_path):
    """Koi file haath se bigad jaye to None aana chahiye, galti nahi -
    warna ek kharab file poore bot ko rok deti hai."""
    y = DiskYaad(str(tmp_path))
    await y.rakho("abc123", naap_banao())
    for root, _dirs, files in os.walk(tmp_path):
        for f in files:
            with open(os.path.join(root, f), "w") as fh:
                fh.write("{ ye JSON nahi hai")
    assert await y.lo("abc123") is None


async def test_hatao_aur_ginti(tmp_path):
    y = DiskYaad(str(tmp_path))
    await y.rakho("k1", naap_banao())
    await y.rakho("k2", naap_banao())
    assert await y.ginti() == 2
    assert await y.hatao("k1")
    assert await y.ginti() == 1


async def test_purani_naap_hatti_hai_nayi_bachti_hai(tmp_path):
    """Yahi wo tarika hai jo 'har mahine sab mita do' se behtar hai -
    sirf purane tarike se napi hui naapein jati hain."""
    y = DiskYaad(str(tmp_path))
    await y.rakho("purani", naap_banao(schema=0))
    await y.rakho("nayi", naap_banao(schema=MEASUREMENT_SCHEMA))
    hati = await y.purani_hatao()
    assert hati == 1
    assert await y.lo("purani") is None
    assert await y.lo("nayi") is not None
