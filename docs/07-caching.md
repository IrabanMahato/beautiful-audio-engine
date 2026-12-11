# Caching - storing measurements

## Two layers

```
       lo(chaabi)
           |
           v
   +---------------+
   |   RAM (LRU)   |  ← 400 measurements, for the playing track
   +---------------+
           | not found
           v
   +---------------+
   | MongoDB / disk|  ← permanent
   +---------------+
```

While a track plays, its measurement is needed repeatedly — to build the chain,
to render the report, to level-match the next track. Going to MongoDB each time
is pointless: it's a network round trip for an answer that doesn't change.

When the track ends, `chhodo()` drops it from RAM. **Not** from MongoDB — it
stays there.

```python
eng.chhodo(chaabi)          # drop from RAM, keep it stored
await eng.bhool_jao(chaabi) # remove entirely (when the measurement is wrong)
```

## The MongoDB URI

No real URI is ever written in this library — not in a config, not in a default.
It comes from the caller:

```python
eng = Engine(mongo_uri=config.MONGO_DB_URI)
```

Without a URI the engine doesn't stop; measurements go to disk instead
(`work_dir/naap/`). Less elegant, but it works — which is why the library runs
fully without MongoDB.

## Cache keys

How the key is built matters more than anything else here.

**Building a key from the URL is the classic mistake.** A YouTube URL carries a
token and an expiry, so it changes every time — and then the same track is
measured over and over, and the cache buys you nothing.

```python
Engine.video_chaabi("dQw4w9WgXcQ")        # from the video id - correct
Engine.file_chaabi(path, size, mtime)     # for files - all three
```

All three for a file, so that if the file changes while keeping its name, the key
changes too and the track is remeasured.

## Versioning

When the engine's way of measuring changes, old measurements become useless.

"Wipe everything once a month" is the wrong answer: the very delay the cache was
built to remove returns once a month, in every group, on every track.

So every measurement carries a schema version. Change the method, bump the
version, and only the old ones get recomputed.

When to bump:
- something new is measured (key, for example)
- an existing measurement changes meaning
- a wrong number is corrected

When **not** to bump:
- the chain changes (that affects decisions, not measurements)
- a new effect is added

## Calibration is handled separately

One more thing is stored alongside the measurement: the result of running the
chain at gain = 0. That depends on the chain, so it goes stale when the chain
changes.

That doesn't bump the version. Instead, it is stored with a **fingerprint** of
the chain — a hash of the whole chain string. Change one number anywhere and the
fingerprint changes, so only that calibration is discarded; the rest of the
measurement keeps working.

This beats bumping a version by hand, because there's nothing to forget. The
limiter ceiling was once lowered by a dB and the stored calibration was left
behind exactly that way.

## Size

One measurement is about 535 bytes.

| Tracks | Space |
|---|---|
| 1,000 | ~0.5 MB |
| 100,000 | ~50 MB |
| 1,000,000 | ~500 MB |

So even millions of tracks are not a burden on MongoDB.
