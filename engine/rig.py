"""HEARTFLIX TALES - 2D character rig + environments rendered with Skia.
Characters are fully parametric, so the same character looks identical in every shot.
"""
import math, random
import skia

GROUND = 1500.0


def C(hexs, a=255):
    hexs = hexs.lstrip("#")
    return skia.Color(int(hexs[0:2], 16), int(hexs[2:4], 16), int(hexs[4:6], 16), a)


def shade(hexs, f, a=255):
    hexs = hexs.lstrip("#")
    r, g, b = (int(hexs[i:i + 2], 16) for i in (0, 2, 4))
    if f < 1:
        r, g, b = r * f, g * f, b * f
    else:
        r, g, b = r + (255 - r) * (f - 1), g + (255 - g) * (f - 1), b + (255 - b) * (f - 1)
    return skia.Color(int(max(0, min(255, r))), int(max(0, min(255, g))), int(max(0, min(255, b))), a)


def P(color, stroke=None, cap=True, blur=None):
    p = skia.Paint(AntiAlias=True, Color=color)
    if stroke:
        p.setStyle(skia.Paint.kStroke_Style)
        p.setStrokeWidth(stroke)
        if cap:
            p.setStrokeCap(skia.Paint.kRound_Cap)
            p.setStrokeJoin(skia.Paint.kRound_Join)
    if blur:
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    return p


def oval(c, cx, cy, rx, ry, paint):
    c.drawOval(skia.Rect.MakeLTRB(cx - rx, cy - ry, cx + rx, cy + ry), paint)


def rrect(c, l, t, r, b, rad, paint):
    c.drawRoundRect(skia.Rect.MakeLTRB(l, t, r, b), rad, rad, paint)


def limb(c, x0, y0, ang, length, width, color):
    """draw a limb starting at x0,y0 rotated by ang (radians, 0 = straight down). returns end point"""
    x1 = x0 + math.sin(ang) * length
    y1 = y0 + math.cos(ang) * length
    c.drawLine(x0, y0, x1, y1, P(color, width))
    return x1, y1


# --------------------------------------------------------------------------------------
# emotions
EMO = {
    #          eye_open, brow_inner(+up), brow_h, mouth, curve, blush, tears, shake
    "neutral": (1.0, 0.0, 0.0, "line", 0.15, 0.0, 0, 0),
    "warm": (0.85, 0.1, 0.0, "smile", 0.55, 0.25, 0, 0),
    "happy": (0.9, 0.0, 0.05, "smile", 0.85, 0.35, 0, 0),
    "joy": (0.0, 0.0, 0.1, "open_smile", 1.0, 0.55, 0, 0),
    "laugh": (0.0, -0.1, 0.05, "open_smile", 1.0, 0.4, 0, 1),
    "hope": (1.0, 0.35, 0.08, "smile", 0.35, 0.2, 0, 0),
    "sad": (0.75, 0.7, 0.0, "frown", -0.55, 0.0, 0, 0),
    "cry": (0.35, 0.9, 0.0, "cry", -0.8, 0.35, 1, 1),
    "surprised": (1.35, 0.2, 0.3, "o", 0.0, 0.1, 0, 0),
    "scared": (1.25, 0.85, 0.15, "wavy", -0.3, 0.0, 0, 2),
    "angry": (0.8, -0.8, -0.05, "frown", -0.4, 0.0, 0, 0),
}

AGE = {  # head_r, torso, legs, shoulder, target height px, eye scale
    "child": (17.0, 30.0, 30.0, 25.0, 400.0, 1.25),
    "teen": (14.0, 38.0, 44.0, 29.0, 540.0, 1.05),
    "adult": (13.5, 40.0, 46.0, 31.0, 590.0, 1.0),
    "elder": (13.5, 37.0, 42.0, 31.0, 560.0, 0.95),
}


def human_metrics(cfg):
    hr, torso, legs, sh, tgt, es = AGE[cfg["age"]]
    total = legs + torso + hr * 2 + 3
    s = tgt * cfg.get("big", 1.0) / total
    return hr, torso, legs, sh, s, es


def head_center(cfg, x, act, ground=GROUND):
    hr, torso, legs, sh, s, es = human_metrics(cfg)
    hip = ground - legs * s
    if act in ("sit",):
        hip = ground - legs * s * 0.62
    elif act == "kneel":
        hip = ground - legs * s * 0.48
    elif act == "bed":
        hip = ground - 150
    neck = hip - torso * s
    return x, neck - hr * s * 1.05, hr * s


