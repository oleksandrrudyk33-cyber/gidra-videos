"""Базова графіка й анімаційні примітиви (раніше копіювалися в кожен render.py)."""
import json, math, os
import skia

W, H = 1080, 1920
FONT_DIR = "/usr/share/fonts/opentype/inter"
FONT_BLACK = skia.Typeface.MakeFromFile(f"{FONT_DIR}/Inter-Black.otf")
FONT_XB = skia.Typeface.MakeFromFile(f"{FONT_DIR}/Inter-ExtraBold.otf")
FONT_SB = skia.Typeface.MakeFromFile(f"{FONT_DIR}/Inter-SemiBold.otf")
INK = (42, 36, 51)
SKIN = "#f3c29d"


def load_timeline(path="timeline.json"):
    return json.load(open(path)) if os.path.exists(path) else None


def hexrgb(c):
    if isinstance(c, str):
        c = c.lstrip("#")
        return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    return c


def col(c, a=255):
    c = hexrgb(c)
    return skia.Color(int(c[0]), int(c[1]), int(c[2]), int(max(0, min(255, a))))


def mix(c1, c2, k):
    c1 = hexrgb(c1); c2 = hexrgb(c2)
    return tuple(c1[i] + (c2[i] - c1[i]) * k for i in range(3))


def P(c, a=255, stroke=0, cap=True):
    p = skia.Paint(AntiAlias=True, Color=col(c, a))
    if stroke:
        p.setStyle(skia.Paint.kStroke_Style)
        p.setStrokeWidth(stroke)
        if cap:
            p.setStrokeCap(skia.Paint.kRound_Cap)
            p.setStrokeJoin(skia.Paint.kRound_Join)
    return p


def fo(cv, path, c, ow=6, a=255):
    """fill + outline"""
    cv.drawPath(path, P(c, a))
    if ow:
        cv.drawPath(path, P(INK, a, ow))


def oval(cx, cy, rx, ry):
    p = skia.Path()
    p.addOval(skia.Rect.MakeLTRB(cx - rx, cy - ry, cx + rx, cy + ry))
    return p


def rrect(x, y, w, h, r):
    p = skia.Path()
    p.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), r, r))
    return p


def poly(pts, close=True):
    p = skia.Path()
    p.moveTo(*pts[0])
    for q in pts[1:]:
        p.lineTo(*q)
    if close:
        p.close()
    return p


def limb(cv, pts, c, w, ow=6):
    p = poly(pts, close=False)
    cv.drawPath(p, P(INK, 255, w + 2 * ow))
    cv.drawPath(p, P(c, 255, w))


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


# ---- easing: раніше всюди був лише smoothstep, тож рухи виглядали «ватними» й однаковими
def ease_out(x):
    x = clamp(x); return 1 - (1 - x) ** 3


def ease_in(x):
    x = clamp(x); return x ** 3


def back(x, s=1.4):
    """з перельотом (follow-through): жест проскакує ціль на ~8 % і повертається"""
    x = clamp(x) - 1
    return 1 + x * x * ((s + 1) * x + s)


def anticip(x, s=1.2):
    """з замахом (anticipation): спершу трохи назад, потім до цілі"""
    x = clamp(x)
    return x * x * ((s + 1) * x - s)


EASE = dict(smooth=smooth, out=ease_out, inn=ease_in, back=back, anticip=anticip, linear=clamp)


def ramp(t, t0, t1, ease=smooth):
    return ease((t - t0) / (t1 - t0)) if t1 > t0 else float(t >= t0)


def lerp(a, b, k):
    if isinstance(a, (tuple, list)):
        return tuple(lerp(x, y, k) for x, y in zip(a, b))
    return a + (b - a) * k


class Track:
    """Ключі [(t, value[, tr[, ease]])]: перехід тривалістю tr ЗАКІНЧУЄТЬСЯ в момент t.
    Сумісний зі старим Track; нове — ease на ключ або за замовчуванням ("smooth", "back", "out", "anticip")."""

    def __init__(self, keys, tr=0.35, ease="smooth"):
        self.keys = sorted(keys, key=lambda k: k[0])
        self.tr = tr
        self.ease = ease

    def __call__(self, t):
        v = self.keys[0][1]
        for i in range(1, len(self.keys)):
            k = self.keys[i]
            tk, vk = k[0], k[1]
            tr = k[2] if len(k) > 2 and k[2] is not None else self.tr
            e = EASE[k[3] if len(k) > 3 else self.ease]
            if t >= tk:
                v = vk
            elif t > tk - tr:
                v = lerp(v, vk, e((t - (tk - tr)) / tr))
                break
            else:
                break
        return v

    def speed(self, t, dt=0.04):
        a, b = self(t - dt), self(t + dt)
        if isinstance(a, tuple):
            return math.hypot(*(y - x for x, y in zip(a, b))) / (2 * dt)
        return abs(b - a) / (2 * dt)


def noise1(t, seed=0.0):
    """гладкий псевдошум ~[-1, 1] (сума синусів з некратними частотами) — для «живого» руху"""
    return (math.sin(t * 1.13 + seed * 7.1) * 0.5 + math.sin(t * 2.31 + seed * 3.7) * 0.3
            + math.sin(t * 4.07 + seed * 1.9) * 0.2)


def text(cv, s, x, y, size, c, face=FONT_BLACK, align="c", outline=0, oc=INK, a=255):
    f = skia.Font(face, size)
    w = f.measureText(s)
    if align == "c":
        x -= w / 2
    elif align == "r":
        x -= w
    blob = skia.TextBlob.MakeFromString(s, f)
    if outline:
        cv.drawTextBlob(blob, x, y, P(oc, a, outline))
    cv.drawTextBlob(blob, x, y, P(c, a))
    return w


def tw(s, size, face=FONT_BLACK):
    return skia.Font(face, size).measureText(s)


def fade_in_out(t, t0, t1, d=0.25):
    return clamp(min((t - t0) / d, (t1 - t) / d))
