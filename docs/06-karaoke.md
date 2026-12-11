# Karaoke - two approaches

## The fast one (`vocals/quick.py`)

Runs instantly, in ffmpeg, with no AI involved.

**The old approach** subtracted the mid signal from the whole track. The singer
sits in the middle, so the voice dropped — but so did the kick, the snare and the
bass, because they're in the middle too. The result was hollow, thin and not
worth listening to.

**The new approach** splits at 160 Hz.

```
                 160 Hz
  below  ─────────┤  ← left completely alone (bass and kick survive)
  above          ├─────────  ← the mid signal is removed only here
```

Measured, on a real stereo track:

| Approach | Vocal removed | Bass kept |
|---|---|---|
| new | 88% | 82% |
| old | 100% | 0% |

The old approach removes the vocal completely — and the bass with it.

**Requirement**: real stereo. In fake stereo (both channels identical) the mid
signal *is* the whole track, so subtracting it leaves nothing. `ho_sakta_hai()`
refuses up front for exactly that reason.

```python
from beautifulaudio.vocals import quick

ho_sakta, wajah = quick.ho_sakta_hai(naap)
if ho_sakta:
    f = quick.filter_banao(naap)          # karaoke
    f = quick.sirf_gayak(naap)            # acapella (the inverse)
```

## The AI one (`vocals/neural.py`)

Real separation with Demucs (`htdemucs`) into four stems: vocals, drums, bass,
other. A far better result, but expensive: 30-60 seconds and a full CPU per
track.

```bash
pip install "beautifulaudio[separation]"
```

```python
from beautifulaudio.vocals import stems

args, fc = await stems.banao(source, "karaoke")
```

The named combinations:

| Name | Stems used |
|---|---|
| `karaoke` | drums + bass + other |
| `acapella` | vocals only |
| `instrumental` | drums + bass + other |
| `bina_drum` | vocals + bass + other |
| `sirf_drum` | drums |
| `sirf_bass` | bass |
| `taal` | drums + bass |

## The queue (`vocals/worker.py`)

Separating two tracks at once makes both slower and stalls the bot's actual job —
playing music. So there is one queue, one track at a time.

And one more thing: if two people ask for karaoke of the same track, both wait on
the same job. Doing it twice would burn twice the CPU for an identical result.

```python
from beautifulaudio.vocals.worker import kataar

k = kataar(config)
print(k.haal.kataar_me, k.kitna_intezar())    # to tell the user
jagah = await k.alag_karo(source)
```

Separated stems are cached (under `work_dir`), so the second request for the same
track costs nothing.