def draw_human(c, cfg, x, emo, act, facing, t, seed=0, ground=GROUND):
    hr, torso, legs, sh, s, es = human_metrics(cfg)
    e = EMO.get(emo, EMO["neutral"])
    eye_open, brow_in, brow_h, mouth, curve, blush, tears, shake = e
    rnd = random.Random(seed)
    ph = rnd.uniform(0, 6.28)
    elder = cfg["age"] == "elder"
    skin, shirt, pants, hairc = cfg["skin"], cfg["shirt"], cfg["pants"], cfg["hair"]
    ex = cfg.get("extras", [])
    # motion
    breath = math.sin(t * 2.2 + ph) * 0.012
    bob = 0
    swing = math.sin(t * 1.3 + ph) * 0.06
    leg_sw = 0
    if act == "walk":
        w = t * 6.0 + ph
        leg_sw = math.sin(w) * 0.42
        swing = -math.sin(w) * 0.45
        bob = -abs(math.cos(w)) * 6 * s / 6
    trem = 0
    if shake == 1:
        trem = math.sin(t * 22) * 2.2
    elif shake == 2:
        trem = math.sin(t * 31) * 1.6
    x = x + trem
    hip = ground - legs * s + bob
    if act == "sit":
        hip = ground - legs * s * 0.62
    elif act == "kneel":
        hip = ground - legs * s * 0.48
    elif act == "bed":
        hip = ground - 150
    stoop = 0.12 if elder else 0.0
    neck_x = x + facing * stoop * torso * s * 0.6
    neck = hip - torso * s * (1 + breath)
    shw = sh * s
    lw = 10.5 * s  # limb width

    # ---- backpack behind
    if "backpack" in ex and act != "bed":
        bc = cfg.get("bag", "#2e7d32")
        rrect(c, neck_x - facing * shw * 0.95 - shw * 0.5, neck + 6 * s, neck_x - facing * shw * 0.95 + shw * 0.5, hip - 2 * s, 6 * s, P(C(bc)))
    if "hood_jacket" in ex:
        oval(c, neck_x - facing * 4 * s, neck - 2 * s, shw * 0.75, 9 * s, P(shade(shirt, 0.8)))
    # ---- legs
    if act != "bed":
        pc = C(pants)
        pd = shade(pants, 0.8)
        shoe = C("#2a2a2a")
        if act == "sit":
            for side, col in ((-1, pd), (1, pc)):
                hx = x + side * shw * 0.28
                kx = hx + facing * legs * s * 0.5
                ky = hip + 2 * s
                c.drawLine(hx, hip, kx, ky, P(col, lw * 1.15))
                fx, fy = kx + facing * 2 * s, ground - 4 * s
                c.drawLine(kx, ky, fx, fy, P(col, lw * 1.05))
                oval(c, fx + facing * 4 * s, fy + 1 * s, 7 * s, 4 * s, P(shoe))
        elif act == "kneel":
            for side, col in ((-1, pd), (1, pc)):
                hx = x + side * shw * 0.28
                kx, ky = hx + facing * 10 * s * (1 if side > 0 else 0.3), ground - 4 * s if side < 0 else ground - 22 * s
                c.drawLine(hx, hip, kx, ky, P(col, lw * 1.15))
                fx, fy = (kx - facing * 22 * s, ground - 3 * s) if side < 0 else (kx, ground - 3 * s)
                c.drawLine(kx, ky, fx, fy, P(col, lw * 1.05))
                oval(c, fx - facing * 2 * s, fy, 7 * s, 4 * s, P(shoe))
        else:
            for side, col, a in ((-1, pd, leg_sw), (1, pc, -leg_sw)):
                hx = x + side * shw * 0.26
                kx, ky = limb(c, hx, hip, a * 0.8, legs * s * 0.5, lw * 1.15, col)
                fx, fy = limb(c, kx, ky, a * 0.8 - abs(a) * 0.3, legs * s * 0.48, lw * 1.05, col)
                oval(c, fx + facing * 4 * s, fy + 1 * s, 7.5 * s, 4.2 * s, P(shoe))
    # ---- back arm
    sx_b = neck_x - facing * shw * 0.42
    sy = neck + 5 * s
    arm_len = torso * s * 0.52
    sc, sd = C(shirt), shade(shirt, 0.78)
    if "chef" in ex:
        sc, sd = C("#f7f7f7"), C("#dedede")
    if "hood_jacket" in ex:
        sc, sd = C(shirt), shade(shirt, 0.75)
    a_back = swing * (-1) + 0.08
    if act == "bed":
        a_back = 0.15 * facing
    ex1, ey1 = limb(c, sx_b, sy, a_back, arm_len, lw, sd)
    hx2, hy2 = limb(c, ex1, ey1, a_back + 0.1, arm_len * 0.9, lw * 0.95, sd)
    c.drawCircle(hx2, hy2, lw * 0.55, P(shade(skin, 0.9)))
    # ---- torso
    tl, tr = x - shw * 0.5, x + shw * 0.5
    path = skia.Path()
    path.moveTo(neck_x - shw * 0.46, neck + 2 * s)
    path.lineTo(neck_x + shw * 0.46, neck + 2 * s)
    path.quadTo(tr + 3 * s, (neck + hip) / 2, tr, hip + 3 * s)
    path.lineTo(tl, hip + 3 * s)
    path.quadTo(tl - 3 * s, (neck + hip) / 2, neck_x - shw * 0.46, neck + 2 * s)
    path.close()
    tp = P(sc)
    tp.setShader(skia.GradientShader.MakeLinear([skia.Point(tl, neck), skia.Point(tr, hip)], [shade("#%06x" % (sc & 0xFFFFFF), 1.08), sc]))
    c.drawPath(path, tp)
    if "chef" in ex:
        for i in range(3):
            for side in (-1, 1):
                c.drawCircle(x + side * 5 * s, neck + (10 + i * 8) * s, 1.3 * s, P(C("#333333")))
    if "hood_jacket" in ex:
        c.drawLine(x, neck + 4 * s, x, hip, P(C("#8a8a8a"), 1.2 * s))
    if "shawl" in ex:
        sp = skia.Path()
        sp.moveTo(neck_x - shw * 0.55, neck + 1 * s)
        sp.lineTo(neck_x + shw * 0.55, neck + 1 * s)
        sp.lineTo(neck_x + shw * 0.3, neck + 18 * s)
        sp.lineTo(neck_x, neck + 24 * s)
        sp.lineTo(neck_x - shw * 0.3, neck + 18 * s)
        sp.close()
        c.drawPath(sp, P(C(cfg.get("shawl", "#c9a0a0"))))
    if act == "bed":
        # blanket
        rrect(c, x - shw * 1.2, hip - 25 * s, x + shw * 1.6, hip + 40 * s, 10 * s, P(C("#dfe9f2")))
        c.drawLine(x - shw * 1.2, hip - 20 * s, x + shw * 1.6, hip - 20 * s, P(C("#b8c9d9"), 3 * s))
    # ---- neck + head
    hr_px = hr * s
    hx = neck_x + facing * 1.5 * s
    hy = neck - hr_px * 1.05
    if emo in ("sad", "cry"):
        hy += 2 * s
    if shake == 1:
        hy += math.sin(t * 18) * 1.2 * s
    rrect(c, neck_x - 4 * s, neck - 7 * s, neck_x + 4 * s, neck + 4 * s, 3 * s, P(shade(skin, 0.88)))
    draw_head(c, cfg, hx, hy, hr_px, emo, facing, t, ph, es)
    # ---- front arm
    sx_f = neck_x + facing * shw * 0.42
    a_front = swing + 0.05 * facing
    if act == "sit":
        a_front = 0.55 * facing
    if act == "kneel":
        a_front = 0.9 * facing
    if act == "bed":
        a_front = 0.2 * facing
    if emo in ("joy",) and act in ("idle",):
        a_front = facing * (2.4 + math.sin(t * 8) * 0.25)  # waving / celebrating
    ex2, ey2 = limb(c, sx_f, sy, a_front, arm_len, lw, sc)
    a2 = a_front + (0.35 * facing if act in ("sit", "kneel") else 0.12)
    hx3, hy3 = limb(c, ex2, ey2, a2, arm_len * 0.9, lw * 0.95, sc)
    c.drawCircle(hx3, hy3, lw * 0.58, P(C(skin)))
    if "patch" in ex:
        rrect(c, ex2 - 3.5 * s, ey2 - 3.5 * s, ex2 + 3.5 * s, ey2 + 3.5 * s, 1.2 * s, P(C("#8b5a2b")))
        c.drawLine(ex2 - 2.5 * s, ey2 - 2.5 * s, ex2 + 2.5 * s, ey2 + 2.5 * s, P(C("#d8b38a"), 0.6 * s))
    if "cane" in ex and act in ("idle", "walk"):
        c.drawLine(hx3, hy3, hx3 + facing * 4 * s, ground, P(C("#5a3a1f"), 2.6 * s))
        c.drawLine(hx3 - facing * 3 * s, hy3, hx3 + facing * 2 * s, hy3, P(C("#5a3a1f"), 2.6 * s))
    return hx, hy, hr_px


