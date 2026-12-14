"""Experimental Shorts formats (proven elsewhere), rendered locally for free:
  odd   - find the odd one out (emoji/letters), 4 timed levels
  monty - Monty Hall: played 1,000 times live (real simulation)
  bday  - birthday paradox: 1,000 rooms of 23 people (real simulation)
  stare - afterimage illusion (stare at an inverted image, then look at white)
  pause - pause challenges (stopwatch, green zone, scrolling target)
Usage: python3 engine/formats.py <id>     (spec: formats/<id>.json)
"""
import json, math, os, re, subprocess, sys
import numpy as np
import skia
import soundfile as sf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from engine import audio, voice  # noqa: E402
from engine.arena import tone, noise, add, P, ease, center_text, SR, W, H, FPS  # noqa: E402
from engine.flags import draw_flag  # noqa: E402
from engine.text import font_black, font_bold  # noqa: E402

EMOJI = skia.Typeface.MakeFromFile("/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf")
HOST = {"af_heart": 0.75, "af_bella": 0.25}
DEEP = {"bm_george": 0.5, "am_michael": 0.5}
INK = skia.Color(30, 30, 40)
CREAM = skia.Color(246, 242, 232)


def is_emoji(s):
    return any(ord(ch) > 0x2100 for ch in s)


def draw_glyph(c, s, x, y, size, col=INK):
    """draw text or emoji centred at (x,y)."""
    if is_emoji(s):
        f = skia.Font(EMOJI, size)
        w = f.measureText(s)
        c.drawString(s, x - w / 2, y + size * 0.36, f, skia.Paint(AntiAlias=True))
    else:
        f = font_black(size)
        w = f.measureText(s)
        c.drawString(s, x - w / 2, y + size * 0.36, f, P(col))


class Ctx:
    def __init__(self, spec):
        self.spec = spec
        self.style = voice.style(spec.get("voice") == "deep" and DEEP or HOST)
        self.speed = spec.get("vo_speed", 1.08)
        self.cache = {}

    def tts(self, txt):
        if txt not in self.cache:
            self.cache[txt] = voice.master(audio.tts(txt, self.style, self.speed))
        return self.cache[txt]

    def dur(self, txt):
        return len(self.tts(txt)) / SR


def bed(T, bpm=100, notes=(60, 64, 67, 72), vol=0.07, seed=0):
    """soft pluck arpeggio loop."""
    buf = np.zeros(int(T * SR) + SR, np.float32)
    step = 60 / bpm / 2
    k, t = 0, 0.0
    while t < T:
        n = notes[k % len(notes)]
        add(buf, t, tone(440 * 2 ** ((n - 69) / 12), 0.5, vol, 6))
        if k % 4 == 0:
            add(buf, t, tone(440 * 2 ** ((notes[0] - 81) / 12), 0.9, vol * 1.4, 3))
        t += step
        k += 1
    return buf


def tick():
    return tone(1800, 0.04, 0.12, 60)


def ding():
    return tone(1318.5, 0.8, 0.25, 4)


def whoosh():
    sw = np.arange(int(0.35 * SR)) / SR
    return (0.12 * np.sin(2 * np.pi * (200 + 1200 * sw) * sw) * np.exp(-5 * sw)).astype(np.float32)


def caption(c, txt, y, size=54, col=skia.Color(255, 225, 70)):
    ft = font_black(size)
    words, rows, cur = txt.upper().split(), [], ""
    for wd in words:
        if ft.measureText(cur + " " + wd) > 960 and cur:
            rows.append(cur)
            cur = wd
        else:
            cur = (cur + " " + wd).strip()
    rows.append(cur)
    for j, row in enumerate(rows):
        center_text(c, row, y + j * (size + 10), ft, col, stroke=11)


