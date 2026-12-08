"""Narration (Kokoro TTS, local & free), procedural film score, and synthesized sound effects."""
import os, re
import numpy as np

SR = 24000
MODELS = os.environ.get("KOKORO_DIR", "/home/user/heartflix_tales/models")
_K = None


def kokoro():
    global _K
    if _K is None:
        from kokoro_onnx import Kokoro
        _K = Kokoro(os.path.join(MODELS, "kokoro.onnx"), os.path.join(MODELS, "voices.bin"))
    return _K


def clean_text(t):
    t = t.replace("*", "")
    return re.sub(r"\s+", " ", t).strip()


def tts(text, voice, speed):
    s, sr = kokoro().create(clean_text(text), voice=voice, speed=speed, lang="en-us")
    s = s.astype(np.float32)
    nz = np.where(np.abs(s) > 0.008)[0]
    if len(nz):
        s = s[max(0, nz[0] - 240): nz[-1] + 1200]
    return s


# ---------------------------------------------------------------- music
NOTE = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}


def hz(n, octave):
    return 440.0 * 2 ** ((NOTE[n] + 12 * (octave - 4) - 9) / 12)


CHORDS = {
    "Am": ["A", "C", "E"], "F": ["F", "A", "C"], "C": ["C", "E", "G"], "G": ["G", "B", "D"],
    "Em": ["E", "G", "B"], "Dm": ["D", "F", "A"], "A#": ["A#", "D", "F"], "E": ["E", "G#", "B"],
}
MOODS = {
    #        progression, bpm, piano_gain, strings_gain, octave
    "sad": (["Am", "F", "C", "G"], 64, 0.55, 0.35, 4),
    "warm": (["C", "G", "Am", "F"], 72, 0.5, 0.25, 4),
    "tense": (["Dm", "A#", "Dm", "E"], 60, 0.32, 0.45, 3),
    "hope": (["F", "G", "Am", "C"], 70, 0.55, 0.5, 4),
    "joy": (["C", "G", "Am", "F"], 84, 0.6, 0.6, 5),
}