def draw_head(c, cfg, hx, hy, r, emo, facing, t, ph, es):
    e = EMO.get(emo, EMO["neutral"])
    eye_open, brow_in, brow_h, mouth, curve, blush, tears, shake = e
    skin, hairc = cfg["skin"], cfg["hair"]
    style = cfg["style"]
    ex = cfg.get("extras", [])
    fo = facing * r * 0.12  # 3/4 view offset for features
    # back hair
    hp = P(C(hairc))
    if style == "long":
        rrect(c, hx - r * 1.08, hy - r * 0.6, hx + r * 1.08, hy + r * 1.55, r * 0.5, hp)
    if style == "ponytail":
        oval(c, hx - facing * r * 1.05, hy + r * 0.1, r * 0.35, r * 0.75, hp)
    if style == "bun":
        c.drawCircle(hx - facing * r * 0.2, hy - r * 1.02, r * 0.42, hp)
    if style == "pigtails":
        for sd in (-1, 1):
            oval(c, hx + sd * r * 1.12, hy + r * 0.1, r * 0.34, r * 0.5, hp)
            c.drawCircle(hx + sd * r * 0.98, hy - r * 0.18, r * 0.11, P(C("#f2b134")))
    if "hood_jacket" in ex:
        pass
    # ears
    for sd in (-1, 1):
        c.drawCircle(hx + sd * r * 0.97 + fo * 0.3, hy + r * 0.08, r * 0.2, P(shade(skin, 0.92)))
    # face
    fp = P(C(skin))
    fp.setShader(skia.GradientShader.MakeRadial(skia.Point(hx + fo - r * 0.25, hy - r * 0.3), r * 1.5, [shade(skin, 1.08), C(skin), shade(skin, 0.85)], [0.0, 0.6, 1.0]))
    oval(c, hx, hy, r, r * 1.04, fp)
    # beard
    if "beard" in ex:
        bp = skia.Path()
        bp.moveTo(hx - r * 0.92, hy + r * 0.05)
        bp.quadTo(hx - r * 0.9, hy + r * 1.25, hx + fo, hy + r * 1.22)
        bp.quadTo(hx + r * 0.9, hy + r * 1.25, hx + r * 0.92, hy + r * 0.05)
        bp.quadTo(hx + fo, hy + r * 0.55, hx - r * 0.92, hy + r * 0.05)
        c.drawPath(bp, P(shade(hairc, 1.15, 235)))
    if "beard_trim" in ex:
        c.drawArc(skia.Rect.MakeLTRB(hx - r * 0.75 + fo, hy + r * 0.0, hx + r * 0.75 + fo, hy + r * 1.05), 20, 140, False, P(shade(hairc, 1.1, 200), r * 0.12))
    # blush
    if blush > 0:
        for sd in (-1, 1):
            c.drawCircle(hx + sd * r * 0.55 + fo, hy + r * 0.38, r * 0.2, P(C("#ff7f8f", int(110 * blush)), blur=r * 0.08))
    # eyes
    blink = 1.0
    bt = (t + ph) % 3.7
    if bt < 0.12:
        blink = abs(bt - 0.06) / 0.06
    ey = hy + r * 0.05
    esp = r * 0.38
    ew = r * 0.16 * es
    eh = r * 0.21 * es
    look_y = r * 0.04 if emo in ("sad", "cry") else (-r * 0.03 if emo == "hope" else 0)
    for sd in (-1, 1):
        exx = hx + sd * esp + fo
        if eye_open <= 0.01:  # happy closed arcs
            p = P(C("#2b1d14"), r * 0.07)
            path = skia.Path()
            path.moveTo(exx - ew, ey + eh * 0.2)
            path.quadTo(exx, ey - eh * 1.0, exx + ew, ey + eh * 0.2)
            c.drawPath(path, p)
            continue
        op = eye_open * blink
        if op < 0.12:
            c.drawLine(exx - ew, ey, exx + ew, ey, P(C("#2b1d14"), r * 0.06))
            continue
        oval(c, exx, ey, ew, eh * op, P(C("#ffffff")))
        ir = min(ew, eh * op) * 0.78 * (0.75 if emo in ("surprised", "scared") else 1)
        ix = exx + facing * ew * 0.18
        iy = ey + look_y
        c.save()
        clip = skia.Path()
        clip.addOval(skia.Rect.MakeLTRB(exx - ew, ey - eh * op, exx + ew, ey + eh * op))
        c.clipPath(clip, doAntiAlias=True)
        c.drawCircle(ix, iy, ir, P(C("#5a3b22")))
        c.drawCircle(ix, iy, ir * 0.55, P(C("#120a05")))
        c.drawCircle(ix - ir * 0.35, iy - ir * 0.38, ir * 0.3, P(C("#ffffff")))
        if tears:
            c.drawCircle(ix + ir * 0.3, iy + ir * 0.3, ir * 0.18, P(C("#ffffff", 200)))
        # upper lid for sad/cry/warm
        if emo in ("sad", "cry", "warm", "angry"):
            lid = skia.Path()
            if emo == "angry":
                lid.moveTo(exx - ew * 1.2, ey - eh * op * (0.9 if sd > 0 else 0.2))
                lid.lineTo(exx + ew * 1.2, ey - eh * op * (0.2 if sd > 0 else 0.9))
            else:
                lid.moveTo(exx - ew * 1.2, ey - eh * op * (0.9 if sd < 0 else 0.25))
                lid.lineTo(exx + ew * 1.2, ey - eh * op * (0.25 if sd < 0 else 0.9))
            lid.lineTo(exx + ew * 1.2, ey - eh * 2)
            lid.lineTo(exx - ew * 1.2, ey - eh * 2)
            lid.close()
            c.drawPath(lid, P(C(skin)))
        c.restore()
        oval(c, exx, ey, ew, eh * op, P(C("#2b1d14", 200), r * 0.035))
    # tears
    if tears:
        tp = P(C("#9fd3ff", 210))
        for sd in (-1, 1):
            exx = hx + sd * esp + fo
            c.drawLine(exx + sd * ew * 0.3, ey + eh * 0.5, exx + sd * ew * 0.4, hy + r * 0.85, P(C("#9fd3ff", 170), r * 0.07))
            k = ((t * 0.9 + (0.5 if sd > 0 else 0)) % 1.0)
            oval(c, exx + sd * ew * 0.45, ey + eh * 0.6 + k * r * 1.0, r * 0.065, r * 0.09, tp)
    # brows
    bc = shade(hairc, 0.6) if hairc not in ("#d9d9d9", "#e6e6e6") else C("#9a9a9a")
    by = ey - eh * 1.45 - brow_h * r
    for sd in (-1, 1):
        exx = hx + sd * esp + fo
        inner = (exx - sd * ew * 1.0, by - brow_in * r * 0.16)
        outer = (exx + sd * ew * 1.1, by + brow_in * r * 0.06)
        c.drawLine(inner[0], inner[1], outer[0], outer[1], P(bc, r * 0.075))
    # scar
    if "scar" in ex:
        sx = hx + esp + fo
        c.drawLine(sx - r * 0.05, by - r * 0.15, sx + r * 0.18, by + r * 0.2, P(shade(skin, 1.25), r * 0.05))
    # nose
    nx = hx + fo * 1.5
    c.drawArc(skia.Rect.MakeLTRB(nx - r * 0.09, hy + r * 0.12, nx + r * 0.09, hy + r * 0.34), 0, 180, False, P(shade(skin, 0.72), r * 0.04))
    # mouth
    mx, my = hx + fo, hy + r * 0.56
    mw = r * 0.3
    mcol = C("#7a2e2e")
    if mouth == "line" or mouth == "smile" or mouth == "frown":
        p = skia.Path()
        cv = curve * r * 0.22
        p.moveTo(mx - mw, my - cv * 0.3)
        p.quadTo(mx, my + cv, mx + mw, my - cv * 0.3)
        c.drawPath(p, P(mcol, r * 0.065))
    elif mouth == "open_smile":
        p = skia.Path()
        p.moveTo(mx - mw * 1.25, my - r * 0.05)
        p.quadTo(mx, my - r * 0.02, mx + mw * 1.25, my - r * 0.05)
        p.quadTo(mx, my + r * 0.42, mx - mw * 1.25, my - r * 0.05)
        p.close()
        c.drawPath(p, P(C("#5a1d1d")))
        c.save()
        c.clipPath(p, doAntiAlias=True)
        oval(c, mx, my + r * 0.3, mw * 0.8, r * 0.15, P(C("#e86a72")))
        rrect(c, mx - mw * 1.2, my - r * 0.1, mx + mw * 1.2, my + r * 0.04, r * 0.03, P(C("#ffffff")))
        c.restore()
    elif mouth == "o":
        oval(c, mx, my + r * 0.04, r * 0.11, r * 0.15, P(C("#5a1d1d")))
    elif mouth == "cry":
        p = skia.Path()
        wob = math.sin(t * 14) * r * 0.02
        p.moveTo(mx - mw, my + r * 0.12)
        p.quadTo(mx, my - r * 0.12 + wob, mx + mw, my + r * 0.12)
        p.quadTo(mx, my + r * 0.05, mx - mw, my + r * 0.12)
        p.close()
        c.drawPath(p, P(C("#5a1d1d")))
    elif mouth == "wavy":
        p = skia.Path()
        p.moveTo(mx - mw, my + r * 0.04)
        for i in range(1, 7):
            p.lineTo(mx - mw + i * mw / 3, my + (r * 0.05 if i % 2 else -r * 0.01) + math.sin(t * 20) * r * 0.01)
        c.drawPath(p, P(mcol, r * 0.055))
    # front hair
    draw_hair_front(c, cfg, hx, hy, r, facing, t)
    # glasses
    if "glasses" in ex:
        gp = P(C("#2b2b2b"), r * 0.055)
        for sd in (-1, 1):
            exx = hx + sd * esp + fo
            c.drawCircle(exx, ey, r * 0.24, gp)
            c.drawCircle(exx, ey, r * 0.23, P(C("#ffffff", 28)))
        c.drawLine(hx - esp + fo + r * 0.24, ey, hx + esp + fo - r * 0.24, ey, gp)
    if "phone" in ex:
        px, py = hx + facing * r * 0.98, hy + r * 0.1
        rrect(c, px - r * 0.2, py - r * 0.42, px + r * 0.2, py + r * 0.42, r * 0.08, P(C("#1c1c22")))
        rrect(c, px - r * 0.15, py - r * 0.34, px + r * 0.15, py + r * 0.34, r * 0.05, P(C("#7fc8ff", 200)))
        c.drawCircle(px, py, r * 0.6, P(C("#9fd8ff", 40), blur=r * 0.3))
        c.drawCircle(px - facing * r * 0.15, py + r * 0.35, r * 0.18, P(C(skin)))
    # hats
    if "cap" in ex:
        cc = C(cfg.get("cap", "#444444"))
        c.drawArc(skia.Rect.MakeLTRB(hx - r * 1.02, hy - r * 1.12, hx + r * 1.02, hy + r * 0.4), 180, 180, True, P(cc))
        rrect(c, hx + facing * r * 0.2 - r * 0.15, hy - r * 0.42, hx + facing * r * 1.35 + r * 0.15, hy - r * 0.28, r * 0.08, P(shade(cfg.get("cap", "#444444"), 0.8)))
    if "cap_back" in ex:
        cc = C(cfg.get("cap", "#444444"))
        c.drawArc(skia.Rect.MakeLTRB(hx - r * 1.02, hy - r * 1.12, hx + r * 1.02, hy + r * 0.4), 180, 180, True, P(cc))
        rrect(c, hx - facing * r * 1.3 - r * 0.1, hy - r * 0.42, hx - facing * r * 0.5, hy - r * 0.3, r * 0.06, P(shade(cfg.get("cap", "#444444"), 0.8)))
    if "beanie" in ex:
        bcol = cfg.get("beanie", "#7a2f2f")
        c.drawArc(skia.Rect.MakeLTRB(hx - r * 1.05, hy - r * 1.25, hx + r * 1.05, hy + r * 0.5), 180, 180, True, P(C(bcol)))
        rrect(c, hx - r * 1.08, hy - r * 0.5, hx + r * 1.08, hy - r * 0.25, r * 0.1, P(shade(bcol, 0.8)))
    if "chef" in ex:
        rrect(c, hx - r * 0.8, hy - r * 2.0, hx + r * 0.8, hy - r * 0.55, r * 0.2, P(C("#fafafa")))
        for k in (-0.5, 0, 0.5):
            c.drawCircle(hx + k * r, hy - r * 2.0, r * 0.45, P(C("#fafafa")))
        rrect(c, hx - r * 0.9, hy - r * 0.75, hx + r * 0.9, hy - r * 0.5, r * 0.08, P(C("#e5e5e5")))