# ------------------------------------------------------------------ formats
def fmt_odd(spec, X):
    rng = np.random.default_rng(spec.get("seed", 1))
    levels = spec["levels"]
    lines, sfx = [], []
    hook_vo = spec.get("hook_vo", "Find the odd one out. Four levels. Go!")
    lines.append((0.0, hook_vo))
    t = 0.3
    sched = []
    for i, lv in enumerate(levels):
        d = lv.get("secs", [6, 5, 5, 4][min(i, 3)])
        cols, rows = lv["cols"], lv["rows"]
        odd = int(rng.integers(cols * rows))
        sched.append((t, t + d, t + d + 1.4, lv, odd))
        for s in range(int(d)):
            sfx.append((t + s + 1 - 0.001 * 0, tick()))
        sfx.append((t + d, ding()))
        if i > 0:
            lines.append((t + 0.05, f"Level {i + 1}."))
        t += d + 1.4
    end = t
    cta = spec.get("cta_vo", "How many did you find? Comment your score!")
    lines.append((end + 0.1, cta))
    T = end + 0.4 + X.dur(cta) + 0.6
    hook = spec.get("hook", ["FIND THE ODD ONE OUT", "CAN YOU FIND ALL 4?"])

    def draw(c, tv):
        c.clear(CREAM)
        cur = None
        for s in sched:
            if s[0] - 0.3 <= tv < s[2]:
                cur = s
        if cur is None and tv >= end:
            c.clear(skia.Color(35, 30, 60))
            center_text(c, "HOW MANY", 760, font_black(130), skia.ColorWHITE, stroke=14)
            center_text(c, "DID YOU FIND?", 900, font_black(120), skia.Color(255, 210, 60), stroke=14)
            center_text(c, "COMMENT YOUR SCORE", 1060, font_black(70), skia.ColorWHITE, stroke=10)
            center_text(c, "0/4  1/4  2/4  3/4  4/4", 1180, font_bold(56), skia.Color(200, 200, 230), stroke=6)
            return
        if cur is None:
            cur = sched[0]
        t0, t1, t2, lv, odd = cur
        cols, rows = lv["cols"], lv["rows"]
        cell = min(960 / cols, 880 / rows)
        gx, gy = (W - cell * cols) / 2, 470 + (880 - cell * rows) / 2
        sz = cell * 0.78
        for k in range(cols * rows):
            x, y = gx + (k % cols + 0.5) * cell, gy + (k // cols + 0.5) * cell
            draw_glyph(c, lv["odd"] if k == odd else lv["base"], x, y, sz)
        li = sched.index(cur) + 1
        lvl = f"LEVEL {li}/{len(sched)}"
        f = font_black(92)
        c.drawString(lvl, (W - f.measureText(lvl)) / 2, 340, f, P(INK))
        if tv < t1:
            frac = max(0.0, min(1.0, (t1 - tv) / (t1 - t0)))
            c.drawRoundRect(skia.Rect.MakeXYWH(90, 385, 900, 34), 17, 17, P(skia.Color(220, 214, 200)))
            col = skia.Color(60, 190, 90) if frac > 0.35 else skia.Color(235, 60, 70)
            c.drawRoundRect(skia.Rect.MakeXYWH(90, 385, 900 * frac, 34), 17, 17, P(col))
            sec = str(int(math.ceil(t1 - tv))) if tv >= t0 else ""
            f2 = font_black(60)
            c.drawString(sec, W - 80 - f2.measureText(sec), 220, f2, P(col))
        else:
            x, y = gx + (odd % cols + 0.5) * cell, gy + (odd // cols + 0.5) * cell
            k_ = ease((tv - t1) / 0.25)
            c.drawCircle(x, y, cell * (1.6 - 0.9 * k_), skia.Paint(AntiAlias=True, Color=skia.Color(235, 40, 60),
                                                                 Style=skia.Paint.kStroke_Style, StrokeWidth=10))
        if tv < 2.6:
            al = 255 * (1 - ease((tv - 2.2) / 0.4))
            c.drawRect(skia.Rect.MakeXYWH(0, 1400, W, 260), P(skia.Color(35, 30, 60), al * 0.9))
            center_text(c, hook[0], 1500, font_black(76), skia.ColorWHITE, stroke=0, alpha=al)
            center_text(c, hook[1], 1600, font_black(64), skia.Color(255, 210, 60), stroke=0, alpha=al)
    return T, draw, lines, sfx, dict(bpm=110, notes=(60, 64, 67, 71))


def doors(c, cx, cy, w, h, state, pick=None, labels=True):
    """state: list of 3 of None/'goat'/'car' (None = closed)."""
    for i in range(3):
        x = cx + (i - 1) * (w + 30)
        r = skia.Rect.MakeXYWH(x - w / 2, cy - h / 2, w, h)
        if state[i] is None:
            c.drawRoundRect(r, 16, 16, P(skia.Color(150, 90, 50)))
            c.drawRoundRect(r.makeInset(w * 0.1, h * 0.06), 10, 10, P(skia.Color(175, 110, 62)))
            c.drawCircle(x + w * 0.3, cy, w * 0.05, P(skia.Color(250, 210, 80)))
            if labels:
                f = font_black(int(w * 0.45))
                c.drawString(str(i + 1), x - f.measureText(str(i + 1)) / 2, cy - h * 0.1, f, P(skia.Color(255, 240, 220)))
        else:
            c.drawRoundRect(r, 16, 16, P(skia.Color(40, 30, 30)))
            draw_glyph(c, "🐐" if state[i] == "goat" else "🚗", x, cy, w * 0.7)
        if pick == i:
            c.drawRoundRect(r.makeOutset(10, 10), 22, 22, skia.Paint(AntiAlias=True, Color=skia.Color(255, 210, 60),
                                                                    Style=skia.Paint.kStroke_Style, StrokeWidth=10))


def fmt_monty(spec, X):
    rng = np.random.default_rng(spec.get("seed", 7))
    N = spec.get("games", 1000)
    car = rng.integers(3, size=N)
    pick = rng.integers(3, size=N)
    stay_win = np.cumsum(car == pick)
    switch_win = np.cumsum(car != pick)
    v1 = "You pick a door. The host opens another door. A goat. Do you switch?"
    v2 = "Your brain says fifty fifty. So let's play it one thousand times."
    pct = switch_win[-1] / N * 100
    v3 = f"Switching won {pct:.0f} percent of the time. Two out of three!"
    v4 = spec.get("cta_vo", "Still don't believe it? Argue with me in the comments.")
    t1 = X.dur(v1) + 0.3
    t2 = t1 + X.dur(v2) + 0.2
    ts_end = t2 + 9.0
    lines = [(0.0, v1), (t1, v2), (ts_end + 0.2, v3), (ts_end + 0.4 + X.dur(v3), v4)]
    T = ts_end + 0.4 + X.dur(v3) + 0.2 + X.dur(v4) + 0.8
    sfx = [(t1 * 0.45, whoosh()), (ts_end, ding())]
    for k in range(60):
        sfx.append((t2 + 9.0 * (k / 60) ** 1.0, tick()))

    def game_at(tv):  # games done by time tv (accelerating)
        u = max(0.0, min(1.0, (tv - t2) / 9.0))
        return int(N * u ** 2.2)

    def draw(c, tv):
        c.clear(skia.Color(24, 28, 52))
        if tv < t2:
            st = [None, None, None]
            if tv > t1 * 0.45:
                st[2] = "goat"
            doors(c, W / 2, 900, 280, 470, st, pick=0 if tv > t1 * 0.2 else None)
            if tv > t1 * 0.2:
                center_text(c, "YOUR PICK", 1210, font_black(54), skia.Color(255, 210, 60), stroke=0)
            center_text(c, "STAY OR SWITCH?", 320, font_black(110), skia.ColorWHITE, stroke=12)
            center_text(c, "YOUR BRAIN SAYS 50/50", 430, font_black(62), skia.Color(255, 210, 60), stroke=10)
            if tv > t1:
                center_text(c, "LET'S PLAY 1,000 TIMES", 1420, font_black(66), skia.ColorWHITE, stroke=10)
            return
        g = game_at(tv)
        gi = max(0, min(N - 1, g - 1))
        st = ["goat"] * 3
        st[car[gi]] = "car"
        doors(c, W / 2, 560, 200, 300, st, pick=int(pick[gi]), labels=False)
        center_text(c, f"GAME {g:,}", 300, font_black(96), skia.ColorWHITE, stroke=12)
        sw, sy = (switch_win[gi] if g else 0), (stay_win[gi] if g else 0)
        for j, (name, val, col) in enumerate((("STAY", sy, skia.Color(90, 150, 255)), ("SWITCH", sw, skia.Color(70, 220, 120)))):
            y = 900 + j * 230
            c.drawString(name, 90, y, font_black(64), P(skia.ColorWHITE))
            frac = val / max(1, g)
            c.drawRoundRect(skia.Rect.MakeXYWH(90, y + 25, 900, 70), 20, 20, P(skia.Color(60, 64, 96)))
            c.drawRoundRect(skia.Rect.MakeXYWH(90, y + 25, max(40, 900 * frac), 70), 20, 20, P(col))
            txt = f"{val:,} WINS  {frac * 100:.1f}%" if g else "0 WINS"
            f = font_black(52)
            c.drawString(txt, 990 - f.measureText(txt), y, f, P(col))
        if tv >= ts_end:
            al = 255 * ease((tv - ts_end) / 0.4)
            center_text(c, "SWITCH WINS 2 OF 3", 1450, font_black(84), skia.Color(70, 220, 120), stroke=12, alpha=al)
            if tv >= ts_end + 0.4 + X.dur(v3):
                center_text(c, "STILL DON'T BELIEVE IT?", 1570, font_black(56), skia.ColorWHITE, stroke=10)
                center_text(c, "COMMENT BELOW", 1650, font_black(56), skia.Color(255, 210, 60), stroke=10)
    return T, draw, lines, sfx, dict(bpm=96, notes=(57, 60, 64, 67))


def fmt_bday(spec, X):
    rng = np.random.default_rng(spec.get("seed", 23))
    N, K = spec.get("rooms", 1000), spec.get("people", 23)
    rooms = rng.integers(365, size=(N, K))
    hit = np.array([len(set(r)) < K for r in rooms])
    cum = np.cumsum(hit)
    v1 = f"Twenty three people in a room. What are the odds two of them share a birthday?"
    v2 = "It sounds tiny. Let's fill one thousand rooms and check."
    pct = cum[-1] / N * 100
    v3 = f"{pct:.0f} percent of the rooms had a match. About half, with just twenty three people."
    v4 = spec.get("cta_vo", "Did you guess higher or lower? Comment below!")
    t1 = X.dur(v1) + 0.3
    t2 = t1 + X.dur(v2) + 0.2
    ts_end = t2 + 9.0
    lines = [(0.0, v1), (t1, v2), (ts_end + 0.2, v3), (ts_end + 0.4 + X.dur(v3), v4)]
    T = ts_end + 0.4 + X.dur(v3) + 0.2 + X.dur(v4) + 0.8
    sfx = [(ts_end, ding())] + [(t2 + 9.0 * k / 50, tick()) for k in range(50)]

    def room_at(tv):
        u = max(0.0, min(1.0, (tv - t2) / 9.0))
        return int(N * u ** 2.4)

    def draw(c, tv):
        c.clear(skia.Color(250, 246, 238))
        g = room_at(tv)
        ri = max(0, min(N - 1, g - 1))
        days = rooms[ri] if tv >= t2 else rooms[0][: max(0, min(K, int((tv / max(t1, 0.1)) * K)))]
        cnt = {}
        for d in days:
            cnt[d] = cnt.get(d, 0) + 1
        # calendar: 365 cells, 19 x 20
        cs, gx, gy = 48, (W - 19 * 48) / 2, 560
        for d in range(365):
            x, y = gx + (d % 19) * cs, gy + (d // 19) * cs
            n = cnt.get(d, 0)
            col = skia.Color(225, 220, 208) if n == 0 else (skia.Color(240, 60, 70) if n > 1 else skia.Color(70, 130, 240))
            c.drawRoundRect(skia.Rect.MakeXYWH(x + 3, y + 3, cs - 6, cs - 6), 8, 8, P(col))
        if tv < t2:
            center_text(c, "23 PEOPLE IN A ROOM", 300, font_black(92), INK, stroke=0)
            center_text(c, "DO 2 SHARE A BIRTHDAY?", 410, font_black(70), skia.Color(240, 60, 70), stroke=0)
            if tv > t1:
                center_text(c, "LET'S TEST 1,000 ROOMS", 1620, font_black(66), INK, stroke=0)
        else:
            center_text(c, f"ROOM {g:,}", 300, font_black(96), INK, stroke=0)
            m = cum[ri] if g else 0
            txt = f"MATCH IN {m:,} ROOMS = {m / max(g, 1) * 100:.1f}%"
            center_text(c, txt, 420, font_black(60), skia.Color(240, 60, 70), stroke=0)
        c.drawCircle(150, 1560, 16, P(skia.Color(70, 130, 240)))
        c.drawString("BIRTHDAY", 180, 1578, font_bold(44), P(INK))
        c.drawCircle(560, 1560, 16, P(skia.Color(240, 60, 70)))
        c.drawString("SHARED!", 590, 1578, font_bold(44), P(INK))
        if tv >= ts_end:
            al = 255 * ease((tv - ts_end) / 0.4)
            c.drawRect(skia.Rect.MakeXYWH(0, 1640, W, 200), P(skia.Color(35, 30, 60), al * 0.92))
            center_text(c, f"≈ {pct:.0f}% — ABOUT HALF!", 1735, font_black(76), skia.Color(255, 210, 60), stroke=0, alpha=al)
            center_text(c, "GUESSED LOWER? COMMENT", 1810, font_black(52), skia.ColorWHITE, stroke=0, alpha=al)
    return T, draw, lines, sfx, dict(bpm=104, notes=(62, 66, 69, 74))


INVERT = skia.ColorFilters.Matrix([-1, 0, 0, 0, 1,
                                   0, -1, 0, 0, 1,
                                   0, 0, -1, 0, 1,
                                   0, 0, 0, 1, 0])


def fmt_stare(spec, X):
    S = spec.get("stare", 15)
    v1 = spec.get("hook_vo", "Stare at the black dot for fifteen seconds. Don't blink.")
    v2 = "Now look at the white."
    v3 = spec.get("cta_vo", "What colors did you see? Comment below!")
    t0 = 0.0
    tw = S + 0.6  # switch to white
    lines = [(0.2, v1), (tw + 0.1, v2), (tw + 4.2, v3)]
    T = tw + 4.2 + X.dur(v3) + 0.8
    sfx = [(tw, ding())] + [(1 + k, tone(660, 0.05, 0.05, 40)) for k in range(int(S))]

    def draw(c, tv):
        if tv < tw:
            c.clear(skia.Color(128, 128, 128))
            c.saveLayer(None, skia.Paint(ColorFilter=INVERT))
            if spec.get("flag"):
                draw_flag(c, spec["flag"], W / 2, 900, 400)
            else:
                draw_glyph(c, spec["emoji"], W / 2, 880, 680)
            c.restore()
            c.drawCircle(W / 2, 900, 12, P(skia.ColorBLACK))
            left = max(0, math.ceil(tw - 0.6 - tv))
            center_text(c, "STARE AT THE DOT", 260, font_black(96), skia.ColorWHITE, stroke=12)
            center_text(c, str(left) if left > 0 else "NOW", 420, font_black(120), skia.Color(255, 210, 60), stroke=12)
            center_text(c, spec.get("sub", "DON'T BLINK"), 1450, font_black(60), skia.ColorWHITE, stroke=10)
        else:
            c.clear(skia.Color(245, 245, 245))
            c.drawCircle(W / 2, 900, 12, P(skia.Color(60, 60, 60)))
            if tv > tw + 3.6:
                center_text(c, "WHAT DID YOU SEE?", 300, font_black(84), INK, stroke=0)
                center_text(c, "COMMENT THE COLORS", 1500, font_black(64), skia.Color(200, 40, 60), stroke=0)
    return T, draw, lines, sfx, dict(bpm=70, notes=(57, 64, 69, 64), vol=0.09)


def fmt_pause(spec, X):
    rounds = spec["rounds"]
    lines = [(0.0, spec.get("hook_vo", "Three pause challenges. Ready?"))]
    t = X.dur(lines[0][1]) + 0.3
    sched, sfx = [], []
    for i, rd in enumerate(rounds):
        vo = rd["vo"]
        lines.append((t, vo))
        d = rd.get("secs", 4.5)
        start = t + X.dur(vo) + 0.15
        sched.append((t, start, start + d, rd))
        sfx.append((start, tone(990, 0.15, 0.15, 12)))
        t = start + d + 0.3
    cta = spec.get("cta_vo", "Screenshot your best one and comment your score out of three!")
    lines.append((t, cta))
    T = t + X.dur(cta) + 0.8
    end = t

    def draw(c, tv):
        c.clear(skia.Color(18, 20, 34))
        cur = None
        for s in sched:
            if s[0] <= tv < s[2] + 0.3:
                cur = s
        if tv < sched[0][0]:
            center_text(c, "PAUSE CHALLENGE", 760, font_black(110), skia.ColorWHITE, stroke=12)
            center_text(c, "3 ROUNDS. CAN YOU NAIL ALL?", 880, font_black(60), skia.Color(255, 210, 60), stroke=10)
            return
        if cur is None:
            center_text(c, "HOW MANY DID", 780, font_black(110), skia.ColorWHITE, stroke=12)
            center_text(c, "YOU NAIL?", 910, font_black(110), skia.Color(255, 210, 60), stroke=12)
            center_text(c, "COMMENT 0/3 TO 3/3", 1060, font_black(64), skia.ColorWHITE, stroke=10)
            return
        ta, ts, te, rd = cur
        i = sched.index(cur) + 1
        center_text(c, f"ROUND {i}/{len(sched)}", 230, font_black(70), skia.Color(150, 160, 200), stroke=0)
        center_text(c, rd["title"], 360, font_black(84), skia.ColorWHITE, stroke=12)
        u = max(0.0, tv - ts)
        kind = rd["kind"]
        if kind == "watch":
            val = min(u, te - ts)
            txt = f"{val:05.2f}"
            f = font_black(260)
            col = skia.Color(70, 220, 120) if abs(val - rd["target"]) < 0.001 else skia.ColorWHITE
            c.drawString(txt, (W - f.measureText(txt)) / 2, 1000, f, P(col))
            center_text(c, f"TARGET {rd['target']:.2f}", 1200, font_black(70), skia.Color(255, 210, 60), stroke=0)
        elif kind == "bar":
            x0, x1, y = 90, 990, 950
            c.drawRoundRect(skia.Rect.MakeLTRB(x0, y - 50, x1, y + 50), 25, 25, P(skia.Color(70, 70, 100)))
            gz = rd.get("zone", 0.045)
            cx = (x0 + x1) / 2
            c.drawRect(skia.Rect.MakeLTRB(cx - gz * 900 / 2, y - 50, cx + gz * 900 / 2, y + 50), P(skia.Color(70, 220, 120)))
            ph = (math.sin(u * rd.get("speed", 5.5)) + 1) / 2
            nx = x0 + ph * (x1 - x0)
            c.drawRoundRect(skia.Rect.MakeLTRB(nx - 8, y - 85, nx + 8, y + 85), 6, 6, P(skia.ColorWHITE))
        elif kind == "scroll":
            items = rd["items"]
            sz = 220
            off = (u * rd.get("speed", 1400)) % (len(items) * (sz + 40))
            for k in range(len(items) * 3):
                x = k * (sz + 40) - off
                if -sz < x < W + sz:
                    draw_glyph(c, items[k % len(items)], x, 950, sz)
            c.drawRect(skia.Rect.MakeLTRB(W / 2 - 140, 790, W / 2 + 140, 1110), skia.Paint(
                AntiAlias=True, Color=skia.Color(255, 210, 60), Style=skia.Paint.kStroke_Style, StrokeWidth=10))
        if tv < ts:
            center_text(c, "GET READY...", 1400, font_black(64), skia.Color(150, 160, 200), stroke=0)
        else:
            center_text(c, "PAUSE NOW!", 1400, font_black(72), skia.Color(255, 80, 100), stroke=10)
    return T, draw, lines, sfx, dict(bpm=124, notes=(60, 63, 67, 70))


FORMATS = {"odd": fmt_odd, "monty": fmt_monty, "bday": fmt_bday, "stare": fmt_stare, "pause": fmt_pause}


# ------------------------------------------------------------------ produce
def produce(vid):
    spec = json.load(open(os.path.join(ROOT, "formats", vid + ".json")))
    out_dir = os.path.join(ROOT, "output", vid)
    os.makedirs(out_dir, exist_ok=True)
    X = Ctx(spec)
    T, draw, lines, sfx, mus = FORMATS[spec["format"]](spec, X)
    # place voice lines without overlap
    placed, cur = [], 0.0
    for (at, txt) in lines:
        w = X.tts(txt)
        at = max(at, cur)
        placed.append((at, txt, w))
        cur = at + len(w) / SR + 0.1
    T = max(T, cur + 0.5)
    music = bed(T, mus.get("bpm", 100), mus.get("notes", (60, 64, 67, 72)), mus.get("vol", 0.07))
    fx = np.zeros_like(music)
    for (at, x) in sfx:
        add(fx, at, x)
    vo = np.zeros_like(music)
    for (at, txt, w) in placed:
        add(vo, at, w)
    env = np.convolve(np.abs(vo), np.ones(2400) / 2400, "same")
    duck = 1 - 0.6 * np.clip(env / 0.05, 0, 1)
    mix = (music * duck + fx + vo)[: int(T * SR)]
    mix = (mix / (np.abs(mix).max() + 1e-9) * 0.9).astype(np.float32)
    wav = os.path.join(out_dir, "mix.wav")
    sf.write(wav, mix, SR)
    mp4 = os.path.join(out_dir, vid + ".mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-b:a", "192k", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-shortest", "-movflags", "+faststart", mp4],
                          stdin=subprocess.PIPE)
    surf = skia.Surface(W, H)
    c = surf.getCanvas()
    for f in range(int(T * FPS)):
        draw(c, f / FPS)
        ff.stdin.write(surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType).tobytes())
    ff.stdin.close()
    ff.wait()
    # QC
    def probe(a):
        return subprocess.run(["ffprobe", "-v", "error"] + a + [mp4], capture_output=True, text=True).stdout.strip()
    dur = float(probe(["-show_entries", "format=duration", "-of", "csv=p=0"]) or 0)
    lo, hi = spec.get("target", [15, 45])
    r3 = subprocess.run(["ffmpeg", "-v", "info", "-i", mp4, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r3)
    lufs = float(m[-1]) if m else -99
    from spellchecker import SpellChecker
    spc = SpellChecker()
    spc.word_frequency.load_words(["emoji", "screenshot", "emojis"] + [w.lower() for w in spec.get("words", [])])
    toks = {re.sub(r"[^A-Za-z']", "", w).lower().strip("'") for (_, txt, _) in placed for w in txt.split()}
    bad = sorted(spc.unknown({x for x in toks if x}))
    res = {"duration": {"ok": lo <= dur <= hi, "value": round(dur, 1), "target": [lo, hi]},
           "format_9x16_1080x1920": {"ok": probe(["-select_streams", "v", "-show_entries", "stream=width,height", "-of", "csv=p=0"]) == "1080,1920", "value": "1080x1920"},
           "audio_present": {"ok": probe(["-select_streams", "a", "-show_entries", "stream=codec_name", "-of", "csv=p=0"]) == "aac", "value": "aac"},
           "loudness_ok": {"ok": -17 <= lufs <= -11, "value": lufs},
           "caption_spelling": {"ok": not bad, "value": bad},
           "cta_spoken": {"ok": "comment" in placed[-1][1].lower(), "value": placed[-1][1]}}
    res["all_passed"] = all(v["ok"] for v in res.values())
    json.dump(res, open(os.path.join(out_dir, "qc.json"), "w"), indent=1)
    print(json.dumps({"id": vid, "dur": round(dur, 1), "passed": res["all_passed"],
                      "fail": {k: v["value"] for k, v in res.items() if isinstance(v, dict) and not v["ok"]}}))



# ------------------------------------------------------------------ batch-2 formats
def fmt_scale(spec, X):
    """'scale shock': each step zooms out a timeline so the previous value shrinks to a dot."""
    steps = spec["steps"]  # [{label, value (in base units), answer, vo}]
    lines, sched = [], []
    t = 0.0
    for i, s in enumerate(steps):
        lines.append((t, s["vo"]))
        d = max(3.2, X.dur(s["vo"]) + 0.5)
        sched.append((t, t + d, s))
        t += d
    cta = spec.get("cta_vo", "Which one surprised you most? Comment below!")
    lines.append((t, cta))
    T = t + X.dur(cta) + 0.8
    sfx = [(a, whoosh()) for (a, _, _) in sched[1:]] + [(a + 0.9, ding()) for (a, _, _) in sched]
    cols = [skia.Color(90, 200, 255), skia.Color(120, 230, 140), skia.Color(255, 200, 70), skia.Color(255, 90, 110), skia.Color(200, 130, 255)]

    def draw(c, tv):
        c.clear(skia.Color(16, 18, 32))
        cur = 0
        for k, (a, b, s) in enumerate(sched):
            if tv >= a:
                cur = k
        a, b, s = sched[cur]
        prev_max = sched[cur - 1][2]["value"] if cur else s["value"]
        z = ease((tv - a) / 0.8)
        scale_max = math.exp(math.log(prev_max) + (math.log(s["value"]) - math.log(prev_max)) * z)
        center_text(c, spec.get("title", "HOW LONG IS..."), 230, font_black(80), skia.Color(150, 160, 200), stroke=0)
        for k in range(cur + 1):
            sv = sched[k][2]
            y = 470 + k * 255
            frac = sv["value"] / scale_max
            c.drawString(sv["label"], 90, y, font_black(60), P(skia.ColorWHITE))
            c.drawRoundRect(skia.Rect.MakeXYWH(90, y + 25, 900, 56), 18, 18, P(skia.Color(45, 48, 75)))
            wbar = max(12, 900 * min(1.0, frac))
            c.drawRoundRect(skia.Rect.MakeXYWH(90, y + 25, wbar, 56), 18, 18, P(cols[k % len(cols)]))
            if k < cur or tv - a > 0.9:
                al = 255 if k < cur else 255 * ease((tv - a - 0.9) / 0.3)
                f = font_black(52)
                c.drawString(sv["answer"], 90, y + 140, f, P(cols[k % len(cols)], al))
        if s.get("note") and tv - a > 1.6:
            caption(c, s["note"], 1500, 50, skia.ColorWHITE)
        if spec.get("hook") and tv < 2.6:
            al = 255 * (1 - ease((tv - 2.2) / 0.4))
            center_text(c, spec["hook"][0], 1420, font_black(96), skia.ColorWHITE, stroke=12, alpha=al)
            center_text(c, spec["hook"][1], 1540, font_black(96), skia.Color(255, 90, 110), stroke=12, alpha=al)
        if tv >= sched[-1][1]:
            caption(c, "WHICH ONE SURPRISED YOU? COMMENT", 1700, 56)
    return T, draw, lines, sfx, dict(bpm=96, notes=(57, 64, 67, 71))


def fmt_wyr(spec, X):
    qs = spec["questions"]  # [{a, ae, b, be}]
    lines = [(0.0, spec.get("hook_vo", "Would you rather? You have five seconds each. Go!"))]
    t = X.dur(lines[0][1]) + 0.2
    sched, sfx = [], []
    for i, q in enumerate(qs):
        vo = f"{q['a']}, or {q['b']}?"
        lines.append((t, vo))
        d = max(spec.get("secs", 4.5), X.dur(vo) + 1.6)
        sched.append((t, t + d, q))
        for s in range(1, int(d)):
            sfx.append((t + s, tick()))
        sfx.append((t + d - 0.05, whoosh()))
        t += d
    cta = spec.get("cta_vo", "Comment your answers, like A, B, A, B!")
    lines.append((t, cta))
    T = t + X.dur(cta) + 0.8
    RED, BLUE = skia.Color(226, 58, 72), skia.Color(40, 110, 230)

    def draw(c, tv):
        cur = None
        for s in sched:
            if s[0] <= tv < s[1]:
                cur = s
        if cur is None and tv < sched[0][0]:
            cur = sched[0]
        if cur is None:
            c.clear(skia.Color(25, 25, 40))
            center_text(c, "COMMENT YOUR", 780, font_black(110), skia.ColorWHITE, stroke=12)
            center_text(c, "ANSWERS", 900, font_black(110), skia.Color(255, 210, 60), stroke=12)
            center_text(c, "A or B?", 1040, font_black(84), skia.ColorWHITE, stroke=10)
            return
        a, b, q = cur
        i = sched.index(cur) + 1
        c.drawRect(skia.Rect.MakeLTRB(0, 0, W, H / 2), P(RED))
        c.drawRect(skia.Rect.MakeLTRB(0, H / 2, W, H), P(BLUE))
        for (txt, em, y0, lab) in ((q["a"], q["ae"], 0, "A"), (q["b"], q["be"], H / 2, "B")):
            draw_glyph(c, em, W / 2, y0 + 330, 230)
            caption(c, txt, y0 + 600, 62, skia.ColorWHITE)
            f = font_black(90)
            c.drawString(lab, 60, y0 + 140, f, P(skia.Color(255, 255, 255, ), 110))
        c.drawCircle(W / 2, H / 2, 95, P(skia.Color(20, 20, 30)))
        center_text(c, "OR", H / 2 + 26, font_black(70), skia.ColorWHITE, stroke=0)
        left = max(0, b - tv)
        center_text(c, f"{i}/{len(sched)}", 120, font_black(54), skia.ColorWHITE, stroke=8)
        center_text(c, str(math.ceil(left)) if tv >= a else "", 1860, font_black(70), skia.ColorWHITE, stroke=8)
        if tv < 2.4:
            c.drawRoundRect(skia.Rect.MakeXYWH(90, H / 2 - 210, 900, 100), 30, 30, P(skia.Color(20, 20, 30), 230))
            center_text(c, "WOULD YOU RATHER?", H / 2 - 137, font_black(70), skia.Color(255, 210, 60), stroke=0)
    return T, draw, lines, sfx, dict(bpm=118, notes=(60, 64, 67, 72))


def dancer(c, x, y, s, ph, col):
    p = skia.Paint(AntiAlias=True, Color=col, StrokeWidth=s * 0.12, StrokeCap=skia.Paint.kRound_Cap)
    c.drawCircle(x, y - s * 1.55, s * 0.22, P(col))
    hip = (x + math.sin(ph) * s * 0.08, y - s * 0.55)
    neck = (x + math.sin(ph * 0.7) * s * 0.12, y - s * 1.28)
    c.drawLine(*neck, *hip, p)
    for k, sgn in ((0, 1), (1, -1)):
        a = ph + k * math.pi
        c.drawLine(*neck, neck[0] + sgn * s * 0.45, neck[1] - s * 0.35 * math.sin(a) - s * 0.1, p)
        c.drawLine(*hip, hip[0] + sgn * s * 0.3, y - s * 0.05 * max(0, math.sin(a)) * 3, p)


def fmt_mystery(spec, X):
    beats = spec["beats"]  # [{vo, stamp?, big?, crowd?}]
    lines, sched = [], []
    t = 0.0
    for bt in beats:
        lines.append((t, bt["vo"]))
        d = X.dur(bt["vo"]) + 0.35
        sched.append((t, t + d, bt))
        t += d
    T = t + 0.8
    sfx = [(a, tone(110, 1.2, 0.25, 2)) for (a, _, _) in sched]
    rng = np.random.default_rng(5)
    pos = [(rng.uniform(80, 1000), rng.uniform(1150, 1450), rng.uniform(0, 6.28), rng.uniform(0.7, 1.15)) for _ in range(60)]

    def draw(c, tv):
        c.clear(skia.Color(38, 28, 22))
        g = skia.GradientShader.MakeRadial((W / 2, 900), 1100, [skia.Color(120, 86, 52), skia.Color(30, 20, 14)])
        c.drawPaint(skia.Paint(Shader=g))
        cur = sched[-1]
        for s in sched:
            if s[0] <= tv < s[1]:
                cur = s
        a, b, bt = cur
        n = bt.get("crowd", 1)
        n_prev = n
        for s in sched:
            if s is cur:
                break
            n_prev = s[2].get("crowd", n_prev)
        shown = int(n_prev + (n - n_prev) * ease((tv - a) / 1.5))
        for k in range(min(shown, len(pos))):
            x, y, ph, sz = pos[k] if k else (W / 2, 1380, 0, 1.4)
            dancer(c, x, y, 120 * sz, tv * (7 + k % 3) + ph, skia.Color(20, 12, 8))
        if bt.get("stamp"):
            center_text(c, bt["stamp"], 250, font_black(66), skia.Color(255, 220, 160), stroke=10)
        if bt.get("big"):
            al = 255 * ease((tv - a) / 0.3)
            center_text(c, bt["big"], 520, font_black(120), skia.ColorWHITE, stroke=14, alpha=al)
        cap = bt.get("cap", bt["vo"])
        caption(c, cap, 1620, 50, skia.Color(255, 230, 170))
    return T, draw, lines, sfx, dict(bpm=72, notes=(57, 60, 64, 63), vol=0.09)


FORMATS.update({"scale": fmt_scale, "wyr": fmt_wyr, "mystery": fmt_mystery})


# ------------------------------------------------------------------ quiz (gamer trivia)
def fmt_quiz(spec, X):
    qs = spec["questions"]  # [{q, opts[4], ans idx, say}]
    lines = [(0.0, spec["hook_vo"])]
    t = X.dur(lines[0][1]) + 0.15
    sched, sfx = [], []
    for q in qs:
        lines.append((t, q["q_vo"]))
        t_open = t + X.dur(q["q_vo"]) + 0.1
        t_rev = t_open + spec.get("secs", 3.0)
        for s in range(int(spec.get("secs", 3.0))):
            sfx.append((t_open + s, tick()))
        sfx.append((t_rev, ding()))
        lines.append((t_rev + 0.1, q["say"]))
        t_end = t_rev + 0.2 + X.dur(q["say"]) + 0.35
        sched.append((t, t_open, t_rev, t_end, q))
        t = t_end
    cta = spec.get("cta_vo", "How many did you get? Comment your score!")
    lines.append((t, cta))
    T = t + X.dur(cta) + 0.8
    BG, ACC = skia.Color(*spec.get("bg", (22, 28, 48))), skia.Color(*spec.get("acc", (255, 210, 60)))
    TILE = [skia.Color(226, 58, 72), skia.Color(40, 110, 230), skia.Color(240, 160, 30), skia.Color(150, 70, 210)]
    GREEN = skia.Color(40, 190, 90)

    def draw(c, tv):
        c.clear(BG)
        cur = next((s for s in sched if s[0] <= tv < s[3]), None)
        if cur is None and tv < sched[0][0]:
            cur = sched[0]
        if cur is None:
            center_text(c, "HOW MANY", 760, font_black(120), skia.ColorWHITE, stroke=12)
            center_text(c, "DID YOU GET?", 890, font_black(120), ACC, stroke=12)
            center_text(c, "COMMENT YOUR SCORE", 1040, font_black(62), skia.ColorWHITE, stroke=8)
            center_text(c, "  ".join(f"{k}/{len(sched)}" for k in range(len(sched) + 1)), 1140, font_black(48), skia.Color(200, 200, 220), stroke=0)
            return
        t0, to, tr, te, q = cur
        i = sched.index(cur) + 1
        center_text(c, spec.get("label", "QUIZ"), 150, font_black(52), ACC, stroke=0)
        center_text(c, f"QUESTION {i}/{len(sched)}", 225, font_black(46), skia.Color(200, 200, 220), stroke=0)
        caption(c, q["q"], 420, 66, skia.ColorWHITE)
        for k, o in enumerate(q["opts"]):
            y = 760 + k * 185
            col = TILE[k]
            a = 255
            if tv >= tr:
                col = GREEN if k == q["ans"] else skia.Color(70, 70, 85)
            r = skia.Rect.MakeXYWH(110, y, 860, 150)
            c.drawRoundRect(r, 36, 36, P(col, a))
            c.drawString("ABCD"[k], 150, y + 100, font_black(70), P(skia.Color(255, 255, 255), 150))
            center_text(c, o, y + 100, font_black(64 if len(o) < 18 else 52), skia.ColorWHITE, stroke=6)
            if tv >= tr and k == q["ans"]:
                draw_glyph(c, "✅", 905, y + 75, 80)
        if to <= tv < tr:
            frac = (tr - tv) / (tr - to)
            c.drawRoundRect(skia.Rect.MakeXYWH(110, 1540, 860 * frac, 30), 15, 15, P(ACC))
            center_text(c, str(math.ceil(tr - tv)), 1690, font_black(110), skia.ColorWHITE, stroke=10)
        if tv < 2.6:
            c.drawRoundRect(skia.Rect.MakeXYWH(60, 1500, 960, 230), 40, 40, P(skia.Color(10, 10, 20), 235))
            center_text(c, spec["hook"][0], 1600, font_black(76), ACC, stroke=0)
            center_text(c, spec["hook"][1], 1690, font_black(60), skia.ColorWHITE, stroke=0)
    return T, draw, lines, sfx, dict(bpm=124, notes=(62, 66, 69, 74), vol=0.075)


FORMATS["quiz"] = fmt_quiz


# ------------------------------------------------------------------ copy (imitation challenge)
def fmt_copy(spec, X):
    lv = spec["faces"]  # [{e, say}]
    lines = [(0.0, spec["hook_vo"])]
    t = X.dur(lines[0][1]) + 0.1
    sched, sfx = [], []
    for k, f in enumerate(lv):
        lines.append((t, f["say"]))
        d = max(spec.get("secs", 2.6), X.dur(f["say"]) + 1.2)
        sched.append((t, t + d, f))
        sfx.append((t, whoosh()))
        sfx.append((t + d - 0.25, ding()))
        t += d
    cta = spec.get("cta_vo", "How many could you copy? Comment your score!")
    lines.append((t, cta))
    T = t + X.dur(cta) + 0.8
    BG = [skia.Color(255, 214, 64), skia.Color(120, 210, 255), skia.Color(255, 140, 180), skia.Color(150, 235, 140)]

    def draw(c, tv):
        cur = next((s for s in sched if s[0] <= tv < s[1]), None)
        if cur is None and tv < sched[0][0]:
            cur = sched[0]
        if cur is None:
            c.clear(skia.Color(30, 30, 46))
            center_text(c, "HOW MANY", 760, font_black(120), skia.ColorWHITE, stroke=12)
            center_text(c, "DID YOU COPY?", 890, font_black(120), skia.Color(255, 214, 64), stroke=12)
            center_text(c, "COMMENT YOUR SCORE", 1040, font_black(62), skia.ColorWHITE, stroke=8)
            return
        a, b, f = cur
        i = sched.index(cur)
        c.clear(BG[i % 4])
        p = min(1, (tv - a) / 0.25)
        wob = math.sin((tv - a) * 9) * 6 * (1 - p * 0.5)
        c.save(); c.rotate(wob, W / 2, 900)
        draw_glyph(c, f["e"], W / 2, 900, 520 * (0.6 + 0.4 * ease(p)))
        c.restore()
        center_text(c, f"FACE {i + 1}/{len(sched)}", 230, font_black(60), INK, stroke=0)
        center_text(c, f.get("cap", "COPY THIS FACE!"), 1380, font_black(82), skia.ColorWHITE, stroke=12)
        frac = min(1, max(0, (b - tv) / (b - a)))
        c.drawRoundRect(skia.Rect.MakeXYWH(140, 1520, 800 * frac, 34), 17, 17, P(INK, 200))
        if tv < 2.6:
            c.drawRoundRect(skia.Rect.MakeXYWH(60, 1620, 960, 210), 40, 40, P(skia.Color(20, 20, 30), 235))
            center_text(c, spec["hook"][0], 1715, font_black(72), skia.Color(255, 214, 64), stroke=0)
            center_text(c, spec["hook"][1], 1795, font_black(56), skia.ColorWHITE, stroke=0)
    return T, draw, lines, sfx, dict(bpm=128, notes=(60, 64, 67, 72), vol=0.08)


FORMATS["copy"] = fmt_copy


if __name__ == "__main__":
    produce(sys.argv[1])
