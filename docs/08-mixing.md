# Mixing - working between two tracks

Every other folder works on one track. This one works *between* two — and all of
it rests on BPM and key. Bots that don't measure can't do any of this; they get a
plain fade.

## Beat-matched crossfade

In an **ordinary crossfade** the old track fades down while the new one fades up.
It sounds acceptable, but the two tracks' beats don't line up — two different
pulses run at once and the ear gets confused. DJs call it a train wreck.

A **real DJ** matches the tempo first, then starts the blend at a point where
both beats land together.

Three things happen here:

1. **Match the next track's tempo** — but never by more than 6%. Beyond that the
   pitch shifts audibly and the track stops sounding like itself. Real DJs stop
   around there too.

2. **Level-match** — from both measurements.

3. **Make the crossfade LENGTH a whole number of beats** — 8 or 16. This matters
   most and costs the least.

```python
from beautifulaudio.mix import crossfade

fc, notes = crossfade.filter_banao(current_naap, next_naap)
# needs two inputs: [0:a] the playing track, [1:a] the next one
# the result arrives on [mixed]
```

Half and double tempo match too — a 70 BPM track can blend with a 140 BPM one,
just on every other beat.

The fade curve is `qsin`, not `tri`. Two straight lines summed leave a 6 dB dip
in the middle — the blend goes quiet right where both tracks are playing.

## Key compatibility - the Camelot wheel

Matching beats is half the job. The other half is key.

Two tracks can be perfectly in time and still clash. A minor against C# minor
sounds like someone singing out of tune. The ear can't name the reason; it just
dislikes it.

DJs lay the keys out on a wheel, 1 to 12, with A for minor and B for major:

| Relationship | Fit |
|---|---|
| same key (8A → 8A) | safest |
| its partner (8A → 8B) | very good — relative major/minor |
| one step away (8A → 7A/9A) | very good |
| two steps (8A → 10A) | workable |
| far (8A → 2A) | grates |

Nobody invented this wheel — it is the circle of fifths, unchanged in music for
two thousand years. Camelot just puts easy numbers on it.

**One thing worth knowing**: two keys that look close in pitch can be far apart on
the wheel. G# minor (1A) and A minor (8A) look a semitone apart, but they sit
five steps apart on the wheel — and they clash. That's the mistake people make
by comparing pitch.

```python
from beautifulaudio.mix import harmonic

harmonic.mel("A minor", "C major")        # 0.90 - partners
harmonic.dost("A minor")                  # which keys will sit well
harmonic.best_agla(current, candidates)   # for playlists
```

When the keys fit, the crossfade gets longer (16 beats); when they clash, shorter
(4 beats) — get out quickly, clash less. That's what a real DJ does too.

## Level matching (`mix/gain.py`)

One track ends, the next starts — and it's suddenly much louder. The listener has
to reach for the volume. In a group of twenty, twenty people do.

That's already solved: every track arrives at -16 LUFS. But sometimes there is no
measurement (a new track, or one where measuring hit the limit), and this is
where it earns its place.

A difference under 0.8 dB is ignored — the ear doesn't catch it. And corrections
never exceed 6 dB: a gap that large usually means the measurement itself was
wrong.

## Beat repeat (`mix/loop.py`)

The hands-on DJ tricks — holding one beat and repeating it, repeating a fraction
of a beat (a stutter), or running a slice backwards.

```python
from beautifulaudio.mix import loop

loop.filter_banao(bpm, kaisa="dohrao", kahan_se=45.0, kitni_beat=2)
loop.filter_banao(bpm, kaisa="hakla", kahan_se=45.0)       # the build-up stutter
loop.filter_banao(bpm, kaisa="ulta", kahan_se=45.0)        # reverse stab
```

Everything is cut on a beat. `beat_par_lao()` nudges a given time to the nearest
beat — the shift is under half a beat, so the ear never notices, but the groove
survives.

`aloop` holds the whole slice in memory, so slices longer than eight beats aren't
repeated.