def piano_note(f, dur, vel=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = np.zeros(n, np.float32)
    for k, a in enumerate([1.0, 0.45, 0.25, 0.12, 0.07, 0.04], start=1):
        out += a * np.sin(2 * np.pi * f * k * t * (1 + 0.0004 * k)) * np.exp(-t * (1.6 + k * 0.9))
    att = np.minimum(1, t / 0.006)
    return (out * att * vel * 0.25).astype(np.float32)


def strings(freqs, dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = np.zeros(n, np.float32)
    for f in freqs:
        for det in (-0.25, 0.0, 0.3):
            ff = f * (1 + det / 100)
            vib = 1 + 0.003 * np.sin(2 * np.pi * 5.2 * t)
            ph = 2 * np.pi * np.cumsum(ff * vib) / SR
            out += np.sin(ph) * 0.6 + np.sin(2 * ph) * 0.25 + np.sin(3 * ph) * 0.12
    env = np.minimum(1, t / 1.2) * np.minimum(1, (dur - t) / 1.0)
    k = 12
    out = np.convolve(out, np.ones(k) / k, "same")
    return (out * env * 0.06).astype(np.float32)


def _add(out, i, x):
    if i < 0 or i >= len(out):
        return
    m = min(len(x), len(out) - i)
    out[i:i + m] += x[:m]


def music_segment(mood, dur, seed=0):
    prog, bpm, pg, sg, octv = MOODS[mood]
    beat = 60 / bpm
    bar = beat * 4
    n = int(dur * SR) + SR * 4
    out = np.zeros(n, np.float32)
    rnd = np.random.default_rng(seed)
    nb = int(dur / bar) + 2
    for b in range(nb):
        ch = CHORDS[prog[b % len(prog)]]
        st = b * bar
        # bass
        bn = piano_note(hz(ch[0], 2), bar * 1.2, 0.9)
        i0 = int(st * SR)
        _add(out, i0, bn * pg)
        # arpeggio
        pattern = [ch[0], ch[1], ch[2], ch[1], ch[0], ch[2], ch[1], ch[2]]
        for k, nm in enumerate(pattern):
            o = octv + (1 if k in (2, 5) else 0)
            if mood == "tense" and k % 2:
                continue
            pn = piano_note(hz(nm, o), beat * 2.5, 0.55 + 0.15 * rnd.random())
            i = int((st + k * beat / 2) * SR)
            _add(out, i, pn * pg)
        # melody note on top occasionally
        if mood in ("hope", "joy", "sad") and b % 2 == 1:
            mn = piano_note(hz(ch[2], octv + 1), bar, 0.5)
            i = int((st + beat) * SR)
            _add(out, i, mn * pg)
        # strings
        if sg > 0:
            sv = strings([hz(ch[0], 3), hz(ch[1], 4), hz(ch[2], 4)], bar + 0.6)
            _add(out, i0, sv * sg * 3)
    if mood == "tense":
        t = np.arange(n) / SR
        out += 0.05 * np.sin(2 * np.pi * 55 * t) * (0.6 + 0.4 * np.sin(2 * np.pi * t / 3))
    return out[: int(dur * SR)]


def build_music(sections, total):
    """sections: list of (start_sec, mood). Crossfaded score for the whole video."""
    out = np.zeros(int(total * SR) + SR, np.float32)
    for i, (st, mood) in enumerate(sections):
        en = sections[i + 1][0] if i + 1 < len(sections) else total + 0.5
        seg = music_segment(mood, en - st + 2.0, seed=i)
        fade_in = int(1.2 * SR)
        fade_out = int(2.0 * SR)
        env = np.ones(len(seg), np.float32)
        if i > 0:
            env[:fade_in] = np.linspace(0, 1, fade_in)
        env[-fade_out:] *= np.linspace(1, 0, fade_out)
        i0 = int(max(0, st - (0.6 if i > 0 else 0)) * SR)
        seg = seg * env
        _add(out, i0, seg)
    out /= (np.max(np.abs(out)) + 1e-9)
    return out[: int(total * SR)]


# ---------------------------------------------------------------- sfx
def _noise(n, seed=0):
    return np.random.default_rng(seed).normal(0, 1, n).astype(np.float32)


def _lp(x, k):
    return np.convolve(x, np.ones(k) / k, "same").astype(np.float32)


def sfx(name, dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    if name == "rain":
        x = _noise(n, 1)
        x = x - _lp(x, 6)
        drops = (np.random.default_rng(2).random(n) > 0.9993).astype(np.float32)
        x = x * 0.25 + np.convolve(drops, np.exp(-np.arange(200) / 30), "same") * 0.4
        return x * 0.35 * np.minimum(1, t / 0.8) * np.minimum(1, (dur - t) / 0.8)
    if name == "wind":
        x = _lp(_noise(n, 3), 40)
        return x * (0.6 + 0.4 * np.sin(2 * np.pi * t / 3.1)) * 1.6 * np.minimum(1, t / 1) * np.minimum(1, (dur - t) / 1)
    if name == "traffic":
        x = _lp(_noise(n, 4), 120) * 3
        return x * 0.5 * np.minimum(1, t / 1) * np.minimum(1, (dur - t) / 1)
    if name == "birds":
        out = np.zeros(n, np.float32)
        rnd = np.random.default_rng(5)
        for k in range(int(dur * 1.5)):
            st = rnd.uniform(0, max(0.1, dur - 0.4))
            ln = 0.12
            tt = np.arange(int(ln * SR)) / SR
            f0 = rnd.uniform(2500, 4200)
            ch = np.sin(2 * np.pi * (f0 + 1500 * np.sin(2 * np.pi * 18 * tt)) * tt) * np.sin(np.pi * tt / ln)
            i = int(st * SR)
            out[i:i + len(ch)] += ch[: n - i] * 0.12
        return out
    if name == "crowd":
        x = _lp(_noise(n, 6), 8) - _lp(_noise(n, 6), 60)
        return x * (0.7 + 0.3 * np.sin(2 * np.pi * t * 0.7)) * 0.5 * np.minimum(1, t / 0.6) * np.minimum(1, (dur - t) / 0.6)
    if name == "applause":
        rnd = np.random.default_rng(7)
        claps = (rnd.random(n) > 0.995).astype(np.float32) * rnd.uniform(0.3, 1, n).astype(np.float32)
        x = np.convolve(claps, _noise(240, 8) * np.exp(-np.arange(240) / 40), "same")
        return x * 0.35 * np.minimum(1, t / 0.5) * np.minimum(1, (dur - t) / 1.2)
    # one-shots
    if name == "whoosh":
        n = int(0.9 * SR)
        t = np.arange(n) / SR
        x = _noise(n, 9)
        out = np.zeros(n, np.float32)
        for k, (a, b) in enumerate([(30, 4), (14, 3), (6, 2)]):
            pass
        env = np.sin(np.pi * t / 0.9) ** 2
        x = _lp(x, 5) - _lp(x, 30)
        return x * env * 0.9
    if name == "heartbeat":
        n = int(min(dur, 6) * SR)
        out = np.zeros(n, np.float32)
        for b in np.arange(0.1, n / SR - 0.4, 0.85):
            for off, amp in ((0, 1.0), (0.22, 0.7)):
                tt = np.arange(int(0.18 * SR)) / SR
                th = np.sin(2 * np.pi * 52 * tt) * np.exp(-tt * 22) * amp
                i = int((b + off) * SR)
                out[i:i + len(th)] += th[: n - i]
        return out * 0.9
    if name == "bell":
        n = int(3.0 * SR)
        t = np.arange(n) / SR
        x = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * d) for f, a, d in ((1320, 1, 1.6), (2640, 0.5, 2.5), (3560, 0.3, 3.5), (1985, 0.25, 2)))
        return x * 0.22
    if name == "thunder":
        n = int(3.5 * SR)
        t = np.arange(n) / SR
        x = _lp(_noise(n, 10), 60) * 4
        return x * np.exp(-t * 1.2) * np.minimum(1, t / 0.05) * 0.9
    if name == "door":
        n = int(1.2 * SR)
        out = np.zeros(n, np.float32)
        for b in (0.05, 0.3, 0.55):
            tt = np.arange(int(0.12 * SR)) / SR
            k = (np.sin(2 * np.pi * 120 * tt) + 0.5 * _noise(len(tt), 11) * 0.3) * np.exp(-tt * 40)
            i = int(b * SR)
            out[i:i + len(k)] += k
        return out * 0.8
    if name == "bark":
        n = int(1.4 * SR)
        out = np.zeros(n, np.float32)
        for b in (0.05, 0.5):
            tt = np.arange(int(0.22 * SR)) / SR
            f = 420 + 300 * np.exp(-tt * 12)
            k = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.5 + _noise(len(tt), 12) * 0.25
            k = _lp(k.astype(np.float32), 4) * np.sin(np.pi * tt / 0.22) ** 0.5 * np.exp(-tt * 6)
            i = int(b * SR)
            out[i:i + len(k)] += k
        return out * 0.7
    return np.zeros(1, np.float32)


AMBIENT = {"rain", "wind", "traffic", "birds", "crowd", "applause"}