def draw_hair_front(c, cfg, hx, hy, r, facing, t):
    style, hc = cfg["style"], cfg["hair"]
    hp = P(C(hc))
    hl = P(shade(hc, 1.25, 120), r * 0.06)
    if style == "curly":
        rnd = random.Random(3)
        for i in range(16):
            a = math.pi + i / 15 * math.pi
            rr = r * (0.95 + rnd.uniform(-0.05, 0.12))
            c.drawCircle(hx + math.cos(a) * rr * 0.92, hy + math.sin(a) * rr * 0.9 - r * 0.05, r * 0.3, hp)
        for i in range(5):
            c.drawCircle(hx - r * 0.5 + i * r * 0.25 + facing * r * 0.1, hy - r * 0.72, r * 0.28, hp)
    elif style in ("short", "short_messy", "buzz", "long", "ponytail", "pigtails", "bun"):
        alpha = 150 if style == "buzz" else 255
        p = skia.Path()
        p.moveTo(hx - r * 1.03, hy + r * 0.05)
        p.cubicTo(hx - r * 1.15, hy - r * 1.35, hx + r * 1.15, hy - r * 1.35, hx + r * 1.03, hy + r * 0.05)
        if style == "buzz":
            p.quadTo(hx, hy - r * 0.85, hx - r * 1.03, hy + r * 0.05)
        elif style in ("long", "pigtails", "ponytail", "bun"):
            p.quadTo(hx + facing * r * 0.2, hy - r * 0.5, hx - facing * r * 0.3, hy - r * 0.35)
            p.quadTo(hx - r * 0.7, hy - r * 0.45, hx - r * 1.03, hy + r * 0.05)
        else:
            p.lineTo(hx + r * 0.95, hy - r * 0.25)
            p.quadTo(hx + r * 0.3, hy - r * 0.55, hx - facing * r * 0.1, hy - r * 0.42)
            p.quadTo(hx - r * 0.5, hy - r * 0.6, hx - r * 1.03, hy + r * 0.05)
        c.drawPath(p, P(C(hc, alpha)))
        if style == "short_messy":
            for k in range(5):
                xx = hx - r * 0.6 + k * r * 0.3
                tri = skia.Path()
                tri.moveTo(xx - r * 0.18, hy - r * 0.95)
                tri.lineTo(xx + facing * r * 0.15, hy - r * 1.3)
                tri.lineTo(xx + r * 0.18, hy - r * 0.95)
                tri.close()
                c.drawPath(tri, hp)
        if style != "buzz":
            c.drawArc(skia.Rect.MakeLTRB(hx - r * 0.7, hy - r * 1.05, hx + r * 0.5, hy - r * 0.2), 200, 60, False, hl)
    elif style == "spiky":
        for k in range(7):
            xx = hx - r * 0.9 + k * r * 0.3
            tri = skia.Path()
            tri.moveTo(xx - r * 0.25, hy - r * 0.45)
            tri.lineTo(xx + facing * r * 0.1, hy - r * 1.45)
            tri.lineTo(xx + r * 0.25, hy - r * 0.45)
            tri.close()
            c.drawPath(tri, hp)
        c.drawArc(skia.Rect.MakeLTRB(hx - r * 1.03, hy - r * 1.05, hx + r * 1.03, hy + r * 0.3), 180, 180, True, hp)
    elif style == "bald_sides":
        for sd in (-1, 1):
            oval(c, hx + sd * r * 0.9, hy - r * 0.15, r * 0.22, r * 0.38, hp)
        c.drawArc(skia.Rect.MakeLTRB(hx - r * 0.5, hy - r * 0.95, hx + r * 0.1, hy - r * 0.5), 200, 70, False, P(C("#ffffff", 90), r * 0.06))


