"""Simplified country flags drawn procedurally with skia, clipped to a circle (ball)."""
import math
import skia


def C(h):
    h = h.lstrip("#")
    return skia.Color(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


# name: (label, spec)
FLAGS = {
    "FRA": ("FRANCE", ("v", ["0055A4", "FFFFFF", "EF4135"])),
    "ITA": ("ITALY", ("v", ["009246", "FFFFFF", "CE2B37"])),
    "GER": ("GERMANY", ("h", ["000000", "DD0000", "FFCE00"])),
    "IRL": ("IRELAND", ("v", ["169B62", "FFFFFF", "FF883E"])),
    "BEL": ("BELGIUM", ("v", ["000000", "FDDA24", "EF3340"])),
    "NED": ("NETHERLANDS", ("h", ["AE1C28", "FFFFFF", "21468B"])),
    "POL": ("POLAND", ("h", ["FFFFFF", "DC143C"])),
    "IDN": ("INDONESIA", ("h", ["CE1126", "FFFFFF"])),
    "AUT": ("AUSTRIA", ("h", ["ED2939", "FFFFFF", "ED2939"])),
    "HUN": ("HUNGARY", ("h", ["CD2A3E", "FFFFFF", "436F4D"])),
    "NGA": ("NIGERIA", ("v", ["008751", "FFFFFF", "008751"])),
    "MEX": ("MEXICO", ("v", ["006847", "FFFFFF", "CE1126"], "dot", "8C5A2B", 0.16)),
    "ROU": ("ROMANIA", ("v", ["002B7F", "FCD116", "CE1126"])),
    "COL": ("COLOMBIA", ("h", ["FCD116", "FCD116", "003893", "CE1126"])),
    "ARG": ("ARGENTINA", ("h", ["74ACDF", "FFFFFF", "74ACDF"], "dot", "F6B40E", 0.14)),
    "JPN": ("JAPAN", ("disc", "FFFFFF", "BC002D", 0.0)),
    "BGD": ("BANGLADESH", ("disc", "006A4E", "F42A41", -0.08)),
    "SWE": ("SWEDEN", ("nordic", "006AA7", "FECC00", None)),
    "FIN": ("FINLAND", ("nordic", "FFFFFF", "002F6C", None)),
    "NOR": ("NORWAY", ("nordic", "BA0C2F", "FFFFFF", "00205B")),
    "DEN": ("DENMARK", ("nordic", "C8102E", "FFFFFF", None)),
    "SUI": ("SWITZERLAND", ("swiss", "DA291C", "FFFFFF")),
    "BRA": ("BRAZIL", ("brazil",)),
    "USA": ("USA", ("usa",)),
    "UK": ("UK", ("uk",)),
    "TUR": ("TURKEY", ("crescent", "E30A17", "FFFFFF", 0.0)),
    "PAK": ("PAKISTAN", ("pak",)),
    "IND": ("INDIA", ("h", ["FF9933", "FFFFFF", "138808"], "dot", "000080", 0.13)),
    "VNM": ("VIETNAM", ("star", "DA251D", "FFFF00")),
    "EGY": ("EGYPT", ("h", ["CE1126", "FFFFFF", "000000"])),
    "PRT": ("PORTUGAL", ("v", ["006600", "FF0000", "FF0000"], "dot", "FFCC00", 0.2)),
    "ESP": ("SPAIN", ("h", ["AA151B", "F1BF00", "F1BF00", "AA151B"])),
    "PER": ("PERU", ("v", ["D91023", "FFFFFF", "D91023"])),
    "THA": ("THAILAND", ("h", ["A51931", "F4F5F8", "2D2A4A", "2D2A4A", "F4F5F8", "A51931"])),
    "GHA": ("GHANA", ("h", ["CE1126", "FCD116", "006B3F"], "star", "000000", 0.18)),
    "PHL": ("PHILIPPINES", ("phl",)),
    "GRC": ("GREECE", ("h", ["0D5EAF", "FFFFFF"] * 4 + ["0D5EAF"])),
    "KEN": ("KENYA", ("h", ["000000", "FFFFFF", "BB0000", "BB0000", "FFFFFF", "006600"])),
    "CHL": ("CHILE", ("h", ["FFFFFF", "D52B1E"])),
}


def star_path(cx, cy, r, rot=-math.pi / 2):
    p = skia.Path()
    for i in range(10):
        rr = r if i % 2 == 0 else r * 0.4
        a = rot + i * math.pi / 5
        (p.moveTo if i == 0 else p.lineTo)(cx + rr * math.cos(a), cy + rr * math.sin(a))
    p.close()
    return p


def _paint(col):
    return skia.Paint(AntiAlias=True, Color=C(col) if isinstance(col, str) else col)


def draw_flag(c, code, x, y, r):
    """Draw flag of `code` clipped to circle center (x,y) radius r."""
    spec = FLAGS[code][1]
    c.save()
    c.clipPath(skia.Path().addCircle(x, y, r), doAntiAlias=True)
    L, T, S = x - r, y - r, 2 * r
    k = spec[0]
    if k in ("v", "h"):
        cols = spec[1]
        n = len(cols)
        for i, col in enumerate(cols):
            if k == "v":
                c.drawRect(skia.Rect.MakeXYWH(L + S * i / n, T, S / n + 1, S), _paint(col))
            else:
                c.drawRect(skia.Rect.MakeXYWH(L, T + S * i / n, S, S / n + 1), _paint(col))
        if len(spec) > 2:
            kind, col, sz = spec[2], spec[3], spec[4]
            if kind == "dot":
                c.drawCircle(x, y, r * sz * 2, _paint(col))
            elif kind == "star":
                c.drawPath(star_path(x, y, r * sz * 2.4), _paint(col))
            elif kind == "leaf":
                c.drawPath(star_path(x, y, r * 0.42), _paint(col))
    elif k == "disc":
        c.drawRect(skia.Rect.MakeXYWH(L, T, S, S), _paint(spec[1]))
        c.drawCircle(x + spec[3] * r, y, r * 0.55, _paint(spec[2]))
    elif k == "nordic":
        c.drawRect(skia.Rect.MakeXYWH(L, T, S, S), _paint(spec[1]))
        cx = x - r * 0.28
        w = r * 0.42
        c.drawRect(skia.Rect.MakeXYWH(cx - w / 2, T, w, S), _paint(spec[2]))
        c.drawRect(skia.Rect.MakeXYWH(L, y - w / 2, S, w), _paint(spec[2]))
        if spec[3]:
            w2 = w * 0.5
            c.drawRect(skia.Rect.MakeXYWH(cx - w2 / 2, T, w2, S), _paint(spec[3]))
            c.drawRect(skia.Rect.MakeXYWH(L, y - w2 / 2, S, w2), _paint(spec[3]))
    elif k == "swiss":
        c.drawRect(skia.Rect.MakeXYWH(L, T, S, S), _paint(spec[1]))
        a, b = r * 0.62, r * 0.2
        c.drawRect(skia.Rect.MakeLTRB(x - b, y - a, x + b, y + a), _paint(spec[2]))
        c.drawRect(skia.Rect.MakeLTRB(x - a, y - b, x + a, y + b), _paint(spec[2]))
    elif k == "brazil":
        c.drawRect(skia.Rect.MakeXYWH(L, T, S, S), _paint("009C3B"))
        p = skia.Path()
        p.moveTo(x, y - r * 0.78); p.lineTo(x + r * 0.95, y); p.lineTo(x, y + r * 0.78); p.lineTo(x - r * 0.95, y); p.close()
        c.drawPath(p, _paint("FFDF00"))
        c.drawCircle(x, y, r * 0.42, _paint("002776"))
    elif k == "usa":
        for i in range(13):
            c.drawRect(skia.Rect.MakeXYWH(L, T + S * i / 13, S, S / 13 + 1), _paint("B22234" if i % 2 == 0 else "FFFFFF"))
        c.drawRect(skia.Rect.MakeXYWH(L, T, S * 0.5, S * 7 / 13), _paint("3C3B6E"))
        for i in range(3):
            for j in range(3):
                c.drawPath(star_path(L + S * (0.12 + 0.13 * j), T + S * (0.1 + 0.15 * i), r * 0.07), _paint("FFFFFF"))
    elif k == "uk":
        c.drawRect(skia.Rect.MakeXYWH(L, T, S, S), _paint("012169"))
        for w, col in ((r * 0.36, "FFFFFF"), (r * 0.13, "C8102E")):
            pp = skia.Paint(AntiAlias=True, Color=C(col), StrokeWidth=w, Style=skia.Paint.kStroke_Style)
            c.drawLine(L, T, L + S, T + S, pp)
            c.drawLine(L + S, T, L, T + S, pp)
        for w, col in ((r * 0.55, "FFFFFF"), (r * 0.32, "C8102E")):
            c.drawRect(skia.Rect.MakeLTRB(x - w / 2, T, x + w / 2, T + S), _paint(col))
            c.drawRect(skia.Rect.MakeLTRB(L, y - w / 2, L + S, y + w / 2), _paint(col))
    elif k == "crescent":
        c.drawRect(skia.Rect.MakeXYWH(L, T, S, S), _paint(spec[1]))
        c.drawCircle(x - r * 0.15, y, r * 0.5, _paint(spec[2]))
        c.drawCircle(x - r * 0.02, y, r * 0.4, _paint(spec[1]))
        c.drawPath(star_path(x + r * 0.45, y, r * 0.17, 0), _paint(spec[2]))
    elif k == "pak":
        c.drawRect(skia.Rect.MakeXYWH(L, T, S, S), _paint("01411C"))
        c.drawRect(skia.Rect.MakeXYWH(L, T, S * 0.25, S), _paint("FFFFFF"))
        c.drawCircle(x + r * 0.2, y, r * 0.45, _paint("FFFFFF"))
        c.drawCircle(x + r * 0.33, y - r * 0.1, r * 0.38, _paint("01411C"))
        c.drawPath(star_path(x + r * 0.5, y - r * 0.25, r * 0.13, 0), _paint("FFFFFF"))
    elif k == "phl":
        c.drawRect(skia.Rect.MakeXYWH(L, T, S, S / 2 + 1), _paint("0038A8"))
        c.drawRect(skia.Rect.MakeXYWH(L, y, S, S / 2), _paint("CE1126"))
        p = skia.Path(); p.moveTo(L, T); p.lineTo(L + S * 0.62, y); p.lineTo(L, T + S); p.close()
        c.drawPath(p, _paint("FFFFFF"))
        c.drawCircle(L + S * 0.2, y, r * 0.18, _paint("FCD116"))
    elif k == "star":
        c.drawRect(skia.Rect.MakeXYWH(L, T, S, S), _paint(spec[1]))
        c.drawPath(star_path(x, y + r * 0.05, r * 0.55), _paint(spec[2]))
    elif k == "aus":
        c.drawRect(skia.Rect.MakeXYWH(L, T, S, S), _paint("012169"))
        for (sx, sy, sr) in ((0.68, 0.3, 0.12), (0.55, 0.55, 0.1), (0.8, 0.5, 0.1), (0.68, 0.78, 0.12), (0.25, 0.72, 0.16)):
            c.drawPath(star_path(L + S * sx, T + S * sy, r * sr * 2), _paint("FFFFFF"))
    c.restore()


def label(code):
    return FLAGS[code][0]
