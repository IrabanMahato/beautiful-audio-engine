# How it works

## One track's journey

```
/play arrives
   |
   v
[1] MEASURE - look at the track (8-15 seconds)
   |    loudness, dynamics, spectrum, stereo, BPM, key,
   |    content (music or speech), silence, source grade
   |
   |--> already cached? then the whole step costs ~7 milliseconds
   |
   v
[2] DECIDE - work out what to apply, from the measurement
   |    how much gain, how much sub, how much air, declip or not,
   |    whether widening is allowed, how hard to compress
   |
   v
[3] CALIBRATE - measure what the chain itself does, then fix the gain
   |    (this is what turns -17.3 into -16.0)
   |
   v
[4] BUILD THE CHAIN - 17 stages, in a specific order
   |
   v
[5] NOW the assistant joins the voice chat, and starts playing immediately
   |
   v
[6] Track ends - drop the measurement from RAM, leave it in MongoDB
```

## Why the order matters

It used to be the other way around: the assistant joined the voice chat, *then*
the track was measured, *then* settings were applied. For ten to fifteen seconds
a silent bot sat in the call. People assumed it had hung and hit `/skip` — the
track was gone before it ever played.

Now measurement happens first. By the time `taiyari()` returns, there is nothing
left to do but play. So call `taiyari()` *before* joining. Called afterwards the
engine still works, but the old problem comes straight back.

## Measure once, keep forever

A track doesn't change, so neither does its measurement. Measure it once and it
goes into MongoDB. The next time the same track comes up, the measurement is
read back instead of recomputed.

```
first time  : 8-15 seconds (measurement + calibration)
second time : roughly 7 milliseconds
```

While a track is playing, its measurement stays in RAM, because that's when it
gets asked for repeatedly. When the track ends, `chhodo()` drops it from RAM —
but not from MongoDB. There it stays.

One measurement is about 535 bytes. A hundred thousand tracks is roughly 50 MB,
which is nothing for MongoDB.

## When a measurement goes stale

When the engine's way of measuring changes, old measurements become useless —
their numbers no longer mean the same thing.

"Wipe everything once a month" is the wrong answer: the very delay the cache was
built to remove comes back once a month, in every group, on every track.

So every measurement is stored with a schema version. Change the method, bump
the version, and only the measurements on the old version get recomputed. The
rest keep working.

The chain's calibration is a variation on the same idea: it is stored with a
fingerprint (a hash) of the chain it was measured through. Change one number
anywhere in the chain and the fingerprint changes, so only that calibration is
discarded — not the whole measurement.

## Two paths, two calibrations

py-tgcalls' `MediaStream` cannot take a full `filter_complex`; only `-af` works.
And `-af` cannot carry the stages that split the signal:

| Stage | full graph | `-af` (streaming) |
|---|---|---|
| mastering (EQ, compressor, limiter) | yes | yes |
| mono below 115 Hz | yes | no |
| multiband compressor | yes | no |
| dynamic EQ | yes | no |
| true (dynamic) de-esser | yes | no |

So the two paths don't have the same effect — they differ by about 1.5 dB. One
calibration used to be applied to both, which left streaming 1.5 dB quieter.
That was the old complaint: "it sounded good when the track was downloaded
first, but not when streamed directly."

Each path now stores its own measurement and computes its own gain. In
`Taiyari`, `af` is for streaming and `filter_complex` is for writing files.
