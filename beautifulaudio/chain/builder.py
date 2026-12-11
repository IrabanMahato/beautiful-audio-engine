# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Poori maala jodne wala - yahi engine ka dil hai.

Kram bahut mayne rakhta hai. Ek hi filter alag jagah par rakhne se nateeja
poori tarah badal jata hai. Yahan ka kram studio ke asli kram jaisa hai:

   1. safai        - jo sunai nahi deta use pehle hata do
   2. declip       - fati awaaz pehle sudharo, usse pehle kuch mat chamkao
   3. denoise      - shor (sirf ghatiya source par)
   4. sudhaar EQ   - gandlahat aur chubhan kam karo
   5. dynamic EQ   - chubhan sirf jab aaye tab
   6. sub          - sub-kick, aur jahan sub hai hi nahi wahan banao
   7. mono niche   - 115 Hz se niche dono taraf ek jaisa
   8. sthir        - lambe daur ki awaaz barabar (compressor se PEHLE)
   9. multiband    - har ilaka alag se sambhlo
  10. glue         - halka sa jodne wala compressor
  11. de-ess       - 'sa' ki chubhan
  12. stereo       - chaudai, par mono me bache rehne ki shart par
  13. exciter      - khulapan (sab jud jaane ke BAAD)
  14. gain         - ab -16 LUFS par le aao
  15. soft clip    - chhat ke paas gol mod
  16. limiter      - jo phir bhi nikle use roko
  17. fade + shakal

Teen baatein khaas:

  - Declip sabse pehle hai. Fati awaaz par EQ lagane ka matlab hai fatan
    ko chamka kar aage bhejna.

  - Sthir karna compressor se PEHLE hai. Ulta karne par compressor ko
    upar-niche jaati awaaz milti hai aur wo baar-baar jhatke marta hai.

  - Exciter sabse aakhir me (gain se pehle) hai. Pehle lagane par
    compressor use dabaa deta aur mehnat bekaar jaati.

