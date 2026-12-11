# What gets measured

Every measurement exists for a reason. Anything that doesn't feed a decision
isn't measured at all, because each one runs ffmpeg and costs time.

## Loudness (`analysis/loudness.py`)

| Number | What it is | What it drives |
|---|---|---|
| integrated | the whole track's average, in LUFS | the gain calculation |
| true peak | the highest peak, in dBTP, including inter-sample | the limiter ceiling |
| LRA | how much the level moves over time | whether to stabilise |

The target is **-16 LUFS**. That's Apple Music Sound Check's standard. Spotify
uses -14, but voice chat audio arrives through Opus, and -16 leaves more room.

## Dynamics (`analysis/dynamics.py`)

**Crest** = the distance between peak and average. The single most useful
number here.

| Crest | Meaning | What the engine does |
|---|---|---|
| under 6 dB | already crushed | compressor nearly off |
| 8-12 dB | normal mastering | full chain |
| over 18 dB | very open (classical, acoustic) | a little more control |

**Clipping** = how many samples are hitting the ceiling. Hitting it means the
waveform is already torn, and that doesn't come back — declipping only softens
it.

**DC offset** = the signal's centre sitting away from zero. A sign of a poor
recording, and it eats headroom.

## Spectrum (`analysis/spectrum.py`)

| Number | What it drives |
|---|---|
| centroid | where the weight of the sound sits — dark or bright |
| sub_energy | how much is below 60 Hz — **how much sub-kick to add** |
| air_energy | how much is above 10 kHz — whether to lift air |
| bandwidth | how far up the source actually has real content |

Bandwidth is the most useful of the four, because an encoder throws away the top
end first:

| Bandwidth | Meaning |
|---|---|
| above 19 kHz | lossless, or a very good encode |
| 15-16 kHz | around 128 kbps |
| 11 kHz or below | very low bitrate — there is nothing up there to brighten |

## Tempo (`analysis/tempo.py`)

How BPM is found: spectral flux for the onset envelope, then autocorrelation,
then comb filtering to score 1x / 2x / 3x / 4x separately, then a log-normal
tempo prior (real tracks cluster around 120), then parabolic interpolation
around the peak.

The first approach returned **exactly half** the real tempo every time — 63.8
instead of 128 — because autocorrelation is just as happy with half the rate:
every other beat still lines up. A shortcut ("if it looks halved, double it")
was tried and broke at 70 BPM. That's why the tests now cover a spread of
tempos rather than one.

## Key (`analysis/key.py`)

Build a chroma (the weight of each of the twelve pitch classes), then correlate
it against 24 known profiles — 12 major, 12 minor. The profiles are
Krumhansl-Kessler's, derived in 1982 by asking listeners which note felt like
"home" after hearing a key.

The important detail: each pitch class is scored together with its **harmonics**.
Without that, the answer was always the fifth above the real key (G major for C
major), because any instrument's third harmonic sits on the fifth of the note
being played — a C makes energy at G whether or not a G is playing.

Key is measured only for `mix/harmonic.py`. Without it there is no way to blend
tracks by key.

## Content (`analysis/content.py`)

Music, or someone talking. Three witnesses; two of the three have to agree:

| Witness | In speech | In music |
|---|---|---|
| ZCR (how often the waveform crosses zero) | above 0.11 | 0.04-0.09 |
| share of time spent silent | 20-40% | under 5% |
| energy below 100 Hz | nearly none | substantial |

The check runs per block (six seconds each), because averaging a whole file lets
the two halves of a half-speech, half-music file cancel each other out.

When speech is detected: bass off, widening off, de-essing stronger, and a lower
threshold for stabilising.

## Silence (`analysis/silence.py`)

Plenty of YouTube uploads open with ten or twenty seconds of silence. The bot
does nothing during that, and people assume it has hung.

Anything below -50 dB counts as silence. A quarter of a second is left in place
when trimming — cutting all of it makes the track start with a jolt, as if
someone dropped the needle mid-song.

## Source grade (`analysis/quality.py`)

A single 0-100 number, from four inputs: bandwidth, clipping, crest, DC offset.

Its job isn't to report — it's to change the chain:

| Grade | What switches off |
|---|---|
| below 55 | exciter, air lift, stereo widening; denoise on; compressor eased |
| below 35 | compressor eased further |

The reason is simple: whatever makes a good source better makes a bad source
worse. Brightening filters don't brighten the music, they brighten its noise.
