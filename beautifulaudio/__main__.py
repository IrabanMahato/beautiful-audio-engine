# Copyright (c) 2026 Iraban Mahato
# SPDX-License-Identifier: Apache-2.0
"""`python -m beautifulaudio` ka darwaza.

Asli kaam cli/ me hai. Ye file sirf isliye hai ki python package ko
seedha chalane par uske andar ka __main__ dhoondhta hai, aur cli/__main__
usse ek star neeche hai.
"""

from __future__ import annotations

from .cli.__main__ import main

if __name__ == "__main__":
    raise SystemExit(main())
