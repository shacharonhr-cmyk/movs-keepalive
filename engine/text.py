import skia

_TF = {}
BLACK = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
BOLD = "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf"


def _tf(path):
    if path not in _TF:
        _TF[path] = skia.Typeface.MakeFromFile(path)
    return _TF[path]


def font_black(size):
    return skia.Font(_tf(BLACK), size)


def font_bold(size):
    return skia.Font(_tf(BOLD), size)


def draw_outlined(c, txt, x, y, font, fill, stroke_col=skia.ColorBLACK, stroke=10, alpha=255):
    sp = skia.Paint(AntiAlias=True, Color=stroke_col, Style=skia.Paint.kStroke_Style, StrokeWidth=stroke, StrokeJoin=skia.Paint.kRound_Join)
    sp.setAlpha(int(max(0, min(255, alpha))))
    c.drawString(txt, x, y, font, sp)
    fp = skia.Paint(AntiAlias=True, Color=fill)
    fp.setAlpha(int(max(0, min(255, alpha))))
    c.drawString(txt, x, y, font, fp)


def wrap_words(words, font, maxw):
    lines, cur = [], []
    for w in words:
        test = " ".join([x[0] for x in cur + [w]])
        if font.measureText(test) <= maxw or not cur:
            cur.append(w)
        else:
            lines.append(cur)
            cur = [w]
    if cur:
        lines.append(cur)
    return lines
