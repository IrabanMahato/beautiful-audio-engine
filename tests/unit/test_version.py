# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""Version aur schema ki jaanch.

Chhoti si file hai, par ek asli khatra rokti hai: schema ka number ghalti
se ghat jaye to poore MongoDB ki naapein ek jhatke me bekaar maan li
jayengi aur har gaana dobara napega.
"""

from __future__ import annotations

import beautifulaudio
from beautifulaudio import version
from beautifulaudio.memory import schema


def test_version_dikhta_hai():
    assert beautifulaudio.__version__ == version.__version__
    assert version.__version__.count(".") >= 2


def test_schema_ginti_se_shuru():
    assert isinstance(version.MEASUREMENT_SCHEMA, int)
    assert version.MEASUREMENT_SCHEMA >= 1


def test_har_schema_ka_itihaas_likha_hai():
    """Jo version chal raha hai, uska itihaas me zikr hona chahiye.

    Iske bina chhe mahine baad koi nahi bata payega ki version 3 me kya
    badla tha - aur yahi baat schema.py ke hone ka matlab hai.
    """
    assert version.MEASUREMENT_SCHEMA in schema.ITIHAAS
    for n in range(1, version.MEASUREMENT_SCHEMA + 1):
        assert n in schema.ITIHAAS, f"v{n} ka itihaas nahi likha"
        assert schema.ITIHAAS[n].strip()


def test_ab_ka_version():
    assert schema.ab_ka_version() == version.MEASUREMENT_SCHEMA
    assert "v1" in schema.itihaas()
