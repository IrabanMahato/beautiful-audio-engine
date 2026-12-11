"""Jaanch ke liye gaane banata hai - jinke bare me hum sab kuch pehle se jaante hain.

Asli gaane se jaanch nahi ho sakti, kyunki uska sahi jawab kisi ko pata nahi.
Yahan hum khud banate hain: BPM pata hai, loudness pata hai, bass kitna hai pata
hai. Phir engine se nap-waate hain aur milate hain ki wahi nikla ya nahi.

Chalane ka tarika:
    python3 tests/fixtures/make_audio.py
"""

from __future__ import annotations

import os
import subprocess
import sys
import wave

import numpy as np

SR = 48000  # Telegram bhi 48k par chalta hai, isliye wahi


def _env(n: int, attack: int, decay: int) -> np.ndarray:
    """Ek awaaz ka uthna aur girna. Seedha kaat denge to 'click' sunai deta hai."""
    e = np.ones(n, dtype=np.float32)
    a = min(attack, n)
    d = min(decay, n - a) if n > a else 0
    e[:a] = np.linspace(0.0, 1.0, a, dtype=np.float32)
    if d:
        e[-d:] = np.linspace(1.0, 0.0, d, dtype=np.float32)
    return e


def _kick(n: int) -> np.ndarray:
    """Bass drum - frequency upar se niche girti hai, asli kick aisi hi hoti hai."""
    t = np.arange(n, dtype=np.float32) / SR
    f = 110.0 * np.exp(-t * 28.0) + 44.0
    phase = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(phase) * np.exp(-t * 9.0)
    click = np.random.default_rng(1).normal(0, 1, n).astype(np.float32) * np.exp(-t * 320.0)
    return (body * 0.95 + click * 0.07).astype(np.float32)


def _hat(n: int) -> np.ndarray:
    """Hi-hat - sirf shor, upar ki taraf. Transient ki jaanch iske bina adhuri hai."""
    rng = np.random.default_rng(7)
    s = rng.normal(0, 1, n).astype(np.float32)
    # ghatiya sa high-pass: ek sample ka antar upar ki awaaz bacha leta hai
    s = np.diff(s, prepend=np.float32(0.0))
    return (s * np.exp(-np.arange(n, dtype=np.float32) / SR * 55.0) * 0.30).astype(np.float32)


def _snare(n: int) -> np.ndarray:
    t = np.arange(n, dtype=np.float32) / SR
    tone = np.sin(2 * np.pi * 190.0 * t) * 0.4
    noise = np.random.default_rng(3).normal(0, 1, n).astype(np.float32) * 0.6
    return ((tone + noise) * np.exp(-t * 17.0) * 0.55).astype(np.float32)


def _note(freq: float, n: int, amp: float = 0.25) -> np.ndarray:
    """Ek sur, uske upari sur ke saath - taki sine jaisi sookhi awaaz na lage."""
    t = np.arange(n, dtype=np.float32) / SR
    s = (
        np.sin(2 * np.pi * freq * t)
        + 0.44 * np.sin(2 * np.pi * freq * 2 * t)
        + 0.22 * np.sin(2 * np.pi * freq * 3 * t)
        + 0.10 * np.sin(2 * np.pi * freq * 5 * t)
    )
    return (s * _env(n, int(SR * 0.012), int(SR * 0.09)) * amp).astype(np.float32)


