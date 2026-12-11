# Effects and presets

17 effects, 7 presets. All of it lives in `studio/`.

## Every effect

| Name | Shown as | What it does |
|---|---|---|
| `nightcore` | Nightcore | faster and thinner |
| `slowed` | Slowed + Reverb | slower, with deep reverb |
| `vaporwave` | Vaporwave | much slower, washed out, vintage |
| `bass` | Bass Boost | a gentle deep lift |
| `bass_strong` | Bass Boost+ | solid bass |
| `bass_monster` | Bass Monster | as much as it can take |
| `crisp` | Crisp | clean, open top end |
| `vocal` | Vocal Boost | pushes the voice forward |
| `telephone` | Telephone | old phone or radio |
| `lofi` | Lo-Fi | warm, hazy, vinyl and tape |
| `dj_party` | DJ Party Mode | pumps in time with the beat |
| `dj_special` | DJ Special | filter sweep, build-up and drop |
| `reverb` | Reverb | a small room |
| `hall` | Concert Hall | a long hall tail |
| `8d` | 8D Audio | the sound circles your head |
| `wide` | Wide Stereo | spread out, but survives a mono fold |
| `echo` | Echo | distinct repeats |

## Presets

| Name | What you get |
|---|---|
| `party` | DJ Party Mode + Bass Boost+ |
| `club` | DJ Special + Bass Monster |
| `chill` | Slowed + Reverb |
| `retro` | Lo-Fi + Echo |
| `crystal` | Vocal Boost + Crisp |
| `cinema` | Concert Hall + Wide Stereo + Bass Boost |
| `headphone` | 8D Audio + Bass Boost |

The strengths inside a preset are deliberate. Applied at full, effects eat each
other — full bass plus full 8D, for instance: the bass starts rotating and both
sound wrong.

## Usage

```python
t = await eng.taiyari(url, chaabi=k, effects=["bass", "reverb"])
t = await eng.taiyari(url, chaabi=k, preset="party")
t = await eng.taiyari(url, chaabi=k, effects=["bass"], taakat={"bass": 0.6})
```

Ordering is handled for you. Whatever order the caller asks in, the chain uses
the order that's right for the audio — speed changes always first, reverb always
last.

## Conflicts

Some effects can't run together — nightcore and slowed, for example, both change
speed in opposite directions. Such a combination raises `InvalidPreset` *before*
the chain is built.

```python
from beautifulaudio.studio import conflicts

conflicts.chal_sakta_hai("slowed", ["nightcore"])     # False
conflicts.kya_hatana_padega("slowed", ["nightcore"])  # ["nightcore"]
```

## Adding an effect

Write a function, add `@register`. Everything else — listing, lookup by name,
conflict checking — happens on its own.

```python
from beautifulaudio.studio.rack import register

@register("mine", "My Effect", "🎵", "one line on what it does", kram=50)
def mine(m, config, taakat):
    return f"volume={2.0 * taakat:.2f}dB"
```

`kram` decides the position in the chain — lower runs earlier. `m` is the full
measurement, so an effect can adapt to the track (DJ Party Mode reads the BPM,
for example).

## Two things learned here

**Never pair `atempo` with `asetrate`.** `asetrate` changes pitch *and* speed;
`atempo` puts the speed back — so the track's length never changes and nightcore
is nightcore in name only. ffmpeg exits 0, which is why the bug stayed hidden.
It was caught by measuring **duration**.

**`asendcmd` targets must be the full `filter@label`.** With a bare label ffmpeg
silently does nothing — which is why DJ Special's sweeps never ran. Commands are
also separated by `;`, not `|`.
