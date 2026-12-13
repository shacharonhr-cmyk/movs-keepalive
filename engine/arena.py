"""THE ARENA - physics survival league for Shorts.

Real 2D physics (balls under gravity inside rotating rings), rendered with skia, with a
Kokoro sports-caster, synthesized sound and a season table that carries across episodes.
Usage: python3 engine/arena.py <episode_id>       (spec: arena/episodes/<id>.json)
Modes: gate (escape = eliminated, last inside wins), spikes (3 lives, spike zone),
       escape (two rings, first one out wins), rigged (= gate, one ball secretly heavier).
"""
import json, math, os, re, subprocess, sys, fcntl
import numpy as np
import skia
import soundfile as sf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from engine import audio, voice  # noqa: E402
from engine.flags import draw_flag, label, FLAGS  # noqa: E402
from engine.text import font_black, font_bold, draw_outlined  # noqa: E402

W, H, FPS = 1080, 1920, 30
CX, CY, R = 540.0, 930.0, 420.0
DT = 1 / 240
G = 1300.0
SR = audio.SR
SLOW = 0.4
CASTER = {"am_fenrir": 0.55, "am_michael": 0.45}
SPEAK = {"USA": "America", "UK": "Britain", "NED": "the Netherlands", "PHL": "the Philippines"}


def say(code):
    return SPEAK.get(code, label(code).title())


def wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


