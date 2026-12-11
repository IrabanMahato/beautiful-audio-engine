# Getting started

Read this one first. The rest of the docs assume you have.

## Requirements

| What | Version | Required? |
|---|---|---|
| Python | 3.11 or newer | yes |
| ffmpeg + ffprobe | any ordinary build | yes |
| numpy | 1.24 or newer | yes |
| pymongo | 4.6 or newer | no — without it, measurements are cached to disk |
| demucs + torch | any | no — only for AI karaoke |

ffmpeg is already present almost everywhere. There's a check for it below.

## Install

```bash
pip install git+https://github.com/IrabanMahato/beautiful-audio-engine.git
```

From inside a bot:

```bash
cd /root/your-bot           # your bot's folder
source venv/bin/activate    # your bot's venv
pip install git+https://github.com/IrabanMahato/beautiful-audio-engine.git
```

It lands in `venv/lib/python3.12/site-packages/beautifulaudio/` — nothing is
added to your project folder. Your bot's code and the engine's code stay
separate, so updating the engine never touches your own files.

### Pin a version

Both commands above install whatever is on `main` at that moment, and `main`
moves. On a bot that has to keep running, pin a release instead:

```bash
pip install git+https://github.com/IrabanMahato/beautiful-audio-engine.git@v0.1.0
```

A tag never changes, so the bot keeps the exact code it was tested against. To
move to a newer release later, run the same command with the new tag — read
[CHANGELOG.md](../CHANGELOG.md) first to see what changed.

If you also want AI karaoke:

```bash
pip install "beautifulaudio[separation] @ git+https://github.com/IrabanMahato/beautiful-audio-engine.git"
```

That pulls in torch, roughly 2 GB. Decide whether you actually need it first.

## Updating

```bash
# move to a newer release
pip install --force-reinstall git+https://github.com/IrabanMahato/beautiful-audio-engine.git@v0.2.0

# or stay on the latest commit of main
pip install --upgrade --force-reinstall git+https://github.com/IrabanMahato/beautiful-audio-engine.git
```

`--force-reinstall` is the part people miss. Installing from git, pip has only
the version number to go on — it sees `0.1.0` against `0.1.0`, decides nothing
has changed, and reports *"already satisfied"*. The code behind a tag can be
entirely different and pip will still skip it. Without that flag you can spend
an afternoon chasing a bug you already fixed.

After updating:

```bash
python -m beautifulaudio jaanch     # ffmpeg still complete? version line correct?
```

Then restart the bot. The engine probes ffmpeg once at startup, so a running
process keeps the old picture.

Read [CHANGELOG.md](../CHANGELOG.md) before moving between releases. If an
update breaks something, going back is the same command with the old tag —
that is what pinning buys you.

## First check

Right after installing, before anything else:

```bash
python -m beautifulaudio jaanch
```

This reports which filters your server's ffmpeg actually has. Every distro
builds ffmpeg a little differently. The engine knows how to fall back, but only
if it knows what's missing.

The output ends with the banner, which is how you know setup is complete:

```
ZARURI:
  [OK] loudnorm
  [OK] alimiter
  ...

sab zaruri filter maujood hain.

 ╔╗ ╔═╗╔═╗╦ ╦╔╦╗╦╔═╗╦ ╦╦    ╔═╗╦ ╦╔╦╗╦╔═╗  ╔═╗╔╗╔╔═╗╦╔╗╔╔═╗
 ╠╩╗║╣ ╠═╣║ ║ ║ ║╠╣ ║ ║║    ╠═╣║ ║║║║║║ ║  ║╣ ║║║║ ╦║║║║║╣
 ╚═╝╚═╝╩ ╩╚═╝ ╩ ╩╚  ╚═╝╩═╝  ╩ ╩╚═╝═╩╝╩╚═╝  ╚═╝╝╚╝╚═╝╩╝╚╝╚═╝
 v0.1.0  ·  Iraban Mahato  ·  2026
 github.com/IrabanMahato/beautiful-audio-engine
 [BAE] setup complete · ffmpeg 7.1.2 · 318 filters · all present
```

If a required filter is missing, the engine still runs but not at full
capability — and the last line says `setup incomplete` instead, with the
number missing. In that case, replace ffmpeg with a newer build.

The same banner appears after a file is produced, and once when the engine
starts inside a bot — so `pm2 logs` shows which version is running and
whether ffmpeg is complete. `BAE_NO_BANNER=1` turns it off, and it never
appears with `--json`.

## First track

```bash
python -m beautifulaudio napo some-song.mp3
```

This changes nothing — it only reports how the engine sees that track: LUFS,
true peak, BPM, key, source grade, and every decision the chain would make.

To actually process a file:

```bash
python -m beautifulaudio banao some-song.mp3 -o new.opus --check
```

`--check` is optional but recommended: it measures the result *after* writing it.
"It produced a file" and "it produced a good file" are two different claims.

## Wiring it into a bot

Three lines of setup:

```python
from beautifulaudio import Engine

eng = Engine(mongo_uri=config.MONGO_DB_URI)      # once, at bot start
await eng.taiyar_ho_jao()                        # probe ffmpeg
```

No MongoDB? Leave it out. Measurements are then cached to disk, and everything
else works exactly the same:

```python
eng = Engine()
```

MongoDB is worth adding later, when the bot runs on more than one server and
you want them to share what has already been measured. Details in
[07-caching.md](07-caching.md).

Then, per track:

```python
t = await eng.taiyari(url, chaabi=Engine.video_chaabi(video_id))
# ... now send the assistant into the voice chat ...
await pytgcalls.play(chat_id, MediaStream(url, audio_parameters=...,
                                          ffmpeg_parameters=f"-af {t.af}"))
# ... track ends ...
eng.chhodo(Engine.video_chaabi(video_id))
```

**Order matters**: call `taiyari()` *before* joining the voice chat. The full
reasoning is in [02-how-it-works.md](02-how-it-works.md).

## When something goes wrong

[09-troubleshooting.md](09-troubleshooting.md) covers it: ffmpeg not found,
filters missing, audio still quiet, karaoke leaving the vocal in, the cache not
being hit, MongoDB refusing to connect. Each entry says how to confirm the
cause before changing anything — guessing at audio problems wastes more time
than measuring them.

## Where to go next

| You want to | Read |
|---|---|
| Understand the order of operations | [02-how-it-works.md](02-how-it-works.md) |
| Know what each measurement means | [03-measurement.md](03-measurement.md) |
| See all 17 chain stages | [04-chain.md](04-chain.md) |
| Use effects and presets | [05-effects.md](05-effects.md) |
| Set up karaoke | [06-karaoke.md](06-karaoke.md) |
| Tune or share the cache | [07-caching.md](07-caching.md) |
| Blend two tracks | [08-mixing.md](08-mixing.md) |
| Look up a function | [10-api.md](10-api.md) |
