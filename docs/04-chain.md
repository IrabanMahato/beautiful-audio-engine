# The chain - mastering, stage by stage

There are 17 stages, and their **order** matters as much as their settings. The
same filter in a different position changes the result completely.

```
 1. cleanup      - remove what can't be heard first (below 28 Hz, DC)
 2. declip       - repair torn waveforms before anything else
 3. denoise      - noise (weak sources only)
 4. corrective EQ- cut mud (260 Hz) and harshness (3.5 kHz)
 5. dynamic EQ   - duck harshness only while it's actually there
 6. sub          - sub-kick, and synthesis where there's no sub at all
 7. mono low     - below 115 Hz, identical on both sides
 8. stabilise    - even out long-term level (BEFORE the compressor)
 9. multiband    - handle each band separately
10. glue         - a light bus compressor
11. de-ess       - sibilance
12. stereo       - width, but only if it survives a mono fold
13. exciter      - openness (AFTER everything else is joined)
14. gain         - now bring it to -16 LUFS
15. soft clip    - round the corner near the ceiling
16. limiter      - stop whatever still gets through (4x oversampled)
17. fade + output format
```

## The three positions that matter most

**Declip is second.** Running EQ on a torn waveform means brightening the tear
and passing it on.

**Stabilising comes before the compressor (8 before 10).** Reverse them and the
compressor gets a signal that keeps moving, so it keeps lurching.

**The exciter is last (13).** Earlier and the compressor just squashes it, so the
work is wasted.

## Where the softness comes from

This engine exists to sound soft, smooth and clear. That comes from four places:

1. **2-5 kHz is never boosted.** That band is where the ear feels harshness most.
   Most bots push it up while trying to sound "louder". This one cuts it by
   1.8 dB.

2. **Openness comes from above.** The air lift sits at 11 kHz, where there is
   openness and no harshness.

3. **A slow compressor attack (28 ms).** A fast attack shaves the front off
   every kick and snare, and the result sounds flat.

4. **A rounded ceiling.** Hard clipping makes a corner, and a corner means upper
   harmonics — which means harshness. `tanh` gives a rounded one instead.

## Two bugs that looked fine from the outside

### The 115 Hz notch

To make the bass mono, the signal is split in two — a lowpass for the bottom, a
highpass for the top. Both were **two-pole**.

A two-pole lowpass and a two-pole highpass at the same frequency end up 180
degrees apart. Summed, they create a **notch** right there — the belly of the
bass is cut out. ffmpeg reports no error at all.

Measurement caught it: energy in 60-250 Hz had **dropped 9.64%**. One-pole
filters sum flat, and with them the same band came out at **+2.58%**.

### Splitting into three bands at once

Multiband and dynamic EQ both split into three bands. Originally all three were
built in one go: a lowpass, a bandpass, a highpass — then summed.

A one-pole filter only rolls off 6 dB/octave. A 2 kHz lowpass is still at -6 dB
at 4 kHz, which means the "low" band is full of midrange. Sum all three and that
region arrives three times over, so it rises.

Measurement caught it: the harsh band ran **+2.3 dB hotter** — the filter meant
to reduce harshness was adding it.

The fix is to split two ways at a time: first at 2 kHz, then split the upper part
at 5 kHz. Each sum is flat, so the total is flat.

## True peak vs sample peak

`alimiter` only sees peaks that land *on* a sample. There are peaks *between*
samples too — inter-sample peaks. They're invisible in the digital domain, but
they appear the moment the signal becomes analogue (or gets encoded to Opus).

Limiting at -2.0 still left a real true peak of **-1.5**.

The fix: run the limiter at four times the sample rate (192 kHz). At that rate
the in-between peaks become real samples, and the limiter can see them.

## Codec headroom

The chain used to stop exactly at -2.0 dBTP, and encoding that same audio to
128 kbps Opus produced **-1.5** — and **-0.8** on a heavy preset. In other
words, listeners were receiving a signal that had crossed the ceiling.

So the limiter now stops one dB lower, at -3.0. After encoding, the peak rises
and still lands inside -2. The level doesn't suffer, because gain calibration
measures *after* the limiter.

## Calibration - the step that does the most

The track is measured first, then EQ, compression and limiting are applied. All
of those have their own effect: EQ cuts lower the level, the compressor raises
it. The result: after computing gain for -16, the output lands at -17.3.

Estimating the correction is wrong, because the effect differs per track.

So it is measured directly: run the chain with gain set to zero, measure the
result, and whatever is missing is the gain. One cost, cached forever.