# ------------------------------------------------------------------ physics
class Sim:
    def __init__(self, ep, seed):
        self.ep, self.mode = ep, ep["mode"]
        self.rng = np.random.default_rng(seed)
        self.codes = ep["entrants"]
        n = self.n = len(self.codes)
        self.r = {6: 58, 8: 52, 10: 48, 12: 44, 14: 41, 16: 38}.get(n, max(32, 60 - 1.4 * n))
        self.mass = np.ones(n)
        self.rigged = None
        if self.mode == "rigged":
            self.rigged = self.codes.index(ep["rigged"])
            self.mass[self.rigged] = ep.get("rig_mass", 4.0)
        if self.mode == "escape":
            self.rings = [R * 0.58, R]
        else:
            self.rings = [R]
        if self.mode == "escape":
            self.r = round(self.r * 0.85)
        spawn = (self.rings[0] - self.r - 4) if self.mode == "escape" else R * 0.62
        pos, tries = [], 0
        while len(pos) < n:
            tries += 1
            if tries > 20000:  # packing failed: restart placement
                pos, tries = [], 0
            a, d = self.rng.uniform(0, 2 * math.pi), spawn * math.sqrt(self.rng.uniform(0, 1))
            p = np.array([CX + d * math.cos(a), CY + d * math.sin(a)])
            if all(np.hypot(*(p - q)) > 2 * self.r + 4 for q in pos):
                pos.append(p)
        self.pos = np.array(pos)
        ang = self.rng.uniform(0, 2 * math.pi, n)
        sp = self.rng.uniform(650, 950, n)
        self.vel = np.stack([np.cos(ang) * sp, np.sin(ang) * sp], 1)
        self.alive = np.ones(n, bool)      # still competing
        self.falling = np.zeros(n, bool)   # eliminated in gate mode: falls off screen
        self.zone = np.zeros(n, int)
        self.lives = np.full(n, 3)
        self.cool = np.zeros(n)
        self.t, self.events, self.winner, self.end_t = 0.0, [], None, None
        self.rec, self.rec_t = [], []

    # ring i geometry at time t
    def theta(self, i, t):
        s = self.ep.get("spin", 1.3)
        return s * t if i == 0 else -0.8 * s * t + math.pi

    def half(self, i, t):
        g0, gr = self.ep.get("gap", [12, 1.3])
        if self.mode == "spikes":
            return 0.0
        if self.mode == "escape":
            return math.radians(g0 + gr * t * (0.6 if i == 1 else 1.0))
        return math.radians(min(g0 + gr * t, 75))

    def spike_half(self, t):
        s0, sg = self.ep.get("spikes", [22, 2.2])
        return math.radians(min(s0 + sg * t, 160))

    def in_gap(self, i, phi, t):
        h = self.half(i, t)
        return h > 0 and abs(wrap(phi - self.theta(i, t))) < h - (self.r / self.rings[i]) * 0.55

    def left(self):
        return int(self.alive.sum())

    def bounce(self, i, n, inward):
        vn = self.vel[i] @ n
        if (vn > 0) == inward:
            self.vel[i] -= 2 * vn * n
            kick = self.rng.normal(0, 0.06)
            c, s = math.cos(kick), math.sin(kick)
            v = self.vel[i]
            self.vel[i] = [c * v[0] - s * v[1], s * v[0] + c * v[1]]
            sp = np.hypot(*self.vel[i])
            if sp < 650:
                self.vel[i] *= 650 / sp
            self.events.append((self.t, "hit", i, float(sp)))
            return True
        return False

    def eliminate(self, i, how):
        self.alive[i] = False
        self.events.append((self.t, "out", i, how))

    def step(self):
        t, r = self.t, self.r
        act = np.where(self.alive)[0]
        self.vel[self.alive | self.falling, 1] += G * DT
        self.pos[self.alive | self.falling] += self.vel[self.alive | self.falling] * DT
        sp = np.hypot(self.vel[:, 0], self.vel[:, 1])
        big = sp > 2400
        self.vel[big] *= (2400 / sp[big])[:, None]
        # ball-ball (only balls in the same zone and still competing)
        if len(act) > 1:
            P = self.pos[act]
            D = P[:, None, :] - P[None, :, :]
            d2 = (D ** 2).sum(-1)
            ii, jj = np.where(np.triu(d2 < (2 * r) ** 2, 1))
            for a, b in zip(act[ii], act[jj]):
                if self.zone[a] != self.zone[b]:
                    continue
                dv = self.pos[a] - self.pos[b]
                d = math.hypot(*dv) or 1e-6
                nrm = dv / d
                rel = (self.vel[a] - self.vel[b]) @ nrm
                ma, mb = self.mass[a], self.mass[b]
                if rel < 0:
                    j = -2 * rel / (1 / ma + 1 / mb)
                    self.vel[a] += j / ma * nrm
                    self.vel[b] -= j / mb * nrm
                    if abs(rel) > 250:
                        self.events.append((t, "bump", int(a), float(abs(rel))))
                ov = 2 * r - d
                self.pos[a] += nrm * ov * (1 / ma) / (1 / ma + 1 / mb)
                self.pos[b] -= nrm * ov * (1 / mb) / (1 / ma + 1 / mb)
        # walls
        nr = len(self.rings)
        for i in act:
            p = self.pos[i] - (CX, CY)
            d = math.hypot(*p) or 1e-6
            n = p / d
            phi = math.atan2(p[1], p[0])
            z = self.zone[i]
            if z < nr:
                Rz = self.rings[z]
                if d + r > Rz:
                    if self.in_gap(z, phi, t):
                        if d - r > Rz:
                            self.zone[i] += 1
                            self.events.append((t, "up", int(i), int(self.zone[i])))
                            if self.mode in ("gate", "rigged"):
                                self.falling[i] = True
                                self.eliminate(i, "fell")
                    else:
                        self.pos[i] = (CX, CY) + n * (Rz - r)
                        hit = self.bounce(i, n, True)
                        if hit and self.mode == "spikes" and t >= self.cool[i] and \
                                abs(wrap(phi - self.theta(0, t))) < self.spike_half(t):
                            self.lives[i] -= 1
                            self.cool[i] = t + 0.5
                            self.events.append((t, "hurt", int(i), int(self.lives[i])))
                            if self.lives[i] <= 0:
                                self.eliminate(i, "pop")
            if z > 0 and self.alive[i]:
                Rin = self.rings[z - 1]
                if d - r < Rin:
                    if self.in_gap(z - 1, phi, t):
                        if d + r < Rin:
                            self.zone[i] -= 1
                            self.events.append((t, "down", int(i), int(self.zone[i])))
                    else:
                        self.pos[i] = (CX, CY) + n * (Rin + r)
                        self.bounce(i, n, False)
        # outcome
        if self.winner is None:
            if self.mode == "escape":
                w = np.where(self.zone >= nr)[0]
                if len(w):
                    self.winner = int(w[0])
                    self.end_t = t
                    self.events.append((t, "win", self.winner, ""))
                    self.alive[:] = False
                    self.falling[self.winner] = True
            elif self.left() == 1:
                self.winner = int(np.where(self.alive)[0][0])
                self.end_t = t
                self.events.append((t, "win", self.winner, ""))
            elif self.left() == 0:  # simultaneous exit: last one out wins
                self.winner = int([e for e in self.events if e[1] == "out"][-1][2])
                self.end_t = t
                self.events.append((t, "win", self.winner, ""))
        self.t += DT

    def run(self, max_t=40.0, record=False, tail=0.45):
        k = 0
        while self.t < max_t and (self.end_t is None or self.t < self.end_t + tail):
            self.step()
            if record and k % 2 == 0:
                self.rec.append((self.pos.copy(), self.alive.copy(), self.falling.copy(), self.lives.copy(), self.zone.copy()))
                self.rec_t.append(self.t)
            k += 1
        return self