def build_track(
    bpm: float = 128.0,
    bars: int = 16,
    seed: int = 11,
) -> tuple[np.ndarray, dict]:
    """Ek poora gaana banata hai aur uske bare me jo sach hum jaante hain wo bhi.

    Lautata hai: (stereo float32 array, sach ka dictionary)
    """
    rng = np.random.default_rng(seed)
    beat = 60.0 / bpm                      # ek beat kitne second ki
    step = int(SR * beat / 4)              # sixteenth note
    total = step * 16 * bars
    left = np.zeros(total, dtype=np.float32)
    right = np.zeros(total, dtype=np.float32)

    kick_len = int(SR * 0.42)
    hat_len = int(SR * 0.07)
    snare_len = int(SR * 0.26)

    # Bass line - har bar me ek sur, taki low end me kuch asli cheez ho
    roots = [55.0, 55.0, 73.42, 65.41]     # A1, A1, D2, C2

    def put(buf: np.ndarray, pos: int, sig: np.ndarray, gain: float = 1.0) -> None:
        end = min(pos + len(sig), len(buf))
        if end > pos:
            buf[pos:end] += sig[: end - pos] * gain

    for bar in range(bars):
        root = roots[bar % len(roots)]
        bar_start = bar * 16 * step

        for s in range(16):
            pos = bar_start + s * step

            if s % 4 == 0:                                  # har beat par kick
                k = _kick(kick_len)
                put(left, pos, k, 0.92)
                put(right, pos, k, 0.92)

            if s % 8 == 4:                                  # 2 aur 4 par snare
                sn = _snare(snare_len)
                put(left, pos, sn, 0.70)
                put(right, pos, sn, 0.70)

            if s % 2 == 0:                                  # hi-hat
                h = _hat(hat_len)
                put(left, pos, h, 0.9 + rng.uniform(-0.1, 0.1))
                put(right, pos, h, 0.9 + rng.uniform(-0.1, 0.1))

            if s % 4 in (0, 3):                             # bass
                b = _note(root, step * 2, 0.40)
                put(left, pos, b)
                put(right, pos, b)

        # chord - thoda sa left aur right me alag, taki stereo asli lage
        for i, mult in enumerate((2.0, 2.5, 3.0)):
            c = _note(root * mult, 16 * step, 0.11)
            put(left, bar_start, c, 1.0 if i != 2 else 0.78)
            put(right, bar_start, c, 1.0 if i != 1 else 0.78)

    # Jaan boojhkar dheema rakha hai (-26 LUFS ke aas-paas), taki normalizer ko
    # kuch kaam mile aur hum dekh saken ki wo sach me uthata hai ya nahi.
    peak = max(float(np.abs(left).max()), float(np.abs(right).max()), 1e-9)
    left = (left / peak * 0.11).astype(np.float32)
    right = (right / peak * 0.11).astype(np.float32)

    stereo = np.stack([left, right], axis=1)
    truth = {
        "bpm": bpm,
        "bars": bars,
        "sample_rate": SR,
        "seconds": total / SR,
        "channels": 2,
    }
    return stereo, truth


def write_wav(path: str, stereo: np.ndarray) -> None:
    data = np.clip(stereo, -1.0, 1.0)
    pcm = (data * 32767.0).astype("<i2")
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def measure_with_ffmpeg(path: str) -> dict:
    """ffmpeg se naap kar sach jaan lete hain - taki hamara apna code iske saamne
    rakha ja sake. ebur128 hi wo standard hai jiske hisaab se duniya naapti hai."""
    out = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", path,
         "-filter_complex", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True, check=False,
    ).stderr
    got: dict = {}
    for key, label in (("I", "integrated"), ("LRA", "lra"), ("Peak", "true_peak")):
        # Summary ke aakhri hisse me 'I: -26.1 LUFS' jaisi line hoti hai
        for line in reversed(out.splitlines()):
            s = line.strip()
            if s.startswith(f"{key}:"):
                nums = [p for p in s.replace(":", " ").split() if _isnum(p)]
                if nums:
                    got[label] = float(nums[-1])
                break
    return got


def _isnum(s: str) -> bool:
    try:
        float(s)
        return True
    except ValueError:
        return False


