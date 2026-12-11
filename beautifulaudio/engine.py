# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Engine - sabko jodne wala. Bot sirf isse baat karta hai.

Baaki saare folder apna-apna ek kaam karte hain. Ye file un sabko kram me
lagati hai, aur bahar ki duniya ko sirf chaar cheezein dikhati hai:

    eng = Engine(mongo_uri=config.MONGO_DB_URI)
    t   = await eng.taiyari(url, chaabi=video_id)     # naap + chain
    ...MediaStream(url, ffmpeg_parameters=t.af)...    # bajao
    eng.chhodo(video_id)                              # kaam khatam

SABSE ZARURI BAAT - KRAM:
Naap VC me chadhne se PEHLE hoti hai, baad me nahi.

Pehle ulta tha: assistant VC me chadh jata, phir gaana napta, phir
settings lagti. Nateeja ye ki das-pandrah second tak VC me ek chup bot
baitha rehta tha. Group me log samajhte the ki bot atak gaya, aur /skip
maar dete the - gaana bajne se pehle hi chala jata tha.

Ab ulta hai. taiyari() poora kaam karti hai - naap, faisla, calibration,
chain - aur jab wo lautti hai tab sab taiyar hota hai. Assistant uske
BAAD chadhta hai, aur chadhte hi bajana shuru kar deta hai.

Isliye taiyari() ko VC join se pehle bulana ZARURI hai. Baad me bulane se
engine kaam to karega, par wahi purani dikkat wapas aa jayegi.

YAAD KA KHEL:
Gaana ek baar napa jata hai aur naap MongoDB me chali jati hai. Dubara
wahi gaana aane par naap wahan se uthti hai - das second ka kaam saat
millisecond me. Jab tak gaana bajta hai, naap RAM me rehti hai; gaana
khatam hone par chhodo() se RAM se nikal jati hai aur MongoDB me padi
rehti hai.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field, replace

from . import banner
from .errors import AnalysisFailed, AnalysisTimeout
from .settings import DEFAULT, Config
from .types import Measurement, Profile
from .analysis import profile as analysis_profile
from .chain import builder, calibrate
from .ffmpeg import detect
from .memory import base as yaad_base
from .memory import dono
from .report import summary
from .studio import presets, rack
from .version import __version__


@dataclass(slots=True)
class Taiyari:
    """Ek gaane ke liye poori taiyari - bajane ke liye jo chahiye, sab.

    af aur filter_complex dono isliye hain ki py-tgcalls ke MediaStream me
    seedha filter_complex nahi diya ja sakta - wahan sirf -af chalta hai.
    Jahan poora filter_complex chal sakta hai (download kar ke banana,
    karaoke file banana) wahan fc behtar hai, kyunki usme wo hisse bhi
    aate hain jo awaaz baantte hain (115 Hz se niche mono, multiband).
    """

    naap: Measurement
    faisla: Profile                       # streaming wale raaste ke faisle
    af: str                               # -af ke liye (streaming)
    filter_complex: str                   # poora graph (file banane ke liye)
    faisla_file: Profile | None = None    # file wale raaste ke faisle
    notes: list[str] = field(default_factory=list)
    yaad_se: bool = False                 # naap jama se aayi ya abhi hui
    naap_me_laga: float = 0.0             # second

    @property
    def ek_line(self) -> str:
        """Log me chhapne layak ek line."""
        from .report import metrics
        kahan = "yaad se" if self.yaad_se else f"{self.naap_me_laga:.1f}s me napa"
        return f"{metrics.ek_line(self.naap)} | {kahan}"

    def report(self) -> str:
        """Insaan ke padhne layak - kya kiya aur kyun."""
        return summary.poora(self.naap, self.faisla)


