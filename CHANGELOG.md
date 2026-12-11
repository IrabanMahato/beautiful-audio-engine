# Changelog

Only changes that are visible to someone using the library are recorded here.
Internal tidying is not.

Versioning follows [Semantic Versioning](https://semver.org/):
`MAJOR.MINOR.PATCH`

## [0.1.0] - unreleased

First release.

### What's in it

**Measurement (`analysis/`)**
- Loudness — integrated LUFS, true peak and LRA via EBU R128
- Dynamics — crest, clipping, DC offset
- Spectrum — centroid, sub, air, bandwidth
- Tempo — BPM (comb filtering + log-normal prior + parabolic interpolation)
- Key — Krumhansl-Kessler profiles with harmonic summation
- Stereo — correlation, width, fake-stereo detection
- Content — music or speech, decided per block
- Silence — leading and trailing
- Source grade — 0 to 100, and the chain concessions that follow from it

**Chain (`chain/`)**
- A 17-stage mastering chain in a deliberate order
- Adaptive sub-kick, based on the track's own bass
- 4x oversampled true-peak limiter
- Codec headroom — the ceiling holds after Opus encoding
- Calibration — the chain's own effect is measured and the gain corrected
- A separate calibration per path (streaming and file)
- Multiband, dynamic EQ, dynamic de-esser
- Brightening stages switch off automatically on weak sources

**Studio (`studio/`)**
- 17 effects, 7 presets
- Conflict checking, before the chain is built
- Effects that can be changed live, without restarting the stream

**Karaoke (`vocals/`)**
- Fast path — two-band and phase-safe, keeps the bass
- AI path — four stems via Demucs (optional)
- A single-job queue, one track at a time

**Mixing (`mix/`)**
- Beat-matched crossfades
- Key compatibility via the Camelot wheel
- Level matching between tracks
- Beat repeat, stutter, reverse

**Caching (`memory/`)**
- Two layers — RAM and MongoDB (or disk)
- Schema versioning — only stale measurements get recomputed
- Chain fingerprinting — a changed chain invalidates its own calibration

**Reporting (`report/`)**
- Readable reports with the reason for each decision
- Before/after comparison
- A softness check

**CLI**
- `jaanch`, `napo`, `banao`, `chain`, `milao`, `effects`
- A completion banner, printed once a job finishes — the name, the author,
  the year, and the result with real numbers. It also prints once when the
  engine starts inside a bot, so `pm2 logs` shows what is running. Colour
  only on a real terminal, never with `--json`, and `BAE_NO_BANNER=1`
  switches it off.

### Bugs found while building this

These are listed because not one of them was caught by an ffmpeg error. ffmpeg
exited 0 every time; every one was found by measuring.

- **A notch at 115 Hz** — a two-pole lowpass and highpass at the same frequency
  end up inverted relative to each other. Energy in 60-250 Hz was dropping
  9.64%. Fix: one-pole filters.
- **Splitting into three bands at once** — in multiband and dynamic EQ the harsh
  band was running +2.3 dB hotter. Fix: split two ways at a time.
- **Multiband spectral tilt** — all three bands had roughly the same threshold, so
  the bass was compressed hard and the top end not at all. Fix: a threshold per
  band, scaled to that band's own level.
- **True peak crossing the ceiling** — limiting at −2.0 still produced a real
  peak of −1.5. Fix: 4x oversampling.
- **Crossing the ceiling after Opus** — the chain stopped at −2.0, and the encoded
  result reached −0.8. Fix: one dB of codec headroom.
- **Streaming 1.5 dB quieter** — calibration measured the full chain while
  streaming runs half of it. Fix: a calibration per path.
- **Stale calibration** — an effect chain's calibration was being stored and then
  reused for a different preset (3.3 dB too loud). Fix: chain fingerprinting.
- **BPM coming out halved** — 63.8 instead of 128. Fix: comb filtering, a tempo
  prior and parabolic interpolation. (An earlier shortcut broke at 70 BPM.)
- **Key coming out a fifth too high** — G major for C major, because the third
  harmonic sits on the fifth. Fix: harmonic summation.
- **`atempo` cancelling `asetrate`** — Nightcore, Slowed and Vaporwave did
  nothing whatsoever. Fix: drop the `atempo`.
- **An incomplete `asendcmd` target** — DJ Special's sweeps never ran. Fix: the
  full `filter@label` form.
- **`asubboost` with wet=1.30** — the valid range stops at 1.0, so monster bass
  never played at all. Fix: clamp at 1.0.
- **`-nostats` passed to ffprobe** — that flag is ffmpeg-only. ffprobe failed
  every time and duration always came back as 0.0.
- **Labels inside `-af`** — the straight chain was emitting `[bae0];[bae0]`,
  which ffmpeg rejects outright.
- **Trailing silence never detected** — newer ffmpeg builds print a
  `silence_end` at EOF, and the parser only handled the older form.