def build_stereo_track(bpm: float = 100.0, bars: int = 12, seed: int = 21):
    """Asli stereo jaisa gaana - jisme karaoke jaanchi ja sake.

    Asli gaane me gayak BEECH me hota hai (dono taraf bilkul ek jaisa)
    aur saaz failay hue (dono taraf alag). Karaoke isi farak par tika hai.

    Upar wala build_track() dono channel lagbhag ek jaise banata hai,
    isliye uspar karaoke chal hi nahi sakta - aur wo theek bhi hai,
    pehredaar use rok deta hai. Par jaanch ke liye asli stereo chahiye.
    """
    rng = np.random.default_rng(seed)
    beat = 60.0 / bpm
    step = int(SR * beat / 4)
    total = step * 16 * bars
    left = np.zeros(total, dtype=np.float32)
    right = np.zeros(total, dtype=np.float32)

    def put(buf, pos, sig, gain=1.0):
        end = min(pos + len(sig), len(buf))
        if end > pos:
            buf[pos:end] += sig[: end - pos] * gain

    kick_len = int(SR * 0.42)
    roots = [55.0, 73.42, 65.41, 49.0]

    for bar in range(bars):
        root = roots[bar % len(roots)]
        bar_start = bar * 16 * step

        for s in range(16):
            pos = bar_start + s * step

            # KICK aur BASS - beech me (asli gaane me yahi hota hai)
            if s % 4 == 0:
                k = _kick(kick_len)
                put(left, pos, k, 0.95)
                put(right, pos, k, 0.95)
            if s % 4 in (0, 2):
                b = _note(root, step * 2, 0.42)
                put(left, pos, b)
                put(right, pos, b)

            # GUITAR - sirf bayen taraf
            if s % 4 == 1:
                g = _note(root * 4.0, step * 3, 0.13)
                put(left, pos, g, 1.0)
                put(right, pos, g, 0.12)

            # KEYS - sirf dayen taraf
            if s % 4 == 3:
                k2 = _note(root * 5.04, step * 3, 0.12)
                put(left, pos, k2, 0.12)
                put(right, pos, k2, 1.0)

            # HI-HAT - halka, dono taraf thoda alag
            if s % 2 == 0:
                h = _hat(int(SR * 0.05)) * 0.35
                put(left, pos, h, 0.9)
                put(right, pos, h, 1.0)

        # GAYAK - theek beech me, dono taraf BILKUL ek jaisa.
        # Yahi wo cheez hai jo karaoke hatata hai.
        for i, mult in enumerate((5.04, 6.0, 7.13)):
            v = _note(root * mult, 8 * step, 0.17)
            put(left, bar_start + 2 * step, v)
            put(right, bar_start + 2 * step, v)

    peak = max(float(np.abs(left).max()), float(np.abs(right).max()), 1e-9)
    left = (left / peak * 0.30).astype(np.float32)
    right = (right / peak * 0.30).astype(np.float32)
    return np.stack([left, right], axis=1), {"bpm": bpm, "seconds": total / SR}


def build_speech(seconds: float = 12.0, seed: int = 5) -> np.ndarray:
    """Bolne jaisi awaaz banata hai - sangeet nahi.

    content.py ko jaanchne ke liye zaruri hai, aur ismein wo teen cheezein
    jaanbujh kar daali hain jinse asli baat pehchani jaati hai:

      - formant: aadmi ki awaaz me teen "pahaad" hote hain, lagbhag 600,
        1200 aur 2600 Hz par. Yahi awaaz ko "aadmi ki awaaz" banate hain.
      - ruk-ruk kar bolna: har shabd ke baad saans ki chuppi.
      - "sa"/"sha" wala shor: shabd ke ant me, jisse ZCR upar jata hai.

    Bass jaanbujh kar nahi hai - asli bolti awaaz me kick ya sub nahi hota,
    aur yahi teesri pehchan hai.
    """
    rng = np.random.default_rng(seed)
    n = int(SR * seconds)
    out = np.zeros(n, dtype=np.float32)
    pos = 0

    while pos < n:
        bol = int(SR * rng.uniform(0.25, 0.8))         # ek shabd
        chup = int(SR * rng.uniform(0.12, 0.35))       # saans
        t = np.arange(bol, dtype=np.float32) / SR
        f0 = rng.uniform(95.0, 135.0)                  # aadmi ki awaaz
        s = np.zeros(bol, dtype=np.float32)

        for h in range(1, 26):
            amp = 1.0 / h
            for fm, bw in ((600.0, 90.0), (1200.0, 110.0), (2600.0, 160.0)):
                amp_f = amp * np.exp(-((f0 * h - fm) ** 2) / (2 * bw ** 2))
                if amp_f > 0.002:
                    s += (np.sin(2 * np.pi * f0 * h * t) * amp_f).astype(np.float32)

        if rng.random() < 0.6:
            k = int(bol * 0.3)
            s[-k:] += rng.normal(0, 0.5, k).astype(np.float32) * 0.35

        s *= np.minimum(1.0, np.arange(bol, dtype=np.float32) / (SR * 0.02)) * 0.5
        end = min(pos + bol, n)
        out[pos:end] += s[: end - pos]
        pos = end + chup

    mono = out / (float(np.abs(out).max()) or 1.0) * 0.35
    return np.stack([mono, mono], axis=1)