def score(sim, ep):
    """drama check on a finished sim; returns None if unusable."""
    if sim.end_t is None:
        return None
    lo, hi = ep.get("target", [24, 34])
    card = 3.6
    vid = sim.end_t + 1.1 * (1 / SLOW - 1) + card
    if not lo + 1 <= vid <= hi - 1:
        return None
    outs = [e[0] for e in sim.events if e[1] == "out"]
    if sim.mode == "escape":
        ups = [e for e in sim.events if e[1] == "up" and e[3] == 1]
        downs = [e for e in sim.events if e[1] == "down"]
        if not ups or ups[0][0] > 5.0 or len(downs) < 1:
            return None
        return len(downs) + len(set(e[2] for e in ups))
    if not outs or outs[0] > (6.0 if sim.mode == "spikes" else 3.2):
        return None
    seq = outs + [sim.end_t]
    gaps = np.diff([0] + seq)
    duel = sim.end_t - outs[-2] if len(outs) >= 2 else 0
    if gaps.max() > 6.5 or duel < 2.2:
        return None
    s = -abs(duel - 4.5) - gaps.std()
    if sim.mode == "rigged":
        s += 3 if ep.get("rig_should_win") == (sim.winner == sim.rigged) else -100
    if ep.get("underdog") and label(sim.codes[sim.winner]) in ep["underdog"]:
        s += 2
    return s


def pick_seed(ep, tries=140):
    best = None
    for seed in range(ep.get("seed0", 0), ep.get("seed0", 0) + tries):
        s = score(Sim(ep, seed).run(), ep)
        if s is not None and (best is None or s > best[0]):
            best = (s, seed)
            if s > -1.5:
                break
    if best is None:
        raise SystemExit("no seed met the drama rules")
    return best[1]


# ------------------------------------------------------------------ audio
def tone(f, dur, amp=0.3, decay=9.0):
    t = np.arange(int(dur * SR)) / SR
    return (amp * np.exp(-decay * t) * (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t))).astype(np.float32)


def noise(dur, amp, decay, seed=0):
    t = np.arange(int(dur * SR)) / SR
    x = np.random.default_rng(seed).normal(0, 1, len(t))
    return (amp * x * np.exp(-decay * t)).astype(np.float32)


def add(buf, at, x):
    i = int(at * SR)
    if i >= len(buf) or i < 0:
        return
    n = min(len(x), len(buf) - i)
    buf[i:i + n] += x[:n]


PENTA = [0, 3, 5, 7, 10]


