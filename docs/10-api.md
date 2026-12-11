# API reference

## Engine

```python
from beautifulaudio import Engine

eng = Engine(config=DEFAULT, *, mongo_uri=None, yaad=None)
```

Create one Engine per bot and reuse it. It holds the RAM cache and the ffmpeg
probe results; building new ones repeatedly pays for both again.

| Method | What it does |
|---|---|
| `await taiyar_ho_jao(*, banner_dikhao=True)` | probes ffmpeg, prints the startup banner once; returns the required filters that are missing |
| `await taiyari(source, *, chaabi, bass_level, effects, preset, taakat, calibrate_karo)` | full preparation — **call before joining the voice chat** |
| `await naapo(source, *, chaabi, with_tempo, with_key)` | `(measurement, from_cache, elapsed)` |
| `chhodo(chaabi)` | drop from RAM, keep it stored |
| `await bhool_jao(chaabi)` | remove entirely |
| `await kitni_yaad()` | how many measurements are stored |
| `await band_karo()` | shutting down — release connections |
| `Engine.video_chaabi(video_id)` | cache key from a video id |
| `Engine.file_chaabi(path, size, mtime)` | cache key for a file |

## Taiyari

What `taiyari()` returns.

| Field | What it is |
|---|---|
| `naap` | `Measurement` — everything known about the track |
| `faisla` | `Profile` — decisions for the streaming path |
| `faisla_file` | `Profile` — decisions for the file path |
| `af` | the string for `-af` (py-tgcalls) |
| `filter_complex` | the full graph (for writing files) |
| `notes` | what was applied, in readable form |
| `yaad_se` | whether the measurement came from cache |
| `naap_me_laga` | how long it took, in seconds |
| `.ek_line` | a single line fit for logs |
| `.report()` | the full report |

## Measurement

Everything the engine knows about a track. This is what goes into MongoDB.

```python
m.duration, m.sample_rate, m.channels
m.loudness.integrated      # LUFS
m.loudness.true_peak       # dBTP
m.loudness.lra
m.dynamics.crest_db, m.dynamics.clipped_pct, m.dynamics.dc_offset
m.spectrum.centroid_hz, m.spectrum.sub_energy
m.spectrum.air_energy, m.spectrum.bandwidth_hz
m.stereo.correlation, m.stereo.width, m.stereo.is_fake_stereo
m.bpm, m.key, m.content
m.lead_silence, m.tail_silence

m.is_stale        # measured by an older method
m.is_squashed     # already crushed (crest under 8)
m.is_wild         # level moves a lot (LRA over 8)
```

## Profile

The decisions taken from a measurement.

```python
p.gain_db, p.kick_db, p.air_db, p.deess_db
p.needs_declip, p.needs_stabilize, p.needs_denoise
p.quality                      # source grade, 0-100
p.allow_exciter, p.allow_wide  # off for weak sources
p.compress_guna
p.trim_lead, p.trim_tail       # how much silence to cut
p.notes                        # what was done, and why
```

## Report

```python
from beautifulaudio.report import compare, metrics, summary

summary.chhota(m, p)       # two lines - for a /play reply
summary.poora(m, p)        # every measurement and decision
summary.markdown(m, p)     # wrapped for Telegram
summary.jhande_line(m)     # only the things that need attention

metrics.naap_dict(m)       # for JSON
metrics.ek_line(m)         # one line for logs
metrics.jhande(m)          # yes/no answers

compare.report(before, after)       # full before/after comparison
compare.kuch_badla(before, after)   # did the chain do anything at all?
compare.narm_hai(before, after)     # is the result soft or sharp?
compare.nishane_par(after)          # did it land where it should?
```

## Analysis - individually

```python
from beautifulaudio.analysis import (
    content, dynamics, key, loudness, profile,
    quality, silence, spectrum, stereo, tempo,
)

m = await profile.naapo(source)          # all of it, concurrently
p = profile.faisla(m)                    # the decisions

await loudness.poora_naap(source)
await tempo.naapo(source)                # BPM
await key.naapo(source)                  # "A minor"
await content.naapo(source)              # music / speech / mixed
await silence.naapo(source)              # (lead, tail)
quality.se_naap(m)                       # 0-100
```

## Chain

```python
from beautifulaudio.chain import builder, calibrate

fc, notes = builder.banao(m, p)               # the full graph
af, notes = builder.seedhi_maala(m, p)        # for -af
p = await calibrate.gain_theek_karo(src, m, p, seedha=True)
```

## Studio

```python
from beautifulaudio.studio import conflicts, presets, rack

rack.sab()                                # every effect
rack.banao(["bass", "reverb"], m)         # (filters, notes)
presets.lo_preset("party")
presets.apna_banao("mine", ["bass"], taakat={"bass": 0.7})
conflicts.chal_sakta_hai("slowed", ["nightcore"])
```

## Mix

```python
from beautifulaudio.mix import crossfade, gain, harmonic, loop

crossfade.filter_banao(current, next)     # beat-matched blend
gain.sudhaar(current, next)               # level matching
harmonic.mel("A minor", "C major")        # key compatibility
loop.filter_banao(bpm, kaisa="dohrao")
```

## Banner

```python
from beautifulaudio import banner

banner.chhapo(banner.haal_setup("7.1.2", 318, []))   # after setup
banner.chhapo(banner.haal_file("new.opus", -16.3, -2.6, 215.4))
banner.chhapo(banner.haal_engine(318, 1284))         # at bot start
banner.banao("some status")                          # just the text
```

It prints to stderr, only once per process, with colour only on a real
terminal. `BAE_NO_BANNER=1` disables it.

## Errors

Everything derives from `BeautifulAudioError`, so a caller can catch just that
one and be done.

| Error | When |
|---|---|
| `FFmpegMissing` | ffmpeg or ffprobe wasn't found |
| `FilterMissing` | this ffmpeg lacks a needed filter |
| `AnalysisFailed` | measurement didn't complete |
| `AnalysisTimeout` | measurement exceeded its time limit |
| `InvalidPreset` | unknown effect, or two that can't run together |
| `GalatSetting` | a value outside its valid range |
