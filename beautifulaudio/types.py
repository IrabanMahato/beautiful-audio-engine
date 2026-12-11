# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Engine ke andar jo cheezein idhar-udhar jati hain, unke dhaanche.

Sabse zaruri Measurement hai. Wo ek gaane ke bare me sab kuch jaanta hai, aur
wahi MongoDB me jama hota hai. Gaana ek baar napa, ye ban gaya, phir hamesha
ke liye - kyunki gaana to badalta nahi.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from .version import MEASUREMENT_SCHEMA


@dataclass(slots=True)
class Loudness:
    """Kitni tez hai - teen tarike se."""

    integrated: float          # LUFS - poore gaane ka ausat, jo kaan mehsoos karta hai
    true_peak: float           # dBTP - sabse unchi choti, do sample ke beech wali bhi
    lra: float                 # kitna upar-niche - 1 matlab sapaat, 20 matlab bahut
    threshold: float = -70.0   # ebur128 ne kis se niche ko chup maana
    offset: float = 0.0        # loudnorm ka apna sudhaar


@dataclass(slots=True)
class Dynamics:
    """Gaana saans le raha hai ya pehle se kuchla hua hai."""

    crest_db: float            # choti aur ausat ka antar. kam = pehle se kuchla hua
    clipped_pct: float         # kitne sample chhat se takra rahe hain
    dc_offset: float           # awaaz ka kendra shunya se hata hua to nahi


@dataclass(slots=True)
class Spectrum:
    """Gaana bhaari hai ya chamakdaar."""

    centroid_hz: float         # awaaz ka wazan kis taraf hai
    sub_energy: float          # 60 Hz se niche kitna hai (0 se 1)
    air_energy: float          # 10 kHz se upar kitna hai
    bandwidth_hz: float        # source me asli awaaz kahan tak hai


@dataclass(slots=True)
class StereoInfo:
    """Stereo asli hai ya naam ka."""

    correlation: float         # 1 = dono taraf ek jaisa, 0 = chauda, -1 = ulti phase
    width: float               # side aur mid ka anupat
    is_fake_stereo: bool       # dono channel bilkul ek jaise to stereo ka koi matlab nahi


