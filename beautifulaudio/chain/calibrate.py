# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Chain apni hi awaaz kitni badal deti hai - ye naap kar theek karna.

Dikkat ye hai: hum pehle gaane ko napte hain, phir uspar EQ, compressor
aur limiter lagate hain. Un sab ka apna asar hota hai - EQ ki katautiyan
awaaz thodi kam kar deti hain, compressor thodi barha deta hai. Nateeja ye
ki -16 LUFS ka hisaab lagane ke baad bhi nateeja -17.3 par aa jata hai.

Andaze se theek karna galat hai, kyunki har gaane me asar alag hota hai -
jo gaana pehle se chamakdaar hai usme de-essing zyada kaam karti hai, jo
bhaari hai usme mud cut zyada.

Isliye seedha naapte hain: chain ko gain=0 par chalao, nateeja naapo, aur
jo antar bacha wahi gain hai. Ek baar ka kharcha, aur hamesha ke liye
MongoDB me jama.

Poora gaana dobara naapna mehnga hai, isliye beech ka 45 second lete hain.
Chain ka asar gaane bhar me lagbhag ek jaisa rehta hai, isliye itna kaafi hai.
"""

from __future__ import annotations

import hashlib
from dataclasses import replace

from ..errors import AnalysisFailed
from ..settings import DEFAULT, Config
from ..types import Measurement, Profile
from ..ffmpeg import parse
from ..ffmpeg.run import run

# Beech se lete hain - shuruaat me aksar intro ya chuppi hoti hai jo
# poore gaane ki numainda nahi hoti.
WINDOW_S = 45.0


def chain_pehchan(
    m: Measurement,
    p: Profile,
    *,
    config: Config = DEFAULT,
    bass_level: str | None = None,
    extra: list[str] | None = None,
    seedha: bool = False,
) -> tuple[str, str]:
    """gain=0 wali chain, aur uski chhoti pehchan.

    Pehchan chain ke poore text ka hash hai. Ek bhi number badla - EQ ki
    frequency, limiter ki chhat, kisi effect ka order - to pehchan badal
    jati hai.

    Isi se jama hui calibration khud-ba-khud bekaar maan li jati hai jab
    chain badal jaye. Haath se version badhane ki zarurat nahi padti, aur
    chain sudharne par purani calibration chupke se galat jawab nahi deti.
    Yahi galti ek baar ho chuki thi: limiter ki chhat ek dB niche ki, aur
    jama hui purani naap waisi hi padi rahi.

    Chain banane me ffmpeg nahi chalta - sirf string banti hai, isliye ye
    jaanch lagbhag muft hai.
    """
    from .builder import banao, seedhi_maala

    # Gain ko shunya par rakh kar chain banate hain - hum yahi dhoondh rahe
    # hain ki baki sab milkar kitna badalte hain.
    #
    # replace() se banate hain, ek-ek field haath se likh kar nahi. Pehle
    # haath se likha tha aur wahi galti ho gayi thi: Profile me naya field
    # juda, yahan judna reh gaya, aur naap us chain ki hui jo sach me nahi
    # chal rahi thi. Aisi galti chupi rehti hai - sirf awaaz thodi dheemi
    # aati hai aur wajah pata nahi chalti.
    p_bina_gain = replace(p, gain_db=0.0, notes=[])
    if seedha:
        af, _ = seedhi_maala(
            m, p_bina_gain, config=config, bass_level=bass_level, extra=extra
        )
        fc = f"[0:a]{af}[out]"
    else:
        fc, _ = banao(
            m, p_bina_gain, config=config, bass_level=bass_level, extra=extra
        )

    pehchan = hashlib.sha1(fc.encode("utf-8")).hexdigest()[:12]
    return fc, pehchan


async def naapo_chain_ka_asar(
    source: str,
    m: Measurement,
    p: Profile,
    *,
    config: Config = DEFAULT,
    bass_level: str | None = None,
    extra: list[str] | None = None,
    seedha: bool = False,
) -> tuple[float, float]:
    """Chain lagane ke baad awaaz kahan pahunchti hai.

    Lautata hai: (integrated LUFS, true peak dBTP) - gain=0 par.

    seedha=True par wahi chain naapi jati hai jo streaming me chalti hai
    ('-af'), jisme awaaz baantne wale hisse nahi hote. Ye farak zaruri
    hai - dono chain ka asar lagbhag 1.5 dB alag nikla.
    """
    fc, _pehchan = chain_pehchan(
        m, p, config=config, bass_level=bass_level, extra=extra, seedha=seedha
    )

    # Beech se tukda. Chhota gaana ho to shuru se hi le lo.
    start = 0.0
    if m.duration > WINDOW_S * 2:
        start = max(0.0, (m.duration - WINDOW_S) / 2.0)

    args = []
    if start > 0:
        args += ["-ss", f"{start:.2f}"]
    args += [
        "-t", f"{WINDOW_S:.1f}",
        "-i", source,
        "-vn",
        "-filter_complex", f"{fc};[out]ebur128=peak=true[m]",
        "-map", "[m]",
        "-f", "null", "-",
    ]

    code, _out, err_bytes = await run(args, timeout=config.analysis.timeout_s)
    err = err_bytes.decode("utf-8", "replace")
    if code != 0:
        tail = "\n".join(err.strip().splitlines()[-6:])
        raise AnalysisFailed(f"chain ka asar nahi napa ja saka:\n{tail}")

    eb = parse.ebur128(err)
    if "integrated" not in eb:
        raise AnalysisFailed("chain ke baad koi naap nahi mili")

    return eb["integrated"], eb.get("true_peak", -1.0)


async def gain_theek_karo(
    source: str,
    m: Measurement,
    p: Profile,
    *,
    config: Config = DEFAULT,
    bass_level: str | None = None,
    extra: list[str] | None = None,
    seedha: bool = False,
    jama: bool = True,
) -> Profile:
    """Chain ka asar naap kar gain theek kar do.

    Yahi wo kadam hai jo -17.3 ko -16.0 banata hai.

    seedha=True matlab wo chain jo streaming me chalegi ('-af'). Dono ki
    naap alag jama hoti hai, kyunki dono ka asar alag hai - ek hi naap
    dono par lagane se streaming 1.5 dB dheemi reh jati thi.

    Naap pehle se maujood ho to dubara ffmpeg nahi chalate - seedha usi se
    hisaab kar lete hain. Isse jo gaana pehle baj chuka hai uspar ye kadam
    muft ho jata hai.

    jama=False par na jama naap padhi jati hai, na nayi likhi jati hai.
    Ye tab zaruri hai jab chain me user ke apne effect ya bass boost laga
    ho - kyunki jama naap us chain ki hai jisme wo nahi the.

    Yahi ek asli keeda tha: jaanch me pehle 'nightcore + bass' chala, uski
    naap jama hui, aur phir usi gaane par 'Party' preset chalane par wahi
    purani naap uth gayi. Nateeja -12.7 LUFS - poore 3.3 dB tez, kyunki
    naap us chain ki thi jo ab chal hi nahi rahi thi.
    """
    _fc, pehchan = chain_pehchan(
        m, p, config=config, bass_level=bass_level, extra=extra, seedha=seedha
    )
    jama_id = m.seedha_id if seedha else m.chain_id

    # Jama naap tabhi kaam ki hai jab wo ISI chain ki ho
    thik_chain = jama and jama_id == pehchan
    jama_lufs = (m.seedha_lufs if seedha else m.chain_lufs) if thik_chain else None
    jama_peak = (m.seedha_peak if seedha else m.chain_peak) if thik_chain else None

    if jama_lufs is not None and jama_peak is not None:
        return gain_se_hisaab(
            p, jama_lufs, jama_peak, config=config, yaad_se=True
        )

    try:
        lufs_bina_gain, tp_bina_gain = await naapo_chain_ka_asar(
            source, m, p, config=config, bass_level=bass_level,
            extra=extra, seedha=seedha,
        )
    except AnalysisFailed as e:
        # Naap na ho paye to purana andaza hi theek hai - thoda dheema
        # rahega, par galat nahi
        p.notes.append(f"chain ka asar nahi napa ja saka ({e}) - andaze se chala")
        return p

    # Naap yaad me daal dete hain - agli baar iski zarurat nahi padegi.
    # Par sirf aam chain ki naap jama hoti hai; effect wali nahi, kyunki
    # wo sirf us ek baar ke liye sach hoti hai.
    if not jama:
        return gain_se_hisaab(p, lufs_bina_gain, tp_bina_gain, config=config)

    if seedha:
        m.seedha_lufs = round(lufs_bina_gain, 2)
        m.seedha_peak = round(tp_bina_gain, 2)
        m.seedha_id = pehchan
    else:
        m.chain_lufs = round(lufs_bina_gain, 2)
        m.chain_peak = round(tp_bina_gain, 2)
        m.chain_id = pehchan

    return gain_se_hisaab(p, lufs_bina_gain, tp_bina_gain, config=config)


def gain_se_hisaab(
    p: Profile,
    lufs_bina_gain: float,
    tp_bina_gain: float,
    *,
    config: Config = DEFAULT,
    yaad_se: bool = False,
) -> Profile:
    """Naap haath me ho to gain ka hisaab - isme koi ffmpeg nahi chalta.

    Ye naap se alag isliye hai ki naap ek baar hoti hai aur hisaab har
    baar - kyunki setting badal sakti hai bina gaane ke badle.
    """
    t = config.targets
    chahiye = t.integrated_lufs - lufs_bina_gain

    # Ab peak ki fikar kam hai, kyunki chain ke aakhir me limiter hai aur
    # wo -2 dBTP par pakka rok dega. Phir bhi behad gain dene par limiter
    # ko itna kaam karna padega ki awaaz dab jayegi - aur hamari "soft"
    # wali baat yahin tootegi.
    #
    # Isliye ek narm seema: limiter se 6 dB se zyada kaam nahi karwana.
    peak_baad = tp_bina_gain + chahiye
    # Limiter ki asli chhat codec headroom ke baad hai - guard.py wahi
    # lagata hai, isliye hisaab bhi wahin par hona chahiye.
    limiter_chhat = t.true_peak_dbtp - t.codec_headroom_db
    limiter_ka_kaam = peak_baad - limiter_chhat
    if limiter_ka_kaam > 6.0:
        kami = limiter_ka_kaam - 6.0
        chahiye -= kami
        p.notes.append(
            f"{kami:.1f} dB kam rakha - warna limiter ko {limiter_ka_kaam:.1f} dB "
            f"dabana padta aur awaaz dab jaati"
        )

    if chahiye > t.max_gain_db:
        chahiye = t.max_gain_db
        p.notes.append(f"gain {t.max_gain_db:g} dB par roka (isse zyada uthane par shor bhi uthta)")
    elif chahiye < -t.max_cut_db:
        chahiye = -t.max_cut_db

    purana = p.gain_db
    p.gain_db = round(chahiye, 2)

    # Purani wajah hata kar nayi likhte hain
    p.notes = [n for n in p.notes if "uthaya" not in n and "giraya" not in n]
    kahan_se = "yaad me padi naap se" if yaad_se else "chain ka asar naap kar"
    p.notes.insert(
        0,
        f"{p.gain_db:+.1f} dB ({kahan_se} - andaza {purana:+.1f} dB tha)",
    )
    return p
