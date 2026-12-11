# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""MongoDB - naap ka asli ghar.

Yahi wo hissa hai jo poore engine ko kaam ka banata hai.

Ek gaana ek baar napa jata hai - 8 se 15 second. Uske baad wahi gaana
duniya ke kisi bhi group me baje, naap yahin se turant mil jaati hai.
Kharcha ek baar ka, fayda hamesha ka.

URI YAHAN KABHI NAHI LIKHA JATA. Bulane wala apne config se deta hai -
jaise bot apne config.MONGO_DB_URI se. Library me koi asli URI nahi hona
chahiye, na default me, na udaharan me.

RAM wali parat iske upar baithti hai: bajte waqt naap memory me rehti
hai, gaana khatam hote hi hat jati hai. MongoDB me wo waise hi padi
rehti hai.
"""

from __future__ import annotations

import time

from ..errors import BeautifulAudioError
from ..settings import DEFAULT, Config
from ..types import Measurement
from ..version import MEASUREMENT_SCHEMA
from .base import Yaad


class MongoNahiHai(BeautifulAudioError):
    """pymongo install hi nahi hai.

    Ye gadbad nahi hai - engine disk wali yaad se bhi chal jata hai.
    Isliye alag galti, taki bulane wala chupchap doosre raste par ja sake.
    """


class MongoYaad(Yaad):
    """MongoDB me naap rakhne wala.

    Connection pehli baar istemal par banta hai, banate waqt nahi. Wajah:
    engine banate waqt network ka intezar karna theek nahi - bot shuru
    hone me der lagegi aur agar Mongo abhi taiyar na ho to shuru hi nahi
    hoga.
    """

    __slots__ = ("_uri", "_db_naam", "_coll_naam", "_client", "_coll", "_mile", "_nahi_mile")

    def __init__(
        self,
        uri: str,
        *,
        db: str | None = None,
        collection: str | None = None,
        config: Config = DEFAULT,
    ) -> None:
        if not uri:
            raise MongoNahiHai("MongoDB ka URI nahi diya gaya")
        self._uri = uri
        self._db_naam = db or config.mongo_db
        self._coll_naam = collection or config.mongo_collection
        self._client = None
        self._coll = None
        self._mile = 0
        self._nahi_mile = 0

    async def _taiyar(self):
        """Connection - sirf pehli baar."""
        if self._coll is not None:
            return self._coll

        try:
            from pymongo import AsyncMongoClient
        except ImportError as e:
            raise MongoNahiHai(
                "pymongo nahi hai. Lagane ke liye:\n"
                "    venv/bin/pip install 'pymongo>=4.9'"
            ) from e

        self._client = AsyncMongoClient(self._uri)
        self._coll = self._client[self._db_naam][self._coll_naam]

        # Index - bina iske har khoj poore collection par chalti hai.
        # Lakh gaane hone par wo dheemi pad jayegi.
        #
        # create_index dobara chalane par kuch nahi karta, isliye har baar
        # bula dena surakshit hai.
        try:
            await self._coll.create_index("chaabi", unique=True)
            # Kab aakhri baar istemal hui - safai ke liye
            await self._coll.create_index("chhua")
        except Exception:
            # Index na ban paye to bhi kaam chalta hai, bas dheema.
            # Yahan rukna theek nahi - naap jama karna zaruri hai, index
            # sahulat hai.
            pass

        return self._coll

    async def lo(self, chaabi: str) -> Measurement | None:
        coll = await self._taiyar()
        doc = await coll.find_one({"chaabi": chaabi})
        if not doc:
            self._nahi_mile += 1
            return None

        naap_raw = doc.get("naap")
        if not naap_raw:
            self._nahi_mile += 1
            return None

        try:
            naap = Measurement.from_dict(naap_raw)
        except (KeyError, TypeError):
            # Dhaancha badal gaya ho to purani naap padhi nahi jayegi.
            # Use hata do - gaana dobara nap jayega.
            await self.hatao(chaabi)
            self._nahi_mile += 1
            return None

        self._mile += 1

        # Kab aakhri baar kaam aayi - safai ke liye. Fire-and-forget nahi
        # karte, kyunki wo task GC me ja sakta hai; par intezar bhi nahi
        # karte, isliye galti chupchap chhod dete hain.
        try:
            await coll.update_one({"chaabi": chaabi}, {"$set": {"chhua": time.time()}})
        except Exception:
            pass

        return naap

    async def rakho(self, chaabi: str, naap: Measurement) -> None:
        coll = await self._taiyar()
        ab = time.time()
        await coll.update_one(
            {"chaabi": chaabi},
            {
                "$set": {
                    "naap": naap.to_dict(),
                    "schema": naap.schema,
                    "chhua": ab,
                },
                "$setOnInsert": {"bana": ab},
            },
            upsert=True,
        )

    async def hatao(self, chaabi: str) -> bool:
        coll = await self._taiyar()
        r = await coll.delete_one({"chaabi": chaabi})
        return bool(r.deleted_count)

    async def ginti(self) -> int:
        coll = await self._taiyar()
        return await coll.count_documents({})

    async def purani_hatao(self, se_purani_schema: int = MEASUREMENT_SCHEMA) -> int:
        """Purane tarike se napi hui naapein hata do.

        Ye tab chalta hai jab engine ka naapne ka tarika badle. Purane
        version wale gaane dobara nap jayenge, baaki ko haath nahi lagta.

        Yahi wo cheez hai jo "har mahine sab mita do" ki jagah aayi hai -
        wo har gaane ko dobara napne par majboor karta, ye sirf unhe
        chhuta hai jinki naap sach me bekaar ho chuki hai.
        """
        coll = await self._taiyar()
        r = await coll.delete_many({"schema": {"$lt": se_purani_schema}})
        return int(r.deleted_count)

    async def bhooli_hui_hatao(self, mahine: int = 6) -> int:
        """Jo gaane itne mahine se nahi baje, unki naap hata do.

        Jagah ki fikr nahi hai (ek naap 535 byte ki hai), par database
        saaf rakhna achha hai. Jo gaane roz bajte hain wo bache rehte
        hain - sirf bhoola hua kachra nikalta hai.
        """
        coll = await self._taiyar()
        kab = time.time() - mahine * 30 * 24 * 3600
        r = await coll.delete_many({"chhua": {"$lt": kab}})
        return int(r.deleted_count)

    async def band_karo(self) -> None:
        if self._client is not None:
            try:
                await self._client.close()
            except Exception:
                pass
            self._client = None
            self._coll = None

    @property
    def hit_rate(self) -> float:
        kul = self._mile + self._nahi_mile
        return self._mile / kul if kul else 0.0

    def __repr__(self) -> str:
        return f"<MongoYaad {self._db_naam}.{self._coll_naam} hit {self.hit_rate * 100:.0f}%>"
