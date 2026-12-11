# Contributing

This project was built for one bot and is still small. It does have a few rules,
and each one has a reason.

## The main rule: measure the result, don't trust the exit code

Of the significant bugs in this project, **not one** was caught by an ffmpeg
error. ffmpeg exited 0 every time and everything looked fine:

- Nightcore did nothing (`atempo` was cancelling `asetrate`)
- DJ Special's sweeps never ran (the `asendcmd` target was incomplete)
- The bass had a notch at 115 Hz (a two-pole crossover)
- The harsh band was running +2.3 dB hotter (from splitting into three bands at once)
- Monster bass never played (`asubboost` wet=1.30, valid range 1.0)

So: any change that touches the audio should come with a test that measures the
**result**, not one that checks the filter ran.

```python
# not enough
assert r.returncode == 0

# this is what's needed
baad = await profile.naapo(out)
assert compare.kuch_badla(pehle, baad)
assert baad.loudness.true_peak <= -1.8
```

## Running the tests

```bash
pip install -e ".[dev]"
python -m pytest tests -q                 # everything
python -m pytest tests/unit -q            # the fast ones
python -m pytest -m "not dheema" -q       # skip the ffmpeg-heavy ones
```

pytest-asyncio isn't needed — `tests/conftest.py` contains a small hook that
runs async tests.

Test audio is generated with numpy (`tests/fixtures/make_audio.py`) rather than
using real tracks. Two benefits: no copyright question, and the correct answer is
known in advance — so a test asks "did it come out as built?" rather than "does
this look about right?".

## Code style

- **Every number carries its reason.** No value in `settings.py` sits there
  without a comment. Six months later nobody remembers why it's 3.2.
- **One thing per file.** If a file starts doing two jobs, split it.
- **Comments explain *why*, not *what*.** The code already says what it does.
- **When a bug is found, record its cause in a comment where it happened.** That's
  why this project doesn't repeat the same mistake twice.
- **Comments and identifiers are written in Romanised Hindi**, matching the
  codebase this engine was built for. Documentation is in English. Please keep
  both as they are.

## Adding an effect

Write a function, add `@register`:

```python
@register("mine", "My Effect", "🎵", "one line on what it does", kram=50)
def mine(m, config, taakat):
    return f"volume={2.0 * taakat:.2f}dB"
```

`kram` decides the position in the chain. If the new effect can't run alongside
an existing one, add `takrav=("other",)` — and add it on both sides.

Then add tests under `tests/unit/studio/`, and check that
`tests/integration/test_filter_seema.py` still passes — it runs every effect
through real ffmpeg.

## Adding a measurement

1. Create a new file under `analysis/`
2. Make room for it in `types.py`
3. Wire it into `analysis/profile.py`'s `naapo()` (in the concurrent list)
4. **Bump `MEASUREMENT_SCHEMA` in `version.py`** and record what changed in
   `ITIHAAS` in `memory/schema.py`. Without that, old measurements will give
   wrong answers.

## Commits

Short and clear. First line: what changed. Then a blank line, then why.

```
Multiband thresholds now scale to each band's own level

All three bands had roughly the same threshold (-20/-18/-16) with the highest
ratio on the bass. Bass is the loudest band, so it was compressed hard while the
top end wasn't touched at all - producing a tilted, harsh mix. Measurement showed
the harsh band running +4.2 dB hotter.
```