def build_chords(chords, bar_sec: float = 2.0, dohrav: int = 4) -> np.ndarray:
    """Diye gaye chord bajata hai - key pehchanne ki jaanch ke liye.

    chords aisa dikhta hai: [[("C",0),("E",0),("G",0)], ...] - har chord
    me swar ka naam aur octave ka farak.

    Teen harmonic daale hain, kyunki asli saaz me hote hain - aur unhi ki
    wajah se key pehchanna mushkil hota hai (teesra harmonic paanchwe swar
    par baithta hai). Bina harmonic wali jaanch jhoothi aasan hoti.
    """
    MIDI = {"C": 60, "C#": 61, "D": 62, "D#": 63, "E": 64, "F": 65,
            "F#": 66, "G": 67, "G#": 68, "A": 69, "A#": 70, "B": 71}

    def hz(naam: str, oct_shift: int) -> float:
        return 440.0 * 2 ** ((MIDI[naam] + 12 * oct_shift - 69) / 12.0)

    def chord(freqs, sec: float) -> np.ndarray:
        n = int(SR * sec)
        t = np.arange(n, dtype=np.float32) / SR
        s = np.zeros(n, dtype=np.float32)
        for f in freqs:
            for h, a in ((1, 1.0), (2, 0.45), (3, 0.22)):
                if f * h < 16000:
                    s += (np.sin(2 * np.pi * f * h * t) * a).astype(np.float32)
        env = np.minimum(1.0, np.arange(n, dtype=np.float32) / (SR * 0.01))
        env = env * np.exp(-t / (sec * 0.9))
        return (s / max(len(freqs), 1) * 0.2 * env).astype(np.float32)

    bits = []
    for _ in range(dohrav):
        for ch in chords:
            bits.append(chord([hz(naam, o) for naam, o in ch], bar_sec))
    mono = np.concatenate(bits)
    return np.stack([mono, mono], axis=1)


if __name__ == "__main__":
    # Haath se gaane banane ke liye:
    #   python tests/fixtures/make_audio.py
    #
    # Repo me koi .wav nahi rakhi jati. Pehle do file rakhi thi - 11 MB ki
    # do wav - aur unhe koi test istemal bhi nahi karta tha. Gaane yahan
    # se bante hain, isliye repo halka rehta hai aur har jaanch ko wahi
    # gaana milta hai jiski use zarurat hai.
    jagah = sys.argv[1] if len(sys.argv) > 1 else "."
    for naam, banane_wala in (
        ("music_128bpm.wav", lambda: build_track(bpm=128.0, bars=8)[0]),
        ("stereo_100bpm.wav", lambda: build_stereo_track(bpm=100.0, bars=8)[0]),
        ("speech.wav", lambda: build_speech(12.0)),
    ):
        rasta = os.path.join(jagah, naam)
        write_wav(rasta, banane_wala())
        print(f"bana: {rasta}")
        for k, v in measure_with_ffmpeg(rasta).items():
            print(f"    {k:10s} {v}")