# --------------------------------------------------------------------------------------
def draw_dog(c, cfg, x, emo, act, facing, t, seed=0, ground=GROUND):
    fur, fur2, earc = C(cfg["fur"]), C(cfg["fur2"]), C(cfg["ears"])
    s = 1.55
    ph = random.Random(seed).uniform(0, 6)
    wag_speed = {"joy": 16, "happy": 12, "warm": 6, "surprised": 3}.get(emo, 1.5)
    wag_amp = {"joy": 0.6, "happy": 0.5, "warm": 0.35}.get(emo, 0.15)
    tail_base = -0.2 if emo in ("sad", "scared") else 0.9
    jump = 0
    if act == "jump":
        jump = abs(math.sin(t * 5)) * 70
    w = t * 9 + ph
    by = ground - 62 * s - jump
    if act == "sit":
        by = ground - 58 * s
    legw = 11 * s
    # tail
    ta = tail_base + math.sin(t * wag_speed) * wag_amp
    tx0, ty0 = x - facing * 48 * s, by - 6 * s
    tx1 = tx0 - facing * math.cos(ta) * 40 * s
    ty1 = ty0 - math.sin(ta) * 40 * s
    tp = skia.Path()
    tp.moveTo(tx0, ty0)
    tp.quadTo((tx0 + tx1) / 2 - facing * 6 * s, (ty0 + ty1) / 2 - 8 * s, tx1, ty1)
    c.drawPath(tp, P(fur, 9 * s))
    # legs
    legs = [(-34, 0), (-22, 3.1), (26, 1.5), (38, 4.6)]
    for i, (lx, lp) in enumerate(legs):
        if act == "sit" and lx < 0:
            oval(c, x + facing * (lx + 8) * s, ground - 14 * s, 26 * s, 16 * s, P(shade(cfg["fur"], 0.85)))
            oval(c, x + facing * (lx + 20) * s, ground - 3 * s, 10 * s, 5 * s, P(fur2))
            continue
        a = math.sin(w + lp) * 0.45 if act == "walk" else 0
        if act == "jump":
            a = 0.5 * math.sin(t * 5 + lp)
        col = fur if i % 2 else shade(cfg["fur"], 0.85)
        top = by + 10 * s if not (act == "sit") else by + 10 * s
        ln = (ground - top - jump) if act != "sit" else ground - top
        ex_, ey_ = limb(c, x + facing * lx * s, top, a, ln - 4 * s, legw, col)
        oval(c, ex_ + facing * 3 * s, ey_, 8 * s, 4.5 * s, P(fur2))
    # body
    c.save()
    if act == "sit":
        c.rotate(-facing * 25, x, by)
    bp = P(fur)
    bp.setShader(skia.GradientShader.MakeLinear([skia.Point(x, by - 30 * s), skia.Point(x, by + 30 * s)], [shade(cfg["fur"], 1.08), shade(cfg["fur"], 0.88)]))
    oval(c, x, by, 55 * s, 28 * s, bp)
    oval(c, x + facing * 18 * s, by + 10 * s, 26 * s, 15 * s, P(fur2))
    c.restore()
    # head
    hx = x + facing * 50 * s
    hy = by - 34 * s + (math.sin(t * 2) * 2 if act != "walk" else math.sin(w * 2) * 2)
    if act == "sit":
        hy -= 18 * s
        hx -= facing * 14 * s
    if emo in ("sad",):
        hy += 6 * s
    # collar
    c.drawLine(hx - facing * 22 * s, hy + 22 * s, hx - facing * 6 * s, hy + 30 * s, P(C(cfg.get("collar", "#c0392b")), 7 * s))
    c.drawCircle(hx - facing * 12 * s, hy + 32 * s, 4.5 * s, P(C("#f1c40f")))
    # ears back
    ear_a = {"sad": 0.35, "scared": 0.45, "joy": -0.35, "happy": -0.2, "surprised": -0.45}.get(emo, 0.05)
    for sd, col in ((-1, shade(cfg["ears"], 0.8)), (1, earc)):
        c.save()
        ex0 = hx + sd * 16 * s - facing * 4 * s
        c.rotate(math.degrees(ear_a) * sd + math.sin(t * 3 + sd) * 3, ex0, hy - 18 * s)
        oval(c, ex0 + sd * 6 * s, hy - 2 * s, 11 * s, 24 * s, P(col))
        c.restore()
    hp = P(fur)
    hp.setShader(skia.GradientShader.MakeRadial(skia.Point(hx - 8 * s, hy - 10 * s), 40 * s, [shade(cfg["fur"], 1.12), fur]))
    oval(c, hx, hy, 30 * s, 27 * s, hp)
    # snout
    sx = hx + facing * 20 * s
    oval(c, sx, hy + 10 * s, 19 * s, 13 * s, P(fur2))
    oval(c, sx + facing * 12 * s, hy + 4 * s, 6.5 * s, 5 * s, P(C("#1d1d1d")))
    c.drawCircle(sx + facing * 10 * s, hy + 2.5 * s, 1.6 * s, P(C("#ffffff", 180)))
    # mouth / tongue
    if emo in ("joy", "happy", "warm"):
        oval(c, sx + facing * 2 * s, hy + 22 * s, 6 * s, 9 * s if emo != "warm" else 5 * s, P(C("#e85d75")))
    else:
        c.drawLine(sx, hy + 17 * s, sx + facing * 8 * s, hy + 15 * s, P(C("#3a2a1a"), 1.6 * s))
    # eyes
    blink = 1.0
    bt = (t + ph) % 4.1
    if bt < 0.12:
        blink = abs(bt - 0.06) / 0.06
    big = 1.3 if emo in ("surprised", "scared") else 1.0
    for sd in (-1, 1):
        exx = hx + facing * 4 * s + sd * 11 * s
        ey = hy - 6 * s
        if emo == "joy":
            pth = skia.Path()
            pth.moveTo(exx - 5 * s, ey + 1 * s)
            pth.quadTo(exx, ey - 6 * s, exx + 5 * s, ey + 1 * s)
            c.drawPath(pth, P(C("#1d1d1d"), 2.2 * s))
            continue
        oval(c, exx, ey, 6.5 * s * big, 7.5 * s * big * blink, P(C("#1a120c")))
        if blink > 0.5:
            c.drawCircle(exx - 2 * s, ey - 2.5 * s, 2.2 * s, P(C("#ffffff")))
            c.drawCircle(exx + 2 * s, ey + 2 * s, 1 * s, P(C("#ffffff", 180)))
        if emo in ("sad", "scared"):
            c.drawLine(exx - sd * 6 * s, ey - 12 * s, exx + sd * 6 * s, ey - 8 * s, P(shade(cfg["fur"], 0.6), 2.2 * s))
    return hx, hy, 30 * s


# --------------------------------------------------------------------------------------
# Environments
SKY = {
    "day": ["#6fb7e8", "#bfe3f7", "#e8f6ff"],
    "sunset": ["#2c2f66", "#c9617a", "#ffb36b"],
    "night": ["#070b1f", "#121d40", "#25335f"],
}