@dataclass(slots=True)
class Measurement:
    """Ek gaane ke bare me jo kuch engine jaanta hai.

    Yahi MongoDB me jata hai. Ek gaane ka ye dhaancha lagbhag 200 byte ka
    hota hai, isliye laakhon gaane bhi bojh nahi bante.
    """

    duration: float
    sample_rate: int
    channels: int

    loudness: Loudness
    dynamics: Dynamics
    spectrum: Spectrum
    stereo: StereoInfo

    bpm: float | None = None
    key: str | None = None             # jaise "A minor"
    content: str | None = None         # music / speech / mixed
    lead_silence: float = 0.0          # shuruaat me kitni chuppi
    tail_silence: float = 0.0

    # Chain ko gain=0 par chala kar jo naap mili. Ye bhi gaane ki hi naap
    # hai - "is gaane par hamari chain kitna badalti hai" - isliye yahin
    # rakhi hai aur yahin se MongoDB me jati hai. Dubara naapne ki zarurat
    # nahi padti, aur yahi do number -17.3 ko -16.0 banate hain.
    #
    # Ye sirf is schema ke liye sach hain. Setting badalne par chain badal
    # jati hai aur ye number jhoothe ho jate hain - isliye MEASUREMENT_SCHEMA
    # badalna tab zaruri hai (memory/schema.py me ITIHAAS dekho).
    # Do jodi isliye hain ki do raaste hain, aur dono ka asar alag hai:
    #
    #   chain_*   - poora graph (filter_complex). Isme wo hisse bhi hain jo
    #               awaaz baantte hain - multiband, dynamic EQ, 115 Hz se
    #               niche mono.
    #   seedha_*  - seedhi maala (-af), jo py-tgcalls se stream hoti hai.
    #               Isme baantne wale hisse nahi chalte.
    #
    # Pehle sirf ek jodi thi aur dono raaston par wahi lagti thi. Jaanch me
    # pakda gaya ki streaming -18.1 LUFS par aa rahi thi jabki file -16.6
    # par - poore 1.5 dB ka farak, kyunki calibration us chain ki hui thi
    # jo stream me chalti hi nahi. Yahi wo purani shikayat thi ki "download
    # karke bajane par awaaz acchi aati thi, seedha stream karne par nahi".
    #
    # Saath me us chain ki pehchan bhi likhte hain (chain_id / seedha_id).
    # Chain badalne par pehchan badal jaati hai aur ye naap apne aap bekaar
    # maan li jaati hai - sirf ye, poori naap nahi. Isse haath se version
    # badhane ki zarurat nahi padti, aur chain sudharne par purani
    # calibration chupke se galat jawab nahi deti.
    chain_lufs: float | None = None
    chain_peak: float | None = None
    chain_id: str | None = None
    seedha_lufs: float | None = None
    seedha_peak: float | None = None
    seedha_id: str | None = None

    schema: int = MEASUREMENT_SCHEMA
    source: str | None = None          # kis cheez se napa gaya, sirf yaad ke liye

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> Measurement:
        return cls(
            duration=raw["duration"],
            sample_rate=raw["sample_rate"],
            channels=raw["channels"],
            loudness=Loudness(**raw["loudness"]),
            dynamics=Dynamics(**raw["dynamics"]),
            spectrum=Spectrum(**raw["spectrum"]),
            stereo=StereoInfo(**raw["stereo"]),
            bpm=raw.get("bpm"),
            key=raw.get("key"),
            content=raw.get("content"),
            lead_silence=raw.get("lead_silence", 0.0),
            tail_silence=raw.get("tail_silence", 0.0),
            chain_lufs=raw.get("chain_lufs"),
            chain_peak=raw.get("chain_peak"),
            chain_id=raw.get("chain_id"),
            seedha_lufs=raw.get("seedha_lufs"),
            seedha_peak=raw.get("seedha_peak"),
            seedha_id=raw.get("seedha_id"),
            schema=raw.get("schema", 0),
            source=raw.get("source"),
        )

    @property
    def is_stale(self) -> bool:
        """Purane tarike se napa hua hai - dobara napna chahiye."""
        return self.schema < MEASUREMENT_SCHEMA

    @property
    def is_squashed(self) -> bool:
        """Pehle se kuchla hua gaana. Ise aur kuchlna nuksaan karta hai."""
        return self.dynamics.crest_db < 8.0

    @property
    def is_wild(self) -> bool:
        """Bahut upar-niche jata hai - sunne wale ko baar-baar volume chhuna padta hai.

        EBU kehta hai ki prasaaran ke liye LRA 8 se niche rehna chahiye. Usse
        upar wale gaane ko sthir karna padta hai.
        """
        return self.loudness.lra > 8.0


@dataclass(slots=True)
class Profile:
    """Naap dekhkar jo faisle liye gaye - yani kya-kya lagana hai.

    Ye MongoDB me nahi jata. Jaanbujh kar - naap gaane ki apni cheez hai
    aur hamesha wahi rehti hai, par faisle hamare hain aur kal badal sakte
    hain. Dono ko ek saath jama karne par, setting badalte hi saara jama
    kiya hua data bekaar ho jata.
    """

    gain_db: float = 0.0
    kick_db: float = 0.0
    needs_declip: bool = False
    needs_stabilize: bool = False
    needs_denoise: bool = False
    deess_db: float = 0.0
    air_db: float = 0.0

    # Source ke darje se nikle faisle (analysis/quality.py)
    quality: float = 100.0
    allow_exciter: bool = True
    allow_wide: bool = True
    compress_guna: float = 1.0

    # Shuru-ant ki chuppi kitni kaatni hai (analysis/silence.py)
    trim_lead: float = 0.0
    trim_tail: float = 0.0

    notes: list[str] = field(default_factory=list)   # kyun kya kiya, insaan ke liye
