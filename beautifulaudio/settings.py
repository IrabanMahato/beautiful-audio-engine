# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Engine ke saare number ek jagah.

Koi number kahin aur likha hua nahi milega. Jise badalna ho yahin badle.
Har number ke saath wajah likhi hai - kyunki chhe mahine baad "ye 3.2 kyun hai"
ka jawab kisi ko yaad nahi rehta.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class Targets:
    """Awaaz kahan laani hai."""

    # -16 LUFS Apple Music Sound Check ka standard hai. Spotify -14 par hai,
    # par voice chat Opus se hokar aata hai aus -16 me zyada jagah bachti hai.
    integrated_lufs: float = -16.0

    # -2 dBTP, -1 nahi. Yahi wo chhat hai jo SUNNE WALE tak pahunchni
    # chahiye - yani Opus encode hone ke BAAD.
    true_peak_dbtp: float = -2.0

    # Opus encode khud peak ko thoda upar chadha deta hai. Ye sirf kitaabi
    # baat nahi thi - jaanch me chain ne theek -2.0 dBTP par chhoda aur
    # usi awaaz ko 128 kbps Opus me encode karne par -1.5 nikla, aur bhari
    # preset (DJ Party + Bass Boost+) par -0.8 tak chala gaya. Yani sunne
    # wale tak chhat paar kiya hua pahunch raha tha.
    #
    # Isliye limiter ko ek dB NICHE rokte hain. Encode ke baad choti jahan
    # chadhti hai, wo chadh kar bhi -2 ke andar rehti hai. Awaaz ka star
    # isse nahi girta, kyunki gain calibration limiter ke BAAD naapta hai.
    codec_headroom_db: float = 1.0

    # Isse zyada uthana ho to gaana itna dheema hai ki uthane par shor bhi
    # uthega. Us haal me thoda dheema rehne dena behtar hai.
    max_gain_db: float = 18.0

    # Itna niche laana pade to gaana bahut tez hai - ye theek hai, laate hain.
    max_cut_db: float = 24.0


@dataclass(slots=True)
class Analysis:
    """Napne ke niyam."""

    # Poora gaana napte hain - aadha nahi. ffmpeg bajane se kai guna tez
    # padhta hai, isliye 4 minute ka gaana 8-15 second me nap jata hai.
    full_scan: bool = True

    # Itne second me naap na ho to chhod dena. Gaana der se bajna bura hai,
    # bilkul na bajna usse bahut zyada bura.
    timeout_s: float = 20.0

    # Naapte waqt audio ko is rate par le aate hain. 48k Telegram ka apna
    # rate hai, isliye beech me ek resample bach jata hai.
    sample_rate: int = 48000

    # BPM nikalne ke liye itna hissa kaafi hai. Poore gaane se nikalna
    # mehenga hai aur fayda zero - tempo beech me badalta nahi.
    tempo_window_s: float = 60.0


@dataclass(slots=True)
class Softness:
    """Yahi wo hissa hai jo awaaz ko teekha hone se bachata hai.

    Zyadatar bot gaane ko tez karne ke chakkar me 2-5 kHz chadha dete hain.
    Pehle minute me acha lagta hai, dus minute me kaan dukhne lagte hain.
    Hum wahan chadhate nahi - ulta thoda dabate hain - aur chamak bahut upar
    se laate hain, jahan chubhan nahi hoti.
    """

    # 2-5 kHz chubhan ka ilaka. Yahan kabhi nahi chadhana.
    harsh_lo_hz: float = 2000.0
    harsh_hi_hz: float = 5000.0
    harsh_cut_db: float = -1.2

    # Chamak yahan se - 10 kHz ke upar "hawa" hoti hai, chubhan nahi.
    air_hz: float = 11000.0
    air_max_db: float = 2.4

    # Compressor ka attack dheema. Tez attack chot (transient) maar deta hai
    # aur gaana sapaat sunai deta hai.
    comp_attack_ms: float = 28.0
    comp_release_ms: float = 260.0
    comp_ratio: float = 2.2          # halka - kuchalna nahi hai

    # Hard clip kabhi nahi. tanh gol modta hai, kaatta nahi.
    soft_clip: bool = True


@dataclass(slots=True)
class Bass:
    """Bass ke teen star - naam ke layak."""

    # Purane engine me sirf +5.5 dB tha aur sunne me halka lagta tha.
    # asubboost asli sub paida karta hai, sirf jo hai use chadhata nahi.
    gentle_db: float = 3.5
    strong_db: float = 7.0
    monster_db: float = 11.0

    # Adaptive sub-kick - jis gaane me pehle se sub kam hai usi me zyada.
    # Jisme pehle se bharpoor hai usme chhuna hi nahi.
    kick_hz: float = 56.0
    kick_max_db: float = 3.2

    # Isse niche kuch sunai nahi deta, sirf speaker hilta hai aur jagah khati hai.
    subsonic_hz: float = 28.0

    # Niche ki awaaz dono taraf ek jaisi rakhni hai. Alag rakhne par mono me
    # bajte hi bass gayab ho jata hai - aur phone ka speaker mono hi hota hai.
    bass_mono_below_hz: float = 115.0


@dataclass(slots=True)
class Karaoke:
    """Gayak ki awaaz hatane ke niyam."""

    # Yahan se niche mono rakhte hain. Isse niche kaatne par bass bhi mar
    # jata hai - aur wahi purane karaoke ki sabse badi kami thi.
    split_hz: float = 160.0

    # Demucs ka model. 'htdemucs' sabse accha nataeeja deta hai.
    model: str = "htdemucs"

    # Ek baar me ek hi gaana alag karna. Do saath chale to bajta hua gaana
    # atakne lagta hai.
    max_jobs: int = 1

    # Server ke aadhe core se zyada nahi - baaki bot ke liye bache rehne chahiye.
    threads: int = 4


@dataclass(slots=True)
class Config:
    """Sab ek jagah. Engine isi ko leta hai."""

    targets: Targets
    analysis: Analysis
    softness: Softness
    bass: Bass
    karaoke: Karaoke

    # MongoDB ka URI yahan nahi likha jata - bulane wala apne config se deta hai.
    # Engine me kabhi koi asli URI nahi hona chahiye.
    mongo_uri: str | None = None
    mongo_db: str = "beautifulaudio"
    mongo_collection: str = "measurements"

    # Demucs ke bhaari saaman ke liye jagah. Ye venv me nahi jana chahiye,
    # warna library update hote hi sab ud jayega.
    work_dir: str = "./audio_cache"

    @classmethod
    def default(cls) -> Config:
        return cls(
            targets=Targets(),
            analysis=Analysis(),
            softness=Softness(),
            bass=Bass(),
            karaoke=Karaoke(),
        )


DEFAULT = Config.default()