def sky(c, time, t, weather, x0=-600, x1=1680):
    cols = SKY[time]
    if weather in ("rain",):
        cols = ["#3c4656", "#5b6575", "#7c8695"] if time != "night" else ["#05070d", "#111723", "#1d2535"]
    if weather == "snow":
        cols = ["#8b9cb0", "#b8c5d3", "#dde5ee"] if time != "night" else ["#141a2a", "#26304a", "#3a4560"]
    p = P(C(cols[0]))
    p.setShader(skia.GradientShader.MakeLinear([skia.Point(0, -400), skia.Point(0, GROUND)], [C(x) for x in cols], [0, 0.6, 1]))
    c.drawRect(skia.Rect.MakeLTRB(x0, -900, x1, GROUND + 50), p)
    if weather in (None, ""):
        if time == "day":
            c.drawCircle(860, 240, 90, P(C("#fff6c8", 120), blur=60))
            c.drawCircle(860, 240, 55, P(C("#fffbe6")))
        elif time == "sunset":
            c.drawCircle(300, 1080, 260, P(C("#ffcf7a", 120), blur=120))
            c.drawCircle(300, 1080, 120, P(C("#ffe3a3")))
        else:
            rnd = random.Random(5)
            for i in range(120):
                sx, sy = rnd.uniform(x0, x1), rnd.uniform(-400, 1000)
                tw = 0.6 + 0.4 * math.sin(t * rnd.uniform(1, 3) + i)
                c.drawCircle(sx, sy, rnd.uniform(1, 2.6), P(C("#ffffff", int(200 * tw))))
            c.drawCircle(820, 220, 90, P(C("#dfe8ff", 70), blur=50))
            c.drawCircle(820, 220, 52, P(C("#f4f7ff")))
            c.drawCircle(842, 205, 48, P(C(cols[0])))
    # clouds
    rnd = random.Random(11)
    cc = {"day": "#ffffff", "sunset": "#ffd1c2", "night": "#2c3a66"}[time]
    alpha = 200 if weather in (None, "") else 230
    if weather == "rain":
        cc = "#4a5363" if time != "night" else "#161c28"
    for i in range(6):
        cx = (rnd.uniform(x0, x1) + t * rnd.uniform(6, 14)) % (x1 - x0) + x0
        cy = rnd.uniform(-200, 700)
        for k in range(4):
            c.drawCircle(cx + k * 55, cy + (k % 2) * 18, rnd.uniform(45, 75), P(C(cc, alpha), blur=18))


def skyline(c, time, seed=1, base=GROUND - 120, x0=-600, x1=1680, col="#30395a"):
    rnd = random.Random(seed)
    x = x0
    dark = {"day": "#8aa3bd", "sunset": "#5a3d63", "night": "#141a33"}[time]
    while x < x1:
        w = rnd.uniform(90, 170)
        h = rnd.uniform(250, 650)
        c.drawRect(skia.Rect.MakeLTRB(x, base - h, x + w, base + 200), P(C(dark)))
        if time != "day":
            for wy in range(int(base - h + 30), int(base), 42):
                for wx in range(int(x + 14), int(x + w - 20), 30):
                    if rnd.random() < 0.38:
                        c.drawRect(skia.Rect.MakeXYWH(wx, wy, 13, 18), P(C("#ffd98a", 200)))
        x += w + rnd.uniform(4, 20)


def houses(c, time, seed=2, base=GROUND - 40, sign=None):
    rnd = random.Random(seed)
    x = -620
    pal = ["#d9a679", "#b5c9a0", "#e8d2a6", "#a9bcd0", "#d1a3a4", "#c9b79c"]
    night = time == "night"
    i = 0
    while x < 1700:
        w = rnd.uniform(260, 340)
        h = rnd.uniform(420, 560)
        col = pal[rnd.randrange(len(pal))]
        f = 0.45 if night else (0.75 if time == "sunset" else 1.0)
        c.drawRect(skia.Rect.MakeLTRB(x, base - h, x + w, base), P(shade(col, f)))
        roof = skia.Path()
        roof.moveTo(x - 15, base - h)
        roof.lineTo(x + w / 2, base - h - 110)
        roof.lineTo(x + w + 15, base - h)
        roof.close()
        c.drawPath(roof, P(shade("#7a4a3a", f)))
        for wy in (base - h + 70, base - h + 230):
            for wx in (x + 40, x + w - 110):
                lit = night and rnd.random() < 0.7 or time == "sunset" and rnd.random() < 0.4
                wc = C("#ffd27a") if lit else shade("#9ec3dd", f)
                c.drawRect(skia.Rect.MakeXYWH(wx, wy, 70, 95), P(wc))
                if lit:
                    c.drawRect(skia.Rect.MakeXYWH(wx - 20, wy - 20, 110, 135), P(C("#ffcf70", 60), blur=25))
                c.drawRect(skia.Rect.MakeXYWH(wx, wy, 70, 95), P(shade("#ffffff", f), 6, cap=False))
        c.drawRect(skia.Rect.MakeXYWH(x + w / 2 - 40, base - 170, 80, 170), P(shade("#6b4430", f)))
        i += 1
        x += w + 10
    if sign:
        sy = base - 860
        c.drawRect(skia.Rect.MakeLTRB(170, sy - 70, 910, sy + 40), P(C("#ffd76a", 110), blur=34))
        rrect(c, 180, sy - 62, 900, sy + 32, 18, P(C("#2b2b2b")))
        draw_text_center(c, sign, 540, sy, 54, "#ffd76a")


def draw_text_center(c, txt, x, y, size, col):
    from engine.text import font_bold
    f = font_bold(size)
    w = f.measureText(txt)
    c.drawString(txt, x - w / 2, y, f, P(C(col)))


def lamp(c, x, time):
    c.drawRect(skia.Rect.MakeLTRB(x - 6, GROUND - 520, x + 6, GROUND), P(C("#2e2e33")))
    rrect(c, x - 26, GROUND - 560, x + 26, GROUND - 515, 10, P(C("#2e2e33")))
    if time != "day":
        c.drawCircle(x, GROUND - 530, 90, P(C("#ffd27a", 110), blur=50))
        c.drawCircle(x, GROUND - 530, 18, P(C("#fff1c4")))
        cone = skia.Path()
        cone.moveTo(x - 20, GROUND - 520)
        cone.lineTo(x + 20, GROUND - 520)
        cone.lineTo(x + 170, GROUND)
        cone.lineTo(x - 170, GROUND)
        cone.close()
        c.drawPath(cone, P(C("#ffd27a", 30), blur=10))


def bench(c, x0, x1, y=GROUND):
    wood = C("#8b5a33")
    for k in range(3):
        rrect(c, x0, y - 175 + k * 22, x1, y - 160 + k * 22, 5, P(shade("#8b5a33", 0.9 + k * 0.05)))
    rrect(c, x0 - 10, y - 115, x1 + 10, y - 98, 5, P(wood))
    for lx in (x0 + 20, x1 - 30):
        c.drawRect(skia.Rect.MakeLTRB(lx, y - 100, lx + 12, y), P(C("#333333")))


def chair(c, x, facing, y=GROUND):
    wood = "#7a4f2e"
    rrect(c, x - 55, y - 120, x + 55, y - 102, 4, P(C(wood)))
    for lx in (x - 50, x + 40):
        c.drawRect(skia.Rect.MakeLTRB(lx, y - 104, lx + 10, y), P(shade(wood, 0.8)))
    bx = x - facing * 55
    c.drawRect(skia.Rect.MakeLTRB(bx - 6, y - 300, bx + 6, y - 104), P(shade(wood, 0.85)))
    rrect(c, bx - 10, y - 300, bx + 10, y - 230, 4, P(shade(wood, 0.95)))


def ground_plane(c, col1, col2, x0=-600, x1=1680):
    p = P(C(col1))
    p.setShader(skia.GradientShader.MakeLinear([skia.Point(0, GROUND - 20), skia.Point(0, GROUND + 700)], [C(col1), C(col2)]))
    c.drawRect(skia.Rect.MakeLTRB(x0, GROUND - 20, x1, GROUND + 900), p)


def tree(c, x, scale, time, seed):
    rnd = random.Random(seed)
    f = {"day": 1.0, "sunset": 0.7, "night": 0.35}[time]
    c.drawRect(skia.Rect.MakeLTRB(x - 18 * scale, GROUND - 330 * scale, x + 18 * scale, GROUND), P(shade("#6b4a2f", f)))
    for i in range(9):
        cx = x + rnd.uniform(-110, 110) * scale
        cy = GROUND - 380 * scale + rnd.uniform(-120, 60) * scale
        col = rnd.choice(["#4f8a3c", "#5e9c45", "#3f7a33", "#6aa84f"])
        c.drawCircle(cx, cy, rnd.uniform(70, 110) * scale, P(shade(col, f)))


