<div align="center">

<img src="assets/banner.svg" alt="Beautiful Audio Engine" width="100%">

[![Python](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-Apache%202.0-green.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-522%20passing-brightgreen.svg)](tests/)
[![ffmpeg](https://img.shields.io/badge/ffmpeg-required-orange.svg)](https://ffmpeg.org/)

[Getting started](docs/01-getting-started.md) ·
[How it works](docs/02-how-it-works.md) ·
[API](docs/10-api.md) ·
[Troubleshooting](docs/09-troubleshooting.md)

</div>

---

## Why this exists

Music bot audio is always "acceptable", never good.

The reason is that every track gets the same settings — whether it's quiet or
loud, dark or thin, clean or badly encoded. One setting cannot fit all of them. A
track that already has rich bass gets more bass anyway (and turns muddy), and a
track that is already crushed gets compressed anyway (and collapses further).

This engine inverts that: **it measures the track first, then builds settings
from the measurement.**

And the measurement happens **before** the assistant joins the voice chat, so it
starts playing the moment it arrives — a bot sitting silently in a call looks
like a bot that has hung.

---

## What it measures

```
$ python -m beautifulaudio napo song.mp3

=== NAAP ===
  lambai        : 215.4s
  awaaz         : -21.3 LUFS (nishana -16)
  true peak     : -0.8 dBTP (chhat -2)
  upar-niche    : LRA 9.4  <- 8 se upar, sthir karna padega
  crest         : 11.2 dB
  rang          : centroid 2184 Hz, sub 0.8%, hawa 0.09%
  source        : 16.2 kHz tak (acha, 94/100)
  stereo        : width 0.31, correlation 0.68
  raftaar       : 128.0 BPM
  sur           : A minor (Camelot 8A)
  kya hai       : music

=== KYA KIYA, AUR KYUN ===
  - +4.8 dB (chain ka asar naap kar - andaza +5.3 dB tha)
  - source ka darja: acha (94/100)
  - sub-kick +3.1 dB (sub kam tha)
  - hawa +1.2 dB 11 kHz par
  - sthir kiya (LRA 9.4, 8 se upar)
  - de-essing lagai (gaana chamakdaar hai)
```

Every decision is stored with its reason. When something sounds off, that's where
you find out why the engine did what it did — no guessing required.

> **A note on language.** The engine's own output, its API names and its code
> comments are written in Romanised Hindi, because that is how this codebase is
> maintained. The documentation you are reading is in English. Both are
> deliberate.

---

## Measured results

These numbers come from the test suite, not from estimates. Each one has a test
behind it in `tests/integration/`.

| Property | Result |
|---|---|
| Loudness target | −34.1 → **−16.3 LUFS** (target −16) |
| True peak, **after** Opus encoding | **−2.6 dBTP** (ceiling −2) |
| Harsh band (2-5 kHz) | **−0.08 dB** — effectively untouched |
| Bass (40-150 Hz) | **−0.3 dB** — preserved |
| Crest (any crushing?) | 16.0 → **15.2 dB** |
| Streaming vs file difference | **0.47 dB** (was 1.5 dB) |
| Full measurement, 4-minute track | about **13 seconds** |
| Same track, second time | about **7 milliseconds** |
| BPM across 15 tempos | **12/15 exact**, 15/15 octave-tolerant |
| Karaoke — vocal removed | **88%** |
| Karaoke — bass kept | **82%** (the old method kept 0%) |
| One stored measurement | **535 bytes** |

---

## Usage

### Install on a server (into a bot)

```bash
cd /root/your-bot           # your bot's folder
source venv/bin/activate    # your bot's venv
pip install git+https://github.com/IrabanMahato/beautiful-audio-engine.git
```

It lands in `venv/lib/python3.12/site-packages/beautifulaudio/` — nothing is
added to your project folder, so updating the engine never touches your own
code.

That command installs whatever is on `main` right now, which moves. For a bot
that has to keep running, pin a release instead:

```bash
pip install git+https://github.com/IrabanMahato/beautiful-audio-engine.git@v0.1.0
```

`@v0.1.0` points at a tag, and a tag never changes. Your bot keeps the exact
code it was tested against until you decide to move it. Releases are listed at
[releases](https://github.com/IrabanMahato/beautiful-audio-engine/releases), and
what changed in each one is in [CHANGELOG.md](CHANGELOG.md).

With AI karaoke as well (pulls in torch, roughly 2 GB):

```bash
pip install "beautifulaudio[separation] @ git+https://github.com/IrabanMahato/beautiful-audio-engine.git@v0.1.0"
```

Once, right after installing:

```bash
python -m beautifulaudio jaanch
```

### Updating

```bash
# move to a newer release
pip install --force-reinstall git+https://github.com/IrabanMahato/beautiful-audio-engine.git@v0.2.0

# or stay on the latest commit of main
pip install --upgrade --force-reinstall git+https://github.com/IrabanMahato/beautiful-audio-engine.git
```

`--force-reinstall` is not optional here. Installing from git, pip compares
version numbers, sees `0.1.0` against `0.1.0`, decides nothing has changed and
reports *"already satisfied"* — even when the code behind the tag is different.
That is a long afternoon lost to a bug you already fixed.

Read [CHANGELOG.md](CHANGELOG.md) before moving, then run
`python -m beautifulaudio jaanch` after, and restart the bot.

### Install on your own machine

<img src="assets/install.svg" alt="Local installation" width="100%">

For working on the engine itself, rather than using it from a bot.

**1. ffmpeg** — needed on every platform, and it does not come from pip:

| System | Command |
|---|---|
| Ubuntu / Debian | `sudo apt update && sudo apt install -y ffmpeg` |
| macOS | `brew install ffmpeg` |
| Windows | `winget install Gyan.FFmpeg` (then reopen the terminal) |
| Arch | `sudo pacman -S ffmpeg` |

Check it:

```bash
ffmpeg -version
ffprobe -version
```

**2. Clone and install:**

```bash
git clone https://github.com/IrabanMahato/beautiful-audio-engine.git
cd beautiful-audio-engine

python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -e ".[dev]"
```

`-e` installs it in editable mode: edit a file in `beautifulaudio/` and the
change takes effect immediately, with no reinstall.

**3. Check the setup:**

```bash
python -m beautifulaudio jaanch
```

If every required filter is present, the banner appears and setup is done.

**4. Run the tests:**

```bash
python -m pytest tests -q              # everything (about 2 minutes)
python -m pytest tests/unit -q         # just the fast ones (about 25 seconds)
python -m pytest -m "not dheema" -q    # skip the ffmpeg-heavy ones
```

pytest-asyncio is not needed — `tests/conftest.py` carries a small hook that
runs the async tests.

**5. Try it on a real track:**

```bash
python -m beautifulaudio napo some-song.mp3
python -m beautifulaudio banao some-song.mp3 -o new.opus --check
```

Test audio is generated rather than shipped. To produce a few files to
experiment with:

```bash
python tests/fixtures/make_audio.py .
```

### In a bot

```python
from beautifulaudio import Engine

# at bot start - once
eng = Engine(mongo_uri=config.MONGO_DB_URI)
await eng.taiyar_ho_jao()

# per track - BEFORE JOINING THE VOICE CHAT
chaabi = Engine.video_chaabi(video_id)
t = await eng.taiyari(url, chaabi=chaabi)

# now let the assistant join, and play immediately
await pytgcalls.play(
    chat_id,
    MediaStream(url, ffmpeg_parameters=f"-af {t.af}"),
)

# track ends
eng.chhodo(chaabi)
```

That's all of it. The engine handles the rest.

### Effects and presets

```python
t = await eng.taiyari(url, chaabi=k, bass_level="monster")
t = await eng.taiyari(url, chaabi=k, effects=["bass", "reverb"])
t = await eng.taiyari(url, chaabi=k, preset="party")
```

### From the terminal

```bash
python -m beautifulaudio jaanch                        # what ffmpeg has
python -m beautifulaudio napo song.mp3                 # inspect a track
python -m beautifulaudio chain song.mp3                # what would be applied
python -m beautifulaudio banao song.mp3 -o new.opus --check
python -m beautifulaudio milao old.mp3 new.opus        # before/after
python -m beautifulaudio effects                       # every effect
```

---

## Notable details

**Adaptive sub-kick.** The sub is added based on the track's own bass. A track
that already has plenty gets none, because adding more only makes it muddy.

**True-peak limiter, 4x oversampled.** `alimiter` only sees peaks that land on a
sample. The peak between two samples appears once the signal is encoded to Opus —
which is why limiting at −2.0 still produced a real peak of −1.5. Oversampling
catches those too.

**Codec headroom.** The ceiling is −2 dBTP, but the limiter stops at −3. Opus
encoding raises the peak by itself (measured at −1.5, and up to −0.8 on a heavy
preset). The ceiling has to hold for the listener, not for the limiter.

**Calibration.** The chain is run at gain = 0 and measured, and whatever is
missing becomes the gain. This is what turns −17.3 into −16.0. One cost, cached
afterwards.

**A separate calibration per path.** `-af` (streaming) cannot carry the stages
that split the signal. One calibration used to serve both, leaving streaming
1.5 dB quieter — that was the old complaint about downloaded tracks sounding
better than streamed ones.

**Source grading.** A single 0-100 number. Below 55, the brightening stages switch
themselves off, because on a poor source they don't brighten the music — they
brighten its noise.

**Beat-matched crossfades.** When blending two tracks the crossfade length is a
whole number of beats, and the next track's tempo is matched within 6%. Key is
considered too (the Camelot wheel): when the keys fit the blend runs longer, when
they clash it gets out quickly.

**Karaoke that keeps the bass.** Split at 160 Hz; the lower half is left alone.
The old method subtracted the entire mid signal — taking the kick and bass along
with the vocal.

---

## Layout

```
beautifulaudio/
├── analysis/     measuring a track (10 files)
├── chain/        the mastering chain - 17 stages (19 files)
├── studio/       17 effects, 7 presets (11 files)
├── vocals/       karaoke - fast and AI (5 files)
├── mix/          work between two tracks (5 files)
├── memory/       storing measurements - RAM and MongoDB (7 files)
├── report/       what was done, and why (4 files)
├── ffmpeg/       the layer that talks to ffmpeg (6 files)
├── cli/          terminal tooling (3 files)
├── banner.py     the completion banner you see in the terminal
├── engine.py     the conductor - the only thing a bot talks to
├── types.py      measurement and decision structures
├── settings.py   every number, each with its reason
└── errors.py     errors - all from one root
```

**80 files**, **522 tests**.

---

## Requirements

| What | Required? |
|---|---|
| Python 3.11+ | yes |
| ffmpeg + ffprobe | yes |
| numpy | yes |
| pymongo | no — without it, measurements are cached to disk |
| demucs + torch | no — only for AI karaoke |

---

## What building this taught

Of the significant bugs found in this project, **not one** was caught by an
ffmpeg error. ffmpeg exited 0 every time:

- Nightcore, Slowed and Vaporwave did nothing at all — `atempo` was cancelling
  `asetrate`. Caught by measuring **duration**.
- DJ Special's sweeps never ran — the `asendcmd` target was incomplete. Caught by
  **comparing spectra** before and after.
- The bass had a notch at 115 Hz — a two-pole crossover. Measurement showed
  energy in 60-250 Hz had **dropped 9.64%**.
- The harsh band was running **+2.3 dB hotter** — from splitting into three bands
  at once. The filter meant to reduce harshness was adding it.
- Monster bass **never played at all** — `asubboost` was being given wet=1.30
  when the valid range stops at 1.0.

That is why every change in this library ships with a test that **measures the
result**, rather than checking that the filter ran. The full list is in
[CHANGELOG.md](CHANGELOG.md).

---

## Support

<div align="center">

[![Channel](https://img.shields.io/badge/Updates-Channel-blue?logo=telegram)](https://t.me/Shreyansh_bot1)
[![Support](https://img.shields.io/badge/Support-Group-blue?logo=telegram)](https://t.me/Shreyansh_bot2)

</div>

---

## License

Apache-2.0. Full text in [LICENSE](LICENSE), attribution terms in
[NOTICE](NOTICE).

The short version: this code is yours to use — run it, change it, redistribute
it, build it into your own project. Three conditions:

1. Keep the licence and the NOTICE file with it
2. Mark any file you change as changed
3. Don't use the project's name for your own work — pick your own

<div align="center">

**Built by [Iraban Mahato](https://github.com/IrabanMahato)**

Bengal Coding Studio

Purulia, West Bengal

</div>
