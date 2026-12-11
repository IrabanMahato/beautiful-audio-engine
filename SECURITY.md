# Security

## Reporting a problem

If you find a security problem in this library, please don't open a public
issue. Report it directly:

- Telegram: [@Shreyansh_bot2](https://t.me/Shreyansh_bot2) (support group)

You'll usually get a reply within a few days. Once a problem is fixed, it is
recorded in the CHANGELOG.

## A few things about this library

**The MongoDB URI is never in the library.** Not in a config file, not in a
default. It comes from the caller:

```python
Engine(mongo_uri=config.MONGO_DB_URI)
```

If you ever find a real URI, token or password inside any file of this library,
that is itself a problem — please report it.

**Stored measurements contain no track names or URLs.** Only numbers (LUFS, BPM
and so on) and a hashed cache key. Two benefits: it takes little space, and the
stored data is of no use to anybody.

**External input never reaches ffmpeg directly.** Effect names, preset names and
bass levels are all matched against a fixed list; anything not on that list stops
with `InvalidPreset`. Filter values (frequencies, gains) are generated inside the
library rather than taken from the caller, and `graph.q()` escapes any value that
could contain a dangerous character.

**File paths are not built from filenames.** The cache uses a hash of the key
rather than the name, so even a key like `../../etc/passwd` lands in the right
place.

**ffmpeg reads external files.** That's ffmpeg's domain, not this library's, but
it's worth knowing: whatever URL or file the bot is given goes straight to
ffmpeg. Keep your ffmpeg current.

## Supported versions

| Version | Supported? |
|---|---|
| 0.1.x | yes |

This is the first release. Once a newer one exists, older versions will receive
security fixes only.