def draw_environment(c, bg, time, t, weather, shot):
    if bg in ("room", "hospital", "hallway", "stairs", "stage"):
        return draw_interior(c, bg, time, t, weather, shot)
    sky(c, time, t, weather)
    if bg in ("street", "busstop", "alley"):
        skyline(c, time, seed=4)
    else:
        # hills
        f = {"day": 1.0, "sunset": 0.65, "night": 0.3}[time]
        c.drawCircle(100, GROUND + 520, 900, P(shade("#7fb069", f * 0.9)))
        c.drawCircle(1100, GROUND + 600, 950, P(shade("#6a9c55", f * 0.9)))
    night = time == "night"
    if bg == "street":
        houses(c, time, sign=shot.get("sign"))
        ground_plane(c, "#a7a39b" if not night else "#3d3d44", "#4b4b52" if not night else "#1f1f25")
        c.drawRect(skia.Rect.MakeLTRB(-600, GROUND + 160, 1680, GROUND + 900), P(C("#3a3a40" if not night else "#18181c")))
        for k in range(-6, 14):
            c.drawRect(skia.Rect.MakeXYWH(k * 160, GROUND + 330, 90, 14), P(C("#e8e2c8", 200)))
        for lx in (-200, 160, 920, 1280):
            lamp(c, lx, time)
    elif bg == "busstop":
        houses(c, time, seed=7)
        ground_plane(c, "#a7a39b" if not night else "#3d3d44", "#4b4b52" if not night else "#1f1f25")
        c.drawRect(skia.Rect.MakeLTRB(-600, GROUND + 160, 1680, GROUND + 900), P(C("#3a3a40" if not night else "#18181c")))
        # shelter
        c.drawRect(skia.Rect.MakeLTRB(150, GROUND - 620, 930, GROUND - 590), P(C("#2c3e50")))
        for px in (165, 900):
            c.drawRect(skia.Rect.MakeLTRB(px, GROUND - 600, px + 14, GROUND), P(C("#2c3e50")))
        c.drawRect(skia.Rect.MakeLTRB(180, GROUND - 590, 900, GROUND - 200), P(C("#bfe3f7", 60)))
        rrect(c, 960, GROUND - 700, 1060, GROUND - 600, 50, P(C("#1f6fb2")))
        draw_text_center(c, "BUS", 1010, GROUND - 637, 36, "#ffffff")
        c.drawRect(skia.Rect.MakeLTRB(1005, GROUND - 600, 1015, GROUND), P(C("#555555")))
        bench(c, 300, 780)
        lamp(c, -150, time)
        lamp(c, 1250, time)
    elif bg == "park":
        for i, tx in enumerate((-250, 120, 780, 1180)):
            tree(c, tx, 1.25, time, i)
        ground_plane(c, "#7fb069" if not night else "#24361f", "#4f7a3c" if not night else "#121c10")
        c.drawRect(skia.Rect.MakeLTRB(-600, GROUND + 40, 1680, GROUND + 160), P(C("#cdb892" if not night else "#4a4234")))
        bench(c, 330, 750)
        lamp(c, 950, time)
    elif bg == "school":
        f = {"day": 1.0, "sunset": 0.72, "night": 0.4}[time]
        c.drawRect(skia.Rect.MakeLTRB(-500, GROUND - 900, 1580, GROUND - 30), P(shade("#b5553c", f)))
        for row in range(3):
            for k in range(-2, 10):
                c.drawRect(skia.Rect.MakeXYWH(k * 210 - 40, GROUND - 840 + row * 250, 140, 170), P(shade("#a8d4f0", f)))
                c.drawRect(skia.Rect.MakeXYWH(k * 210 - 40, GROUND - 840 + row * 250, 140, 170), P(C("#ffffff"), 8, cap=False))
        rrect(c, 290, GROUND - 1010, 790, GROUND - 900, 14, P(C("#f4efe2")))
        draw_text_center(c, "MAPLEWOOD SCHOOL", 540, GROUND - 938, 44, "#7a2e1f")
        ground_plane(c, "#9cc584" if time != "night" else "#2d4026", "#6c9a58")
        # fence
        fy = GROUND - 10
        c.drawLine(-600, fy - 240, 1680, fy - 240, P(C("#5c6670"), 8))
        c.drawLine(-600, fy - 60, 1680, fy - 60, P(C("#5c6670"), 8))
        for k in range(-20, 60):
            c.drawLine(k * 40, fy - 260, k * 40, fy, P(C("#6c7680"), 5))
    elif bg == "alley":
        f = {"day": 0.9, "sunset": 0.6, "night": 0.3}[time]
        for sd in (-1, 1):
            wall = skia.Path()
            xa = 540 + sd * 1100
            xb = 540 + sd * 260
            wall.moveTo(xa, -500)
            wall.lineTo(xb, GROUND - 900)
            wall.lineTo(xb, GROUND - 40)
            wall.lineTo(xa, GROUND + 500)
            wall.close()
            c.drawPath(wall, P(shade("#8a4b3a", f)))
            for k in range(14):
                yy = GROUND - 860 + k * 70
                c.drawLine(xb, yy, xa, yy + (k - 7) * 140 - 400 * 0, P(shade("#6a3528", f), 3))
        c.drawRect(skia.Rect.MakeLTRB(280, GROUND - 900, 800, GROUND - 40), P(shade("#c97a5a", f * 0.7)))
        ground_plane(c, "#4a4a50", "#1f1f24")
        for xx in (150, 880):
            rrect(c, xx - 60, GROUND - 170, xx + 60, GROUND, 10, P(C("#3d4a3d")))
            rrect(c, xx - 66, GROUND - 185, xx + 66, GROUND - 160, 8, P(C("#2e392e")))
        c.drawCircle(540, GROUND - 980, 140, P(C("#ffcf8a", 70), blur=60))
    weather_fx(c, weather, t, time)


