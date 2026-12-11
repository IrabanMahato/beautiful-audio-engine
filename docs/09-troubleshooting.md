# Common problems

## "ffmpeg doesn't have that filter"

```bash
python -m beautifulaudio jaanch
```

If a required filter is missing the engine still runs, but not at full
capability. Ordinary Ubuntu/Debian builds have everything:

```bash
apt update && apt install -y ffmpeg
ffmpeg -version
```

Filters like `asubboost`, `stereotools` and `aexciter` are occasionally absent.
The engine falls back without them (plain EQ instead), but the result isn't as
good.

## "It sounds too quiet"

Three possible reasons:

1. **The track itself was quiet and the gain limit kicked in.** Run `napo` — if
   it says `gain 18 dB par roka`, the track was so quiet that lifting it further
   would have lifted the noise with it.

2. **Inverted phase.** Check `correlation` in `napo`. Below zero the two channels
   are cancelling each other, and on a phone's mono speaker the sound nearly
   disappears. The engine detects this and reduces the side signal, but some loss
   remains.

3. **Stale calibration.** If the chain was edited by hand and the measurement is
   old, clear it with `bhool_jao(chaabi)` and run again. (The fingerprint
   normally handles this automatically.)

## "It sounds distorted"

Check `clipped_pct` in `napo`. If more than 1% of samples are already at the
ceiling in the source, the waveform was torn before it arrived — that doesn't
come back. The engine applies `adeclip`, which softens it, but not completely.

If the source is clean and the output is distorted, that's a bug — compare them:

```bash
python -m beautifulaudio milao original.mp3 new.opus
```

## "The bass seems weak"

Check `sub` in `napo` first. The engine applies an adaptive sub-kick: a track
that already has plenty gets none, because adding more only makes it muddy.

For more bass, ask for a boost:

```python
t = await eng.taiyari(url, chaabi=k, bass_level="monster")
```

Three levels: `gentle`, `strong`, `monster`.

## "Tracks take too long to start"

The first time, every track costs 8-15 seconds — that's the measurement. The
second time it's about 7 milliseconds.

If it's slow every time, measurements aren't being cached. Two reasons:

1. **No cache key was passed.** Without one, nothing is stored.
2. **The key was built from the URL.** A YouTube URL changes every time, so the
   key changes with it and the cache never hits. Build it from the video id.

To check:

```python
print(await eng.kitni_yaad())      # how many measurements are stored
```

## "The same track keeps getting measured"

Same as above — check the key. Also check whether the measurement is being
treated as stale:

```python
from beautifulaudio.memory import schema
print(schema.kyun_purani(naap))
```

## "Karaoke kills the audio"

Karaoke can't work on a fake-stereo track, where the mid signal is the whole
track. The engine refuses up front:

```python
ho_sakta, wajah = quick.ho_sakta_hai(naap)
```

Those tracks need the AI path (`vocals/neural.py`), which does real separation.

## "Streaming sounds worse than the file"

It shouldn't — each path has its own calibration. To see it:

```python
t = await eng.taiyari(url, chaabi=k)
print(t.faisla.gain_db, t.faisla_file.gain_db)   # the two should differ
```

If they're identical, calibration didn't run (check whether `napo` reports
`calibration nahi ho payi`).

## "The server is getting slow"

Measurement costs CPU (eight ffmpeg processes at once). On a slow server:

```python
m, *_ = await eng.naapo(url, chaabi=k, with_tempo=False, with_key=False)
```

AI karaoke is the heaviest thing here — 30-60 seconds and a full CPU per track.
You can lower the queue limit.

## When nothing makes sense

```bash
python -m beautifulaudio napo that-track.mp3     # how the engine sees it
python -m beautifulaudio chain that-track.mp3    # what gets applied, and why
python -m beautifulaudio banao that-track.mp3 -o test.opus --check
```

The third is the most useful: it measures the result *after* writing it. If you
see `CHETAWANI: naap me koi farak nahi mila`, the chain ran but had no effect on
the audio — something is broken.
