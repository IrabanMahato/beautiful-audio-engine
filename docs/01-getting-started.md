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