Kuch hisse (dynamic EQ, multiband, mono-niche, asli de-esser) awaaz ko
baantte hain, isliye wo seedhi maala me nahi aa sakte. Unhe alag tukde
ki tarah joda jata hai - _Jodne_wala ye sambhalta hai.
"""

from __future__ import annotations

from ..settings import DEFAULT, Config
from ..types import Measurement, Profile
from ..ffmpeg.graph import Graph
from ..ffmpeg import detect
from ..analysis import silence
from . import (
    cleanup, declip, deess, denoise, dyneq, dynamics,
    exciter, guard, low, multiband, resample, stabilize, stereo, tone,
)


class _Jodne_wala:
    """Seedhe tukde aur baante hue tukde - dono ko ek saath jodta hai.

    Seedha tukda: comma se jude filter. Jitne bhi ho, ek saath chal sakte hain.
    Baanta hua tukda: jisme asplit/amix hai. Use apna label chahiye.

    Ye dono ko kram se jod kar ek poora filter_complex banata hai.
    """

    __slots__ = ("_tukde", "_notes", "_n")

    def __init__(self) -> None:
        self._tukde: list[tuple[str, bool]] = []   # (string, kya_banta_hua_hai)
        self._notes: list[str] = []
        self._n = 0

    def seedha(self, g: Graph) -> None:
        if len(g):
            self._tukde.append((g.build(), False))
            self._notes.extend(g.notes)

    def banta_hua(self, fc: str | None, why: str | None = None) -> None:
        if not fc:
            return
        self._tukde.append((fc, True))
        if why:
            self._notes.append(why)

    def _samet_lo(self) -> list[tuple[str, bool]]:
        """Paas-paas wale seedhe tukdon ko ek me mila do.

        Pehle har tukda apna label leta tha, chahe wo seedha ho. Chalta to
        tha, par do nuksaan the:

          - '-af' ke liye banaya hua chain bekaar ho jata tha, kyunki usme
            label aa jate the aur '-af' label nahi leta. Yahi keeda tha:
            seedhi_maala() ka nateeja '[bae0];[bae0]...' jaisa nikalta tha
            aur ffmpeg use seedha thukra deta.
          - graph me bekar ke jod ban jate the, jo padhne me bhi mushkil.

        Seedhe tukde comma se jud jate hain - unhe label ki zarurat hi
        nahi. Label sirf unhe chahiye jo awaaz baantte hain.
        """
        samete: list[tuple[str, bool]] = []
        for txt, banta in self._tukde:
            if not banta and samete and not samete[-1][1]:
                samete[-1] = (f"{samete[-1][0]},{txt}", False)
            else:
                samete.append((txt, banta))
        return samete

    def build(self) -> tuple[str, list[str]]:
        if not self._tukde:
            return "[0:a]anull[out]", list(self._notes)

        samete = self._samet_lo()
        hisse: list[str] = []
        aaya = "[0:a]"

        for i, (txt, _banta) in enumerate(samete):
            akhri = i == len(samete) - 1
            jaayega = "[out]" if akhri else f"[bae{i}]"
            hisse.append(f"{aaya}{txt}{jaayega}")
            aaya = jaayega

        return ";".join(hisse), list(self._notes)

    def seedha_jod(self) -> tuple[str, list[str]]:
        """Sirf seedha chain, bina kisi label ke - '-af' ke liye.

        Agar koi banta hua tukda bacha ho to wo chhod diya jata hai, aur
        uski wajah notes me chali jati hai. Chupchaap chhodna galat hoga -
        baad me samajh hi nahi aata ki ek hissa kyun nahi laga.
        """
        seedhe: list[str] = []
        notes = list(self._notes)
        chhode = 0
        for txt, banta in self._tukde:
            if banta:
                chhode += 1
                continue
            seedhe.append(txt)
        if chhode:
            notes.append(
                f"{chhode} hisse chhode gaye - wo awaaz baantte hain aur "
                f"'-af' me nahi chal sakte"
            )
        if not seedhe:
            return "anull", notes
        return ",".join(seedhe), notes


def banao(
    m: Measurement,
    p: Profile,
    *,
    config: Config = DEFAULT,
    bass_level: str | None = None,
    extra: list[str] | None = None,
    mono_low: bool = True,
    advanced: bool = True,
) -> tuple[str, list[str]]:
    """Poora filter_complex aur wo wajahein jo report me jaati hain.

    advanced=False karne par mehnge hisse (multiband, dynamic EQ, asli
    de-esser) chhod diye jate hain. Dheeme server par kaam aata hai.
    """
    return _maala(
        m, p, config=config, bass_level=bass_level, extra=extra,
        mono_low=mono_low, advanced=advanced,
    ).build()


def _maala(
    m: Measurement,
    p: Profile,
    *,
    config: Config = DEFAULT,
    bass_level: str | None = None,
    extra: list[str] | None = None,
    mono_low: bool = True,
    advanced: bool = True,
) -> _Jodne_wala:
    """Poori maala jod kar jodne wala hi lauta do - string me badle bina.

    Do roop chahiye hote hain: poora graph (filter_complex) aur seedhi
    maala (-af). Dono ek hi maala se bante hain, isliye maala banane ka
    kaam yahan ek baar hota hai aur string me badalna bulane wala tay
    karta hai.
    """
    j = _Jodne_wala()

    # ---------- 0: shuru-ant ki chuppi kaato ----------
    # Sabse pehle, kyunki jo hissa bajne hi nahi wala uspar mehnat karna
    # bekaar hai. Aur sunne wale ke liye yahi sabse pehla asar hai: /play
    # ke baad bees second ki chuppi par log samajhte hain bot atak gaya.
    chup_fc = silence.kaat_filter(p.trim_lead, p.trim_tail, m.duration)
    if chup_fc:
        g0 = Graph()
        g0.add(chup_fc, why=silence.kaat_wajah(p.trim_lead, p.trim_tail))
        j.seedha(g0)

    # ---------- 1-4: safai aur sudhaar ----------
    g1 = Graph()
    cleanup.lagao(g1, m, config)
    declip.lagao(g1, m, config)
    denoise.lagao(g1, m, config, faisla=p.needs_denoise)
    if resample.zarurat_hai(m.sample_rate, config):
        resample.lagao(g1, m.sample_rate, config=config)
    tone.lagao(g1, m, p, config)
    j.seedha(g1)

    # ---------- 5: dynamic EQ (banta hua) ----------
    if advanced:
        j.banta_hua(
            dyneq.filter_banao(m, config),
            why="dynamic EQ - chubhan sirf tab dabai jab wo sach me aaye",
        )

    # ---------- 6: niche ka hissa ----------
    g2 = Graph()
    low.sub_kick(g2, m, p, config)
    if bass_level:
        low.boost(g2, bass_level, config)
    j.seedha(g2)

    # ---------- 7: 115 Hz se niche mono (banta hua) ----------
    if mono_low and m.channels >= 2 and not m.stereo.is_fake_stereo and detect.hai("pan"):
        cut = config.bass.bass_mono_below_hz
        # DHYAN: dono taraf p=1 ZARURI hai. Do-pole lowpass aur do-pole
        # highpass ek hi frequency par 180 degree ulte ho jate hain, aur
        # jodne par wahin gaddha ban jata hai - yani bass ka pet kat gaya.
        # Ek-pole wale seedhe jurte hain.
        j.banta_hua(
            f"asplit=2[lo_in][hi_in];"
            f"[lo_in]lowpass=f={cut:g}:p=1,"
            f"pan=stereo|c0=0.5*c0+0.5*c1|c1=0.5*c0+0.5*c1[lo];"
            f"[hi_in]highpass=f={cut:g}:p=1[hi];"
            f"[lo][hi]amix=inputs=2:normalize=0",
            why=f"{cut:g} Hz se niche mono (phone ke mono speaker par bass bachane ke liye)",
        )
    elif mono_low and m.stereo.is_fake_stereo:
        j._notes.append("nakli stereo - niche mono karne ki zarurat nahi")

    # ---------- 8: sthir karna ----------
    g3 = Graph()
    stabilize.lagao(g3, m, p, config)
    j.seedha(g3)

    # ---------- 9: multiband (banta hua) ----------
    if advanced:
        j.banta_hua(
            multiband.filter_banao(m, config),
            why="multiband - har ilaka alag sambhala (kick par poora gaana nahi dabta)",
        )

    # ---------- 10-11: glue aur de-ess ----------
    g4 = Graph()
    dynamics.glue(g4, m, p, config)
    deess.halka(g4, m, p, config)
    j.seedha(g4)

    if advanced:
        j.banta_hua(
            deess.asli_filter(m, config),
            why="dynamic de-esser - 'sa' par hi dabta hai, warna nahi",
        )

    # ---------- 12-13: stereo aur exciter ----------
    g5 = Graph()
    stereo.phase_bachao(g5, m, config)
    stereo.lagao(g5, m, config, ijazat=p.allow_wide)
    exciter.lagao(g5, m, p, config)

    # User ke apne effect yahan - mastering ke beech me, par limiter se
    # pehle. Isse unki awaaz bhi chhat ke andar rehti hai.
    g5.extend(extra)

    # ---------- 14-17: gain aur pehredaar ----------
    if abs(p.gain_db) > 0.02:
        g5.volume(p.gain_db,
                  why=f"{p.gain_db:+.1f} dB - ab {config.targets.integrated_lufs:g} LUFS par")
    guard.soft_clip(g5, 1.0, config)
    guard.limiter(g5, config)
    guard.fade_in(g5, 0.4)
    guard.format_out(g5, config)
    j.seedha(g5)

    return j


def seedhi_maala(
    m: Measurement,
    p: Profile,
    *,
    config: Config = DEFAULT,
    bass_level: str | None = None,
    extra: list[str] | None = None,
) -> tuple[str, list[str]]:
    """Wahi chain par bina bante hue hisson ke - '-af' ke liye.

    py-tgcalls ke MediaStream me seedha filter_complex nahi diya ja sakta,
    sirf -af chalta hai. Us haal me wo hisse chhodne padte hain jo awaaz
    baantte hain: niche mono, multiband, dynamic EQ, asli de-esser.

    Baki sab waisa hi rehta hai - mastering, soft clip, limiter sab.
    """
    j = _maala(
        m, p, config=config, bass_level=bass_level, extra=extra,
        mono_low=False, advanced=False,
    )
    af, notes = j.seedha_jod()
    notes.append("seedhi maala (-af) - niche mono aur multiband chhod diye")
    return af, notes