def build_audio(sim, vmap, Vcard, T, lines, mode):
    mus = np.zeros(int(T * SR) + SR, np.float32)
    fx = np.zeros_like(mus)
    bpm = 128
    beat = 60 / bpm
    roots = [57, 53, 55, 52]  # A F G E
    outs_v = sorted(vmap(e[0]) for e in sim.events if e[1] == "out")
    k = 0
    tb = 0.0
    while tb < Vcard:
        nout = sum(1 for o in outs_v if o <= tb)
        intensity = min(1.0, 0.35 + nout * 0.07)
        add(mus, tb, tone(55, 0.25, 0.5, 18)); add(mus, tb, tone(110, 0.08, 0.2, 40))  # kick
        root = 440 * 2 ** ((roots[(k // 4) % 4] - 69) / 12)
        add(mus, tb, tone(root / 2, beat * 0.9, 0.16 * intensity, 4))
        if nout >= 1:
            add(mus, tb + beat / 2, noise(0.05, 0.05 * intensity, 70, k))
        if sim.n - nout <= 3 and k % 2 == 1:
            add(mus, tb, noise(0.15, 0.12, 25, k + 99))
        tb += beat
        k += 1
    # stinger at the win
    for j, semi in enumerate([0, 4, 7, 12]):
        add(mus, Vcard + 0.08 * j, tone(440 * 2 ** (semi / 12), 1.6, 0.18, 2.2))
    add(mus, Vcard, noise(1.4, 0.12, 3, 5))
    # sfx
    last, step = -1, 0
    for (ts, kind, i, x) in sim.events:
        tv = vmap(ts)
        if tv > Vcard + 0.4:
            continue
        if kind == "hit" and tv - last > 0.07:
            semi = PENTA[step % 5] + 12 * ((step // 5) % 2)
            add(fx, tv, tone(523.25 * 2 ** (semi / 12), 0.22, 0.13, 14))
            last, step = tv, step + 1
        elif kind == "out":
            add(fx, tv, tone(60, 0.6, 0.6, 5)); add(fx, tv, noise(0.35, 0.25, 12, int(ts * 100)))
        elif kind == "hurt":
            add(fx, tv, tone(180, 0.15, 0.3, 20)); add(fx, tv, noise(0.12, 0.15, 30, int(ts * 100)))
        elif kind == "up":
            sw = np.arange(int(0.3 * SR)) / SR
            add(fx, tv, (0.15 * np.sin(2 * np.pi * (300 + 1500 * sw) * sw) * np.exp(-6 * sw)).astype(np.float32))
    # voice + ducking
    vo = np.zeros_like(mus)
    for (tv, txt, wav) in lines:
        add(vo, tv, wav * 0.95)
    env = np.convolve(np.abs(vo), np.ones(2400) / 2400, "same")
    duck = 1 - 0.55 * np.clip(env / 0.05, 0, 1)
    mix = mus * duck + fx * (0.6 + 0.4 * duck) + vo
    mix = mix[: int(T * SR)]
    return (mix / (np.abs(mix).max() + 1e-9) * 0.9).astype(np.float32)


def plan_lines(sim, ep, vmap, Vcard):
    st = voice.style(CASTER)
    cache = {}

    def tts(txt):
        if txt not in cache:
            cache[txt] = voice.master(audio.tts(txt, st, ep.get("vo_speed", 1.12)))
        return cache[txt]

    cand = [(0.0, ep["hook_vo"], True)]
    variants = ["{X} is out!", "Goodbye, {X}!", "{X} is gone!", "No way, {X}!", "There goes {X}!"]
    vi = 0
    alive = sim.n
    said_names = set()
    for (ts, kind, i, x) in sim.events:
        tv = vmap(ts)
        if tv >= Vcard:
            break
        X = say(sim.codes[i])
        if kind == "out":
            alive -= 1
            if alive == 2:
                rest = [say(sim.codes[j]) for j in range(sim.n) if j != i and not any(
                    e[1] == "out" and e[2] == j and e[0] <= ts for e in sim.events)]
                cand.append((tv, f"{X} is out! Final two: {rest[0]} versus {rest[1]}!", True))
            elif alive == 3:
                cand.append((tv, f"{X} is out! Three left!", False))
            elif alive > 1:
                cand.append((tv, variants[vi % len(variants)].replace("{X}", X), False))
                vi += 1
        elif kind == "hurt" and x == 1 and X not in said_names:
            cand.append((tv, f"{X} is on one life!", False))
            said_names.add(X)
        elif kind == "up" and sim.mode == "escape" and x == 1 and X not in said_names:
            cand.append((tv, f"{X} breaks through!", False))
            said_names.add(X)
        elif kind == "down" and sim.mode == "escape":
            cand.append((tv, f"Oh! {X} falls back in!", False))
    W_ = say(sim.codes[sim.winner])
    cand.append((Vcard + 0.15, ep.get("win_vo", "{W} wins!").replace("{W}", W_), True))
    if sim.mode == "rigged":
        R_ = say(sim.codes[sim.rigged])
        cand.append((Vcard + 0.2, ep["reveal_vo"].replace("{R}", R_), True))
    cand.append((Vcard + 0.3, ep.get("cta_vo", "Comment your country to enter the next round!"), True))
    out, cur = [], 0.0
    for (tv, txt, must) in cand:
        w = tts(txt)
        if tv >= cur or must:
            at = max(tv, cur)
            out.append((at, txt, w))
            cur = at + len(w) / SR + 0.12
    return out, cur


# ------------------------------------------------------------------ render
def P(col, a=255):
    p = skia.Paint(AntiAlias=True, Color=col)
    p.setAlpha(int(max(0, min(255, a))))
    return p


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def center_text(c, txt, y, font, fill, stroke=12, alpha=255):
    w = font.measureText(txt)
    if w > 1010:
        font = skia.Font(font.getTypeface(), font.getSize() * 1010 / w)
        w = font.measureText(txt)
    draw_outlined(c, txt, (W - w) / 2, y, font, fill, stroke=stroke, alpha=alpha)


def crown(c, x, y, s):
    p = skia.Path()
    p.moveTo(x - s, y); p.lineTo(x - s, y - s * 0.9); p.lineTo(x - s * 0.5, y - s * 0.4); p.lineTo(x, y - s * 1.1)
    p.lineTo(x + s * 0.5, y - s * 0.4); p.lineTo(x + s, y - s * 0.9); p.lineTo(x + s, y); p.close()
    c.drawPath(p, P(skia.Color(255, 200, 40)))
    c.drawPath(p, skia.Paint(AntiAlias=True, Color=skia.Color(120, 70, 0), Style=skia.Paint.kStroke_Style, StrokeWidth=5))


def season_path():
    return os.path.join(ROOT, "arena", "season.json")


def season_update(ep_id, epn, winner_code):
    os.makedirs(os.path.join(ROOT, "arena"), exist_ok=True)
    with open(season_path() + ".lock", "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        s = json.load(open(season_path())) if os.path.exists(season_path()) else {"season": 1, "episodes": {}}
        s["episodes"][ep_id] = {"ep": epn, "winner": winner_code}
        json.dump(s, open(season_path(), "w"), indent=1)
        return s


def standings(s):
    wins = {}
    for e in s["episodes"].values():
        wins[e["winner"]] = wins.get(e["winner"], 0) + 1
    return sorted(wins.items(), key=lambda kv: (-kv[1], kv[0]))


def render(ep, out_dir):
    seed = ep.get("seed") if ep.get("seed") is not None else pick_seed(ep)
    ep["seed"] = seed
    json.dump(ep, open(os.path.join(out_dir, "episode_used.json"), "w"), indent=1)
    sim = Sim(ep, seed).run(record=True)
    te = sim.end_t
    a, b = te - 1.1, te + 0.25

    def vmap(ts):
        if ts <= a:
            return ts
        return a + (min(ts, b) - a) / SLOW

    def smap(tv):
        if tv <= a:
            return tv
        return min(b, a + (tv - a) * SLOW)

    Vcard = vmap(b)
    lines, vo_end = plan_lines(sim, ep, vmap, Vcard)
    T = max(Vcard + 2.8, vo_end + 0.5)
    rt = np.array(sim.rec_t)
    s_prev = json.load(open(season_path())) if os.path.exists(season_path()) else {"season": 1, "episodes": {}}
    s_prev = {"season": s_prev.get("season", 1), "episodes": {k: v for k, v in s_prev["episodes"].items() if k != ep["id"]}}
    s_after = {"season": s_prev["season"], "episodes": dict(s_prev["episodes"], **{ep["id"]: {"ep": ep["ep"], "winner": sim.codes[sim.winner]}})}
    table = standings(s_after)[:3]

    wav = os.path.join(out_dir, "mix.wav")
    sf.write(wav, build_audio(sim, vmap, Vcard, T, lines, sim.mode), SR)
    mp4 = os.path.join(out_dir, ep["id"] + ".mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-b:a", "192k", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-shortest", "-movflags", "+faststart", mp4],
                          stdin=subprocess.PIPE)
    surf = skia.Surface(W, H)
    c = surf.getCanvas()
    bg = skia.GradientShader.MakeLinear([(0, 0), (0, H)], [skia.Color(22, 26, 58), skia.Color(52, 20, 70)])
    glow = skia.Paint(AntiAlias=True, Color=skia.Color(0, 230, 255), Style=skia.Paint.kStroke_Style, StrokeWidth=26,
                      MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 14))
    glow.setAlpha(150)
    ringp = skia.Paint(AntiAlias=True, Color=skia.Color(160, 250, 255), Style=skia.Paint.kStroke_Style, StrokeWidth=10, StrokeCap=skia.Paint.kRound_Cap)
    fb, fn = font_black(118), font_bold(27)
    fsub, ftop = font_black(50), font_black(40)
    outs = [(vmap(e[0]), e[2], e[3]) for e in sim.events if e[1] == "out"]
    hurts = [(vmap(e[0]), e[2]) for e in sim.events if e[1] == "hurt"]
    elim_order = []
    nfr = int(T * FPS)
    for f in range(nfr):
        tv = f / FPS
        ts = smap(tv)
        k = min(len(rt) - 1, int(np.searchsorted(rt, ts)))
        pos, alive, falling, lives, zone = sim.rec[k]
        shake = 0.0
        for (to, i, how) in outs:
            if 0 <= tv - to < 0.18:
                shake = 9 * (1 - (tv - to) / 0.18)
        c.save()
        c.drawPaint(skia.Paint(Shader=bg))
        if shake:
            c.translate(math.sin(f * 2.1) * shake, math.cos(f * 1.7) * shake)
        # arena fill
        c.drawCircle(CX, CY, R, P(skia.Color(255, 255, 255), 14))
        # rings
        for ri, Rr in enumerate(sim.rings):
            th, hf = sim.theta(ri, ts), sim.half(ri, ts)
            oval = skia.Rect.MakeLTRB(CX - Rr, CY - Rr, CX + Rr, CY + Rr)
            st, sw = math.degrees(th + hf), 360 - math.degrees(2 * hf)
            for p_ in (glow, ringp):
                pth = skia.Path()
                if hf <= 0:
                    pth.addOval(oval)
                else:
                    pth.addArc(oval, st, sw)
                c.drawPath(pth, p_)
        if sim.mode == "spikes":
            th, sh = sim.theta(0, ts), sim.spike_half(ts)
            nsp = max(3, int(sh * R / 30))
            sp = P(skia.Color(255, 40, 70))
            for j in range(nsp + 1):
                ang = th - sh + 2 * sh * j / nsp
                ca, sa = math.cos(ang), math.sin(ang)
                p_ = skia.Path()
                tan = (-sa, ca)
                bx, by = CX + (R - 2) * ca, CY + (R - 2) * sa
                p_.moveTo(bx + tan[0] * 15, by + tan[1] * 15)
                p_.lineTo(bx - tan[0] * 15, by - tan[1] * 15)
                p_.lineTo(CX + (R - 40) * ca, CY + (R - 40) * sa)
                p_.close()
                c.drawPath(p_, sp)
        # balls
        rr = sim.r
        card_t = tv - Vcard
        for i in range(sim.n):
            popped = (not alive[i]) and not falling[i] and sim.winner != i
            if popped:
                continue
            x, y = pos[i]
            if y > H + 80:
                continue
            al = 255 if (alive[i] or i == sim.winner) else 150
            if card_t > 0 and i == sim.winner:
                continue
            if card_t > 0:
                al = int(al * (1 - ease(card_t / 0.4)))
                if al <= 0:
                    continue
            for g in (3, 2, 1):
                kk = max(0, k - g * 2)
                px, py = sim.rec[kk][0][i]
                c.drawCircle(px, py, rr * (1 - 0.12 * g), P(skia.Color(255, 255, 255), al * 0.07 * (4 - g)))
            c.saveLayerAlpha(None, int(al))
            draw_flag(c, sim.codes[i], x, y, rr)
            c.drawCircle(x, y, rr, skia.Paint(AntiAlias=True, Color=skia.ColorWHITE, Style=skia.Paint.kStroke_Style, StrokeWidth=4))
            c.restore()
            nm = label(sim.codes[i])
            draw_outlined(c, nm, x - fn.measureText(nm) / 2, y + rr + 28, fn, skia.ColorWHITE, stroke=7, alpha=al)
            if sim.mode == "spikes" and alive[i]:
                for j in range(int(lives[i])):
                    c.drawCircle(x - 22 + j * 22, y - rr - 14, 8, P(skia.Color(255, 60, 90), al))
        # hit flashes
        for (to, i) in hurts:
            if 0 <= tv - to < 0.25:
                x, y = pos[i]
                c.drawCircle(x, y, rr + 10, skia.Paint(AntiAlias=True, Color=skia.Color(255, 40, 70), Style=skia.Paint.kStroke_Style,
                                                       StrokeWidth=8 * (1 - (tv - to) / 0.25)))
        for (to, i, how) in outs:
            dtv = tv - to
            if 0 <= dtv < 0.9:
                kk = min(len(rt) - 1, int(np.searchsorted(rt, smap(to))))
                x, y = sim.rec[kk][0][i]
                y = min(y, H - 300)
                c.drawCircle(x, y, rr + 120 * dtv, skia.Paint(AntiAlias=True, Color=skia.Color(255, 70, 90), Style=skia.Paint.kStroke_Style,
                                                              StrokeWidth=10 * (1 - dtv / 0.9)))
                draw_outlined(c, "OUT!", x - 60, y - rr - 20 - 80 * dtv, font_black(56), skia.Color(255, 70, 90), stroke=9,
                              alpha=255 * (1 - ease((dtv - 0.5) / 0.4)))
        c.restore()
        # eliminated tray
        if sim.mode != "escape" and card_t < 0.3:
            gone = [i for (to, i, how) in outs if to <= tv and i != sim.winner]
            for j, i in enumerate(gone):
                x = 90 + (j % 8) * 128
                y = 1430 + (j // 8) * 80
                c.saveLayerAlpha(None, 200)
                draw_flag(c, sim.codes[i], x, y, 30)
                c.restore()
                xp = skia.Paint(AntiAlias=True, Color=skia.Color(255, 50, 70), StrokeWidth=7, StrokeCap=skia.Paint.kRound_Cap)
                c.drawLine(x - 20, y - 20, x + 20, y + 20, xp)
                c.drawLine(x + 20, y - 20, x - 20, y + 20, xp)
        # HUD
        badge = f"THE ARENA  ·  SEASON {s_after['season']}  ·  EP {ep['ep']}"
        center_text(c, badge, 175, ftop, skia.Color(255, 210, 60), stroke=8)
        if tv < 2.5:
            al = 255 * (1 - ease((tv - 2.1) / 0.4))
            sc = 1.0 + 0.05 * (1 - ease(tv / 0.3))
            for j, ln in enumerate(ep["hook"]):
                hf = font_black(int(104 * sc))
                if hf.measureText(ln) > 1000:
                    hf = font_black(int(104 * sc * 1000 / hf.measureText(ln)))
                center_text(c, ln, 300 + j * 112, hf, skia.ColorWHITE if j == 0 else skia.Color(255, 210, 60), stroke=14, alpha=al)
        elif card_t < 0:
            if sim.mode == "escape":
                center_text(c, ep.get("counter", "FIRST OUT WINS"), 330, font_black(92), skia.ColorWHITE, stroke=12)
            else:
                left = int(alive.sum())
                center_text(c, f"{left} LEFT", 340, fb, skia.ColorWHITE if left > 3 else skia.Color(255, 80, 100), stroke=14)
        # captions
        for (at, txt, w) in lines:
            if at <= tv < at + len(w) / SR + 0.1 and card_t < 0 and tv >= 2.5:
                ft = fsub
                words, rows, cur = txt.upper().split(), [], ""
                for wd in words:
                    if ft.measureText(cur + " " + wd) > 940 and cur:
                        rows.append(cur); cur = wd
                    else:
                        cur = (cur + " " + wd).strip()
                rows.append(cur)
                for j, row in enumerate(rows):
                    center_text(c, row, 1395 - 62 * (len(rows) - 1 - j) if sim.mode == "escape" else 440 + 60 * j, ft, skia.Color(255, 230, 90), stroke=10)
        # champion card
        if card_t >= 0:
            c.drawRect(skia.Rect.MakeWH(W, H), P(skia.Color(0, 0, 0), 150 * ease(card_t / 0.4)))
            kk = min(len(rt) - 1, int(np.searchsorted(rt, b)))
            x0, y0 = sim.rec[kk][0][sim.winner]
            y0 = min(max(y0, 0), H)
            u = ease(card_t / 0.55)
            puls = 1 + 0.04 * math.sin(card_t * 7)
            x, y, r_ = x0 + (CX - x0) * u, y0 + (860 - y0) * u, (rr + (175 - rr) * u) * puls
            c.drawCircle(x, y, r_ + 30, skia.Paint(AntiAlias=True, Color=skia.Color(255, 200, 40),
                                                   MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 30)))
            draw_flag(c, sim.codes[sim.winner], x, y, r_)
            c.drawCircle(x, y, r_, skia.Paint(AntiAlias=True, Color=skia.Color(255, 210, 60), Style=skia.Paint.kStroke_Style, StrokeWidth=10))
            crown(c, x, y - r_ - 12, 70 * u)
            al = 255 * ease((card_t - 0.3) / 0.3)
            center_text(c, "CHAMPION", 1170, font_black(120), skia.Color(255, 210, 60), stroke=14, alpha=al)
            center_text(c, label(sim.codes[sim.winner]), 1275, font_black(84), skia.ColorWHITE, stroke=12, alpha=al)
            al2 = 255 * ease((card_t - 0.8) / 0.3)
            if sim.mode == "rigged":
                center_text(c, ep.get("reveal_txt", "RIGGED BALL: {R}").replace("{R}", label(sim.codes[sim.rigged])), 1380,
                            font_black(54), skia.Color(255, 80, 100), stroke=10, alpha=al2)
            else:
                center_text(c, f"SEASON {s_after['season']} WINS", 1365, font_black(44), skia.Color(255, 210, 60), stroke=8, alpha=al2)
                for j, (code, wn) in enumerate(table):
                    center_text(c, f"{j + 1}. {label(code)}  {wn}", 1425 + j * 52, font_bold(42), skia.ColorWHITE, stroke=8, alpha=al2)
            al3 = 255 * ease((card_t - 1.2) / 0.3)
            center_text(c, ep.get("cta_txt", "COMMENT YOUR COUNTRY TO ENTER"), 400, font_black(52), skia.ColorWHITE, stroke=10, alpha=al3)
        img = surf.makeImageSnapshot()
        ff.stdin.write(img.toarray(colorType=skia.kRGBA_8888_ColorType).tobytes())
    ff.stdin.close()
    ff.wait()
    return sim, seed, lines, T


def qc(ep, out_dir, sim, lines):
    mp4 = os.path.join(out_dir, ep["id"] + ".mp4")

    def probe(args):
        return subprocess.run(["ffprobe", "-v", "error"] + args + [mp4], capture_output=True, text=True).stdout.strip()
    dur = float(probe(["-show_entries", "format=duration", "-of", "csv=p=0"]) or 0)
    wh = probe(["-select_streams", "v", "-show_entries", "stream=width,height", "-of", "csv=p=0"])
    ac = probe(["-select_streams", "a", "-show_entries", "stream=codec_name", "-of", "csv=p=0"])
    lo, hi = ep.get("target", [24, 34])
    res = {"duration": {"ok": lo - 3 <= dur <= hi + 3, "value": round(dur, 2), "target": [lo, hi]},
           "format_9x16_1080x1920": {"ok": wh == "1080,1920", "value": wh},
           "audio_present": {"ok": ac == "aac", "value": ac}}
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", mp4, "-vf", "blackdetect=d=0.3:pix_th=0.04", "-f", "null", "-"], capture_output=True, text=True).stderr
    res["no_black_screens"] = {"ok": not re.findall(r"black_start", r), "value": len(re.findall(r"black_start", r))}
    r3 = subprocess.run(["ffmpeg", "-v", "info", "-i", mp4, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r3)
    lufs = float(m[-1]) if m else -99
    res["loudness_ok"] = {"ok": -17 <= lufs <= -11, "value": lufs}
    from spellchecker import SpellChecker
    spc = SpellChecker()
    names = set()
    for code, (lab, _) in FLAGS.items():
        names |= set(lab.lower().split()) | set(say(code).lower().split())
    toks = {re.sub(r"[^A-Za-z']", "", w).lower().strip("'") for (_, txt, _) in lines for w in txt.split()}
    toks = {x for x in toks if x and x not in names and not x.endswith("'s")}
    bad = sorted(spc.unknown(toks))
    res["caption_spelling"] = {"ok": not bad, "value": bad}
    res["winner_decided"] = {"ok": sim.winner is not None, "value": label(sim.codes[sim.winner])}
    res["cta_spoken"] = {"ok": "comment" in lines[-1][1].lower(), "value": lines[-1][1]}
    res["all_passed"] = all(v["ok"] for v in res.values())
    json.dump(res, open(os.path.join(out_dir, "qc.json"), "w"), indent=1)
    return res


def produce(ep_id):
    ep = json.load(open(os.path.join(ROOT, "arena", "episodes", ep_id + ".json")))
    if ep.get("entrants") == "season_winners":
        s = json.load(open(season_path()))
        ws = []
        for k_, e in sorted(s["episodes"].items(), key=lambda kv: kv[1]["ep"]):
            if e["winner"] not in ws and e["ep"] < ep["ep"]:
                ws.append(e["winner"])
        ep["entrants"] = ws
        ep["hook"] = [f"{len(ws)} CHAMPIONS.", "1 CROWN."]
    out_dir = os.path.join(ROOT, "output", ep_id)
    os.makedirs(out_dir, exist_ok=True)
    sim, seed, lines, T = render(ep, out_dir)
    res = qc(ep, out_dir, sim, lines)
    if res["all_passed"]:
        season_update(ep_id, ep["ep"], sim.codes[sim.winner])
    print(json.dumps({"id": ep_id, "seed": seed, "winner": label(sim.codes[sim.winner]), "dur": round(T, 1),
                      "qc": {k: v["value"] for k, v in res.items() if isinstance(v, dict) and not v["ok"]}, "passed": res["all_passed"]}))
    return res


if __name__ == "__main__":
    produce(sys.argv[1])