class Engine:
    """Beautiful Audio Engine ka mukh dwar.

    Ek bot me ek hi Engine banana chahiye aur usi ko sab jagah istemal
    karna chahiye - kyunki iske andar yaad (RAM wali) aur ffmpeg ki jaanch
    dono rehti hain. Baar-baar naya banane par dono dobara bhari padti
    hain.
    """

    __slots__ = ("_config", "_yaad", "_jaanch_ho_gayi", "_lock")

    def __init__(
        self,
        config: Config = DEFAULT,
        *,
        mongo_uri: str | None = None,
        yaad: dono.DoParat | None = None,
    ) -> None:
        """mongo_uri bulane wale ke config se aata hai.

        Library me kabhi koi asli URI nahi likha jata - na yahan, na kahin
        aur. Jo bot ise istemal karega, wo apna URI dega. URI na mile to
        naap file me jama hoti hai, aur engine phir bhi poora kaam karta
        hai.
        """
        self._config = config
        self._yaad = yaad or dono.banao(config, mongo_uri=mongo_uri)
        self._jaanch_ho_gayi = False
        self._lock = asyncio.Lock()

    # ---------- taiyari ----------

    async def taiyar_ho_jao(self, *, banner_dikhao: bool = True) -> list[str]:
        """ffmpeg ki jaanch - ek baar, shuruaat me.

        Bot ke start hote hi ise bula lena chahiye. Tab pata chal jata hai
        ki kaun-kaun se filter maujood nahi hain, aur wo baat log me ek
        baar chhap jati hai - gaana bajte waqt pata chalne se bahut behtar.

        Saath hi banner bhi ek baar chhapta hai. Wo pm2 ke log me dikhta
        hai, isliye bot restart hone par ek nazar me pata chal jata hai ki
        kaun sa version chal raha hai aur ffmpeg me sab kuch hai ya nahi.
        banner_dikhao=False se band kiya ja sakta hai (BAE_NO_BANNER=1 se
        bhi).

        Lautata hai: jo zaruri filter nahi mile unki list (khaali = sab theek).
        """
        async with self._lock:
            pehli_baar = not self._jaanch_ho_gayi
            if pehli_baar:
                await detect.jaancho()
                self._jaanch_ho_gayi = True
            kami = await detect.kami_batao()

        if pehli_baar and banner_dikhao:
            # Lock ke BAHAR, kyunki ismein ginti ke liye MongoDB tak jana
            # pad sakta hai - aur lock pakde rakhna wahan theek nahi.
            await self._banner_chhapo()
        return kami

    async def _banner_chhapo(self) -> None:
        """Start wala banner - asli number ke saath."""
        try:
            mile = await detect.jaancho()
            kitni = await self._yaad.ginti()
            banner.chhapo(banner.haal_engine(len(mile), kitni))
        except Exception:
            # Banner sajawat hai, kaam nahi. Iski wajah se bot ka start
            # kabhi nahi rukna chahiye.
            pass

    # ---------- asli kaam ----------

    async def naapo(
        self,
        source: str,
        *,
        chaabi: str | None = None,
        with_tempo: bool = True,
        with_key: bool = True,
    ) -> tuple[Measurement, bool, float]:
        """Gaane ki naap - yaad se, warna abhi.

        Lautata hai: (naap, yaad_se_aayi, kitna_waqt_laga)
        """
        loop = asyncio.get_running_loop()
        shuru = loop.time()

        if chaabi is None:
            # Chaabi na ho to yaad ka koi matlab nahi - source ka naam
            # chaabi banana galat hai, kyunki YouTube ka URL har baar
            # badalta hai (token aur expiry uske andar hote hain).
            m = await analysis_profile.naapo(
                source, config=self._config,
                with_tempo=with_tempo, with_key=with_key,
            )
            return m, False, round(loop.time() - shuru, 3)

        # lo() pehle RAM dekhta hai, phir MongoDB - aur MongoDB se mili
        # naap ko RAM me bhi rakh deta hai. Isliye yahan ek hi bulawa
        # kaafi hai.
        #
        # lo_ya_napo() yahan jaanbujh kar nahi istemal kiya: wo nahi batata
        # ki naap yaad se aayi ya abhi hui, aur yahi baat report me chahiye
        # ("yaad se" vs "1.6s me napa").
        pehle_se = await self._yaad.lo(chaabi)
        if pehle_se is not None and not pehle_se.is_stale:
            return pehle_se, True, round(loop.time() - shuru, 3)

        m = await analysis_profile.naapo(
            source, config=self._config,
            with_tempo=with_tempo, with_key=with_key,
        )
        await self._yaad.rakho(chaabi, m)
        return m, False, round(loop.time() - shuru, 3)

    async def taiyari(
        self,
        source: str,
        *,
        chaabi: str | None = None,
        bass_level: str | None = None,
        effects: list[str] | None = None,
        preset: str | None = None,
        taakat: dict[str, float] | None = None,
        calibrate_karo: bool = True,
    ) -> Taiyari:
        """Poori taiyari - YE VC JOIN SE PEHLE BULANA HAI.

        Isi ek bulawe me sab ho jata hai: naap, faisla, calibration aur
        chain. Jab ye lautta hai, bajane ke liye kuch bacha nahi hota.
        """
        await self.taiyar_ho_jao()

        m, yaad_se, laga = await self.naapo(source, chaabi=chaabi)
        p = analysis_profile.faisla(m, self._config)

        # User ke apne effect - preset ho to usse, warna seedhe naam se
        extra: list[str] = []
        if preset:
            pr = presets.lo_preset(preset)
            effects = list(pr.effects)
            taakat = {**pr.taakat, **(taakat or {})}
        if effects:
            extra, effect_notes = rack.banao(
                effects, m, config=self._config, taakat=taakat
            )
            p.notes.extend(effect_notes)

        # Calibration - chain ka apna asar naap kar gain theek karna.
        # Yahi -17.3 ko -16.0 banata hai. Naap yaad me padi ho to ismein
        # ffmpeg bilkul nahi chalta.
        #
        # Do baar hoti hai, kyunki do raaste hain aur dono ka asar alag
        # hai: streaming wali seedhi maala ('-af') me wo hisse nahi chalte
        # jo awaaz baantte hain. Ek hi naap dono par lagane se streaming
        # 1.5 dB dheemi reh jati thi - yani wahi purani shikayat, ki
        # download kar ke bajane par awaaz acchi aati thi aur seedha
        # stream karne par nahi.
        #
        # Dono naap SAATH chalti hain, isliye waqt ek jitna hi lagta hai.
        p_af = p
        p_fc = p
        if calibrate_karo:
            # Jama naap sirf aam chain ke liye sach hoti hai. Effect ya
            # bass boost lage ho to chain badal jati hai, isliye us haal
            # me naap na padhte hain na likhte - har baar nayi karte hain.
            jama = not extra and not bass_level
            p_fc = replace(p, notes=list(p.notes))
            try:
                p_af, p_fc = await asyncio.gather(
                    calibrate.gain_theek_karo(
                        source, m, p, config=self._config,
                        bass_level=bass_level, extra=extra,
                        seedha=True, jama=jama,
                    ),
                    calibrate.gain_theek_karo(
                        source, m, p_fc, config=self._config,
                        bass_level=bass_level, extra=extra,
                        seedha=False, jama=jama,
                    ),
                )
                # Calibration ki naap nayi bani ho to use yaad me likh dete
                # hain - warna agli baar phir ffmpeg chalega
                if chaabi and jama:
                    await self._yaad.rakho(chaabi, m)
            except (AnalysisFailed, AnalysisTimeout) as e:
                p.notes.append(f"calibration nahi ho payi ({e}) - andaze se chala")
                p_af = p_fc = p

        fc, notes = builder.banao(
            m, p_fc, config=self._config, bass_level=bass_level, extra=extra
        )
        af, _ = builder.seedhi_maala(
            m, p_af, config=self._config, bass_level=bass_level, extra=extra
        )

        return Taiyari(
            naap=m,
            faisla=p_af,
            faisla_file=p_fc,
            af=af,
            filter_complex=fc,
            notes=notes,
            yaad_se=yaad_se,
            naap_me_laga=laga,
        )

    # ---------- yaad ----------

    def chhodo(self, chaabi: str) -> None:
        """Gaana khatam - naap ko RAM se chhod do.

        MongoDB me wo padi rehti hai. Ye sirf RAM khali karta hai, bhoolna
        nahi hai - agli baar wahi gaana aayega to naap wahin se wapas aa
        jayegi.
        """
        self._yaad.chhodo(chaabi)

    async def bhool_jao(self, chaabi: str) -> bool:
        """Naap poori tarah hatao - RAM se bhi aur MongoDB se bhi.

        Ye tab chahiye jab naap hi galat ho - jaise file badal gayi ho par
        chaabi wahi rahi ho.
        """
        return await self._yaad.hatao(chaabi)

    async def kitni_yaad(self) -> int:
        """Kitne gaano ki naap jama hai."""
        return await self._yaad.ginti()

    async def band_karo(self) -> None:
        """Bot band ho raha hai - connection chhod do."""
        await self._yaad.band_karo()

    # ---------- chaabi banane me madad ----------

    @staticmethod
    def video_chaabi(video_id: str) -> str:
        """YouTube ke video id se chaabi.

        URL se chaabi nahi banani chahiye - YouTube ke URL me token aur
        expiry hoti hai, wo har baar badalti hai, aur phir ek hi gaana
        baar-baar napa jata hai.
        """
        return yaad_base.video_chaabi(video_id)

    @staticmethod
    def file_chaabi(path: str, size: int, mtime: float) -> str:
        """File ke liye chaabi - naam, size aur waqt teeno se.

        Teeno isliye ki file badal jaye par naam wahi rahe, to chaabi
        badal jaye aur naap dobara ho.
        """
        return yaad_base.file_chaabi(path, size, mtime)

    @property
    def config(self) -> Config:
        return self._config

    @property
    def yaad(self) -> dono.DoParat:
        return self._yaad

    def __repr__(self) -> str:
        return f"<Engine v{__version__} yaad={self._yaad!r}>"