def draw_interior(c, bg, time, t, weather, shot):
    if bg == "room":
        wall = P(C("#c9a27e"))
        wall.setShader(skia.GradientShader.MakeLinear([skia.Point(0, -300), skia.Point(0, GROUND)], [C("#6e4f3a"), C("#a37b5a")]))
        c.drawRect(skia.Rect.MakeLTRB(-600, -900, 1680, GROUND), wall)
        # window
        c.save()
        c.clipRect(skia.Rect.MakeLTRB(620, 380, 1000, 900))
        sky(c, time, t, weather, 600, 1020)
        skyline(c, time, seed=9, base=1000, x0=600, x1=1020)
        weather_fx(c, weather, t, time, region=(620, 380, 1000, 900))
        c.restore()
        c.drawRect(skia.Rect.MakeLTRB(620, 380, 1000, 900), P(C("#f0e6d6"), 18, cap=False))
        c.drawLine(810, 380, 810, 900, P(C("#f0e6d6"), 12))
        # frames
        rrect(c, 100, 420, 330, 640, 6, P(C("#5a3a22")))
        rrect(c, 118, 438, 312, 622, 4, P(C("#e8d7b9")))
        c.drawCircle(215, 510, 38, P(C("#c4a07a")))
        oval(c, 215, 600, 60, 30, P(C("#8a6a4a")))
        # lamp glow
        c.drawCircle(380, 900, 330, P(C("#ffcf7a", 70), blur=110))
        c.drawRect(skia.Rect.MakeLTRB(-600, GROUND - 260, 1680, GROUND - 250), P(C("#5a3d2a")))
        ground_plane(c, "#7a5233", "#3e2918")
        for k in range(-6, 16):
            c.drawLine(k * 120, GROUND, k * 120 - 300, GROUND + 900, P(C("#5c3c22", 120), 3))
        if shot.get("table"):
            draw_table(c, shot)
    elif bg == "hospital":
        wall = P(C("#cfe3dc"))
        wall.setShader(skia.GradientShader.MakeLinear([skia.Point(0, -300), skia.Point(0, GROUND)], [C("#9fbfb5"), C("#d8ebe5")]))
        c.drawRect(skia.Rect.MakeLTRB(-600, -900, 1680, GROUND), wall)
        c.save()
        c.clipRect(skia.Rect.MakeLTRB(80, 400, 430, 880))
        sky(c, time, t, weather, 60, 450)
        c.restore()
        c.drawRect(skia.Rect.MakeLTRB(80, 400, 430, 880), P(C("#ffffff"), 16, cap=False))
        # monitor
        rrect(c, 820, 520, 1040, 690, 14, P(C("#2a2f33")))
        rrect(c, 835, 535, 1025, 675, 8, P(C("#0b1a12")))
        pth = skia.Path()
        for i in range(60):
            xx = 835 + i * 190 / 59
            ph = (i / 59 * 3 + t * 1.2) % 1.0
            yy = 605 - (55 if 0.45 < ph < 0.5 else (-25 if 0.5 < ph < 0.55 else 0))
            if i == 0:
                pth.moveTo(xx, yy)
            else:
                pth.lineTo(xx, yy)
        c.drawPath(pth, P(C("#3dff8a"), 3))
        c.drawRect(skia.Rect.MakeLTRB(925, 690, 935, GROUND), P(C("#9aa4aa")))
        ground_plane(c, "#bfcfcb", "#8fa39d")
        for ch in shot.get("chars", []):
            if ch[3] == "bed":
                x = ch[1] * 1080
                rrect(c, x - 300, GROUND - 230, x + 300, GROUND - 120, 16, P(C("#e9eef2")))
                rrect(c, x - 320, GROUND - 330, x - 270, GROUND, 10, P(C("#9aa4aa")))
                rrect(c, x + 270, GROUND - 280, x + 320, GROUND, 10, P(C("#9aa4aa")))
                rrect(c, x - 270, GROUND - 300, x - 120, GROUND - 210, 30, P(C("#ffffff")))
    elif bg == "hallway":
        f = 0.55 if time == "night" else 0.9
        c.drawRect(skia.Rect.MakeLTRB(-600, -900, 1680, GROUND), P(shade("#c8b89a", f)))
        for k in range(-1, 4):
            dx = -150 + k * 420
            rrect(c, dx, GROUND - 640, dx + 230, GROUND, 6, P(shade("#6e4a2e", f)))
            c.drawCircle(dx + 195, GROUND - 320, 12, P(C("#d4af37")))
            draw_text_center(c, str(601 + k), dx + 115, GROUND - 560, 40, "#d4af37")
            c.drawCircle(dx + 320, 300, 30, P(C("#fff3c4")))
            c.drawCircle(dx + 320, 330, 200, P(C("#fff0b0", 50), blur=80))
        ground_plane(c, "#7a2e2e", "#3a1515")
    elif bg == "stairs":
        c.drawRect(skia.Rect.MakeLTRB(-600, -900, 1680, GROUND + 900), P(C("#3b3a40")))
        for k in range(12):
            y = GROUND - 700 + k * 70
            x = 1200 - k * 110
            c.drawRect(skia.Rect.MakeLTRB(-600, y, x, y + 70), P(shade("#6a6670", 0.7 + k * 0.025)))
            c.drawLine(-600, y, x, y, P(C("#8a8690"), 3))
        c.drawLine(1300, GROUND - 1100, -300, GROUND + 100, P(C("#222226"), 14))
        c.drawCircle(540, 200, 22, P(C("#fff1c4")))
        c.drawCircle(540, 260, 420, P(C("#ffe9a8", 60), blur=140))
        c.drawRect(skia.Rect.MakeLTRB(-600, GROUND - 40, 1680, GROUND + 900), P(C("#4e4b55")))
    elif bg == "stage":
        c.drawRect(skia.Rect.MakeLTRB(-600, -900, 1680, GROUND), P(C("#2a0d12")))
        for k in range(-8, 22):
            x = k * 80
            p = P(C("#8e1b2b"))
            p.setShader(skia.GradientShader.MakeLinear([skia.Point(x, 0), skia.Point(x + 80, 0)], [C("#6b1220"), C("#b0283b"), C("#6b1220")]))
            c.drawRect(skia.Rect.MakeLTRB(x, -900, x + 80, GROUND - 40), p)
        c.drawRect(skia.Rect.MakeLTRB(-600, -900, 1680, -300), P(C("#4a0c17")))
        ground_plane(c, "#a0703f", "#5a3a1c")
        # spotlight on first char
        sx = shot["chars"][0][1] * 1080 if shot.get("chars") and len(shot["chars"]) == 1 else 540
        cone = skia.Path()
        cone.moveTo(sx - 60, -400)
        cone.lineTo(sx + 60, -400)
        cone.lineTo(sx + 330, GROUND + 60)
        cone.lineTo(sx - 330, GROUND + 60)
        cone.close()
        c.drawPath(cone, P(C("#fff2c8", 55), blur=20))
        oval(c, sx, GROUND + 40, 330, 60, P(C("#fff2c8", 80), blur=20))


def draw_table(c, shot):
    for ch in shot.get("chars", []):
        if ch[3] == "sit":
            chair(c, ch[1] * 1080, ch[4])


def draw_table_front(c, shot):
    if not shot.get("table"):
        return
    rrect(c, 260, GROUND - 210, 820, GROUND - 180, 8, P(C("#8b5a33")))
    c.drawRect(skia.Rect.MakeLTRB(240, GROUND - 205, 840, GROUND - 120), P(C("#f3ede0")))
    for lx in (300, 760):
        c.drawRect(skia.Rect.MakeLTRB(lx, GROUND - 120, lx + 20, GROUND), P(C("#6b4426")))
    for px in (420, 660):
        oval(c, px, GROUND - 222, 70, 18, P(C("#ffffff")))
        oval(c, px, GROUND - 228, 40, 10, P(C("#d98b4a")))
    c.drawRect(skia.Rect.MakeLTRB(533, GROUND - 300, 547, GROUND - 210), P(C("#f5f0e0")))
    c.drawCircle(540, GROUND - 312, 9, P(C("#ffcf5a")))
    c.drawCircle(540, GROUND - 312, 70, P(C("#ffcf5a", 60), blur=35))


def weather_fx(c, weather, t, time, region=None):
    if weather == "rain":
        rnd = random.Random(21)
        p = P(C("#c8d6e8", 140), 2.2)
        x0, y0, x1, y1 = region or (-600, -600, 1680, GROUND + 700)
        for i in range(260 if not region else 60):
            sx = rnd.uniform(x0, x1)
            sp = rnd.uniform(1400, 2000)
            sy = (rnd.uniform(0, 1) * (y1 - y0) + t * sp) % (y1 - y0) + y0
            c.drawLine(sx, sy, sx - 10, sy + 44, p)
    elif weather == "snow":
        rnd = random.Random(22)
        x0, y0, x1, y1 = region or (-600, -600, 1680, GROUND + 700)
        for i in range(220 if not region else 50):
            sx = rnd.uniform(x0, x1) + math.sin(t * 1.2 + i) * 18
            sp = rnd.uniform(60, 140)
            sy = (rnd.uniform(0, 1) * (y1 - y0) + t * sp) % (y1 - y0) + y0
            c.drawCircle(sx, sy, rnd.uniform(2.5, 6), P(C("#ffffff", 220)))
        if not region:
            c.drawRect(skia.Rect.MakeLTRB(-600, GROUND - 10, 1680, GROUND + 40), P(C("#f4f7fb")))
