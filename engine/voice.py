"""Voice direction engine (v2) – makes free Kokoro narration sound more human:
 * a cast: narrator + one voice per character (blended Kokoro voice styles) – dialogue is performed, not read
 * per-line emotional pacing (speed, pauses between clauses/sentences) from the scene's tone
 * dramatic beats: '...' becomes a real pause, lines are split there and re-paced
 * mastering: high-pass, warmth, gentle compression, short room reverb, de-click fades
Dialogue syntax inside a shot's text:  {who|line of dialogue}
"""
import re
import numpy as np
from engine import audio

SR = audio.SR

# tone -> (speed multiplier, sentence pause, clause pause, gain)
TONE = {
    "neutral": (1.00, 0.30, 0.12, 1.00),
    "warm": (0.97, 0.34, 0.14, 0.95),
    "sad": (0.88, 0.48, 0.20, 0.88),
    "cry": (0.84, 0.55, 0.24, 0.85),
    "tense": (0.95, 0.40, 0.10, 1.00),
    "whisper": (0.86, 0.45, 0.18, 0.75),
    "hope": (0.95, 0.38, 0.15, 0.97),
    "joy": (1.04, 0.28, 0.10, 1.05),
    "excited": (1.08, 0.22, 0.08, 1.08),
}
MOOD2TONE = {"sad": "sad", "tense": "tense", "warm": "warm", "hope": "hope", "joy": "joy"}

_STYLE = {}


def style(spec):
    """spec: 'af_heart' or {'af_heart':0.7,'af_bella':0.3}"""
    key = str(spec)
    if key not in _STYLE:
        k = audio.kokoro()
        if isinstance(spec, str):
            _STYLE[key] = k.get_voice_style(spec)
        else:
            tot = sum(spec.values())
            _STYLE[key] = sum(k.get_voice_style(v) * (w / tot) for v, w in spec.items()).astype(np.float32)
    return _STYLE[key]


def parse_parts(text):
    """split shot text into [(who or None, text)]"""
    parts, pos = [], 0
    for m in re.finditer(r"\{(\w+)\|([^}]*)\}", text):
        if m.start() > pos:
            parts.append((None, text[pos:m.start()]))
        parts.append((m.group(1), m.group(2)))
        pos = m.end()
    if pos < len(text):
        parts.append((None, text[pos:]))
    return [(w, t.strip()) for w, t in parts if t.strip(" ,.")]


def display_text(text):
    return re.sub(r"\{(\w+)\|([^}]*)\}", lambda m: "“" + m.group(2) + "”", text)


def synth_line(text, voice_spec, tone, speed_scale):
    """synthesize one part; '...' turns into a real dramatic pause"""
    sp, s_pause, c_pause, gain = TONE.get(tone, TONE["neutral"])
    k = audio.kokoro()
    st = style(voice_spec)
    chunks = [c.strip() for c in re.split(r"\.\.\.|…", audio.clean_text(text))]
    out = []
    for i, ch in enumerate(chunks):
        if not ch.strip(" ,"):
            continue
        y, _ = k.create(ch, voice=st, speed=sp * speed_scale, lang="en-us", sentence_pause=s_pause, clause_pause=c_pause)
        y = y.astype(np.float32)
        nz = np.where(np.abs(y) > 0.006)[0]
        if len(nz):
            y = y[max(0, nz[0] - 200): nz[-1] + 900]
        n = min(240, len(y) // 4)
        if n > 0:
            y[:n] *= np.linspace(0, 1, n)
            y[-n:] *= np.linspace(1, 0, n)
        out.append(y * gain)
        if i < len(chunks) - 1:
            out.append(np.zeros(int(SR * (0.55 if tone in ("sad", "cry", "tense", "whisper") else 0.42)), np.float32))
    return np.concatenate(out) if out else np.zeros(1, np.float32)


def master(x):
    """broadcast-style voice chain: HPF, warmth, compression, small room."""
    x = x.astype(np.float32)
    # high-pass ~70Hz (one-pole)
    a = np.exp(-2 * np.pi * 70 / SR)
    y = np.empty_like(x)
    prev_x = prev_y = 0.0
    # vectorised approximation of a one-pole HPF: x - lowpass(x)
    k = int(SR / 70 / 2)
    lp = np.convolve(x, np.ones(k) / k, "same")
    y = x - lp
    # warmth: add a little low-mid body
    body = np.convolve(y, np.ones(18) / 18, "same")
    y = y + 0.18 * body
    # gentle compression (RMS envelope, 3:1 above threshold)
    w = int(0.02 * SR)
    env = np.sqrt(np.convolve(y * y, np.ones(w) / w, "same") + 1e-9)
    thr = 0.06
    g = np.where(env > thr, (thr + (env - thr) / 3) / env, 1.0)
    y = y * g.astype(np.float32)
    # small room reverb (decaying noise IR)
    rng = np.random.default_rng(3)
    L = int(0.32 * SR)
    ir = rng.normal(0, 1, L).astype(np.float32) * np.exp(-np.arange(L) / (0.07 * SR))
    ir = np.convolve(ir, np.ones(6) / 6, "same")
    ir /= np.sqrt(np.sum(ir ** 2)) + 1e-9
    wet = np.convolve(y, ir)[: len(y)]
    y = y + 0.07 * wet
    return (y / (np.max(np.abs(y)) + 1e-9) * 0.9).astype(np.float32)


def shot_tone(shot, last_mood):
    if shot.get("tone"):
        return shot["tone"]
    emos = [c[2] for c in shot.get("chars", [])]
    if "cry" in emos:
        return "sad"
    return MOOD2TONE.get(last_mood, "neutral")


def narrate_v2(story, speed_scale):
    """returns clips per shot and part timings relative to the clip start"""
    cast = story["cast"]
    mood = None
    shot_clips, shot_parts = [], []
    for s in story["shots"]:
        if s.get("mood"):
            mood = s["mood"]
        tone = shot_tone(s, mood)
        pieces, parts, cur = [], [], 0.0
        for who, txt in parse_parts(s["t"]):
            vspec = cast.get(who, cast["narrator"]) if who else cast["narrator"]
            t2 = tone
            if who and s.get("dtone"):
                t2 = s["dtone"]
            y = synth_line(txt, vspec, t2, speed_scale * (story.get("char_speed", {}).get(who, 1.0) if who else 1.0))
            if pieces:
                gap = np.zeros(int(SR * 0.22), np.float32)
                pieces.append(gap)
                cur += len(gap) / SR
            parts.append((cur, cur + len(y) / SR, txt, who))
            pieces.append(y)
            cur += len(y) / SR
        shot_clips.append(np.concatenate(pieces))
        shot_parts.append(parts)
    return shot_clips, shot_parts
