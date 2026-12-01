"""Саша й Настя: Оплата частинами. Недорого щомісяця. Перший епізод на спільному рушії studio/engine.
usage: python3 render.py frames START END out.mp4 | still T out.png
Квартира (вікно, полиця, крісло, дзеркало) — з епізоду «шахраї в Telegram»; нове: магазин техніки,
консультант, термінал, кур'єри з коробками, кіт у коробках, екран «Копійка Банк», «торт» на холодильнику."""
import math, random, sys
import skia
from engine.gfx import *
from engine.life import Life
from engine.puppets import human, cat
from engine.subs import Subs
from engine.camera import Camera
from engine import run, transitions

TL = load_timeline()
FPS = TL["fps"]
TOTAL = TL["total"]
LINES = TL["lines"]
LID = {l["id"]: l for l in LINES}


def S(id_):
    return LID[id_]["start"]


def E(id_):
    return LID[id_]["end"]


def wt(id_, word, k=0):
    hits = [w["t"] for w in LID[id_]["words"] if w["w"].lower().startswith(word)]
    return hits[k] if len(hits) > k else S(id_)


def inl(id_, t, pad=0.0):
    return S(id_) - pad <= t < E(id_) + pad


# ---------------------------------------------------------------- scene schedule
T_STORE = S("l02") - 0.55          # квартира -> магазин
T_HOME = S("l07") - 0.45           # магазин -> квартира (захід сонця)
T_MORN = E("l11") + 0.3            # вечір -> ранок зі сніжком (після репліки кота)
PH0, PH1 = T_MORN + 0.3, E("l12") + 0.35        # екран банку на весь кадр
TAP1 = S("l02") - 0.25
TAP2 = wt("l05", "телефон") + 0.15
CLICKS = [wt("l10", "аерогр") - 0.25, wt("l10", "крісл") - 0.25, wt("l10", "навуш") - 0.25]
CAT_MOVE = S("l11") - 0.1
EXIT0 = E("l06") + 0.05
NOTE_T = [PH0 + 0.45 + i * 0.5 for i in range(6)]
CAKE0 = S("l15") - 0.2


def scene(t):
    if t < T_STORE:
        return "A"
    if t < T_HOME:
        return "B"
    if t < T_MORN:
        return "C"
    return "D"


def tod(t):
    """0 день … 2 захід; ранкове світло зі снігом у сценах A і D"""
    sc = scene(t)
    if sc == "C":
        return clamp(0.6 + ramp(t, T_HOME, S("l11")) * 1.6, 0, 3)
    return 0.15


SKY = [("#a9c4dc", "#e9eef2"), ("#7fb8e6", "#ffd9a0"), ("#6a5aa6", "#ffa77e"), ("#3b3577", "#d0789a")]


def snowy(t):
    return scene(t) in ("A", "D")


def sky_cols(k):
    i = min(2, int(k))
    f = k - i
    return mix(SKY[i][0], SKY[i + 1][0], f), mix(SKY[i][1], SKY[i + 1][1], f)


U = dict(chair=-10, table=-10, shelf=-10, pic=-10, mirror=-10, clock=-10, curtain=-10, carpet=-10)
PREVIEW = (-9.0, -9.0)


def up(name, t):
    """0 old .. 1 new (with pop) ; hook flash shows everything new"""
    if PREVIEW[0] <= t < PREVIEW[1]:
        return 1.0
    return 1.0 if t >= U[name] else 0.0


def pop_k(name, t):
    """scale pop around upgrade moment"""
    d = t - U[name]
    if 0 <= d < 0.45:
        return 1 + 0.18 * math.sin(d / 0.45 * math.pi)
    d = t - PREVIEW[0]
    if 0 <= d < 0.45:
        return 1 + 0.12 * math.sin(d / 0.45 * math.pi)
    return 1.0


def sparkle(cv, x, y, t, t0, r=120):
    d = t - t0
    if not (0 <= d < 0.6):
        return
    k = d / 0.6
    for i in range(10):
        a = i / 10 * math.tau + 0.3
        rr = r * (0.4 + 0.9 * k)
        px, py = x + math.cos(a) * rr, y + math.sin(a) * rr
        s = 16 * (1 - k) + 4
        star = poly([(px, py - s * 1.8), (px + s * 0.45, py - s * 0.45), (px + s * 1.8, py), (px + s * 0.45, py + s * 0.45),
                     (px, py + s * 1.8), (px - s * 0.45, py + s * 0.45), (px - s * 1.8, py), (px - s * 0.45, py - s * 0.45)])
        cv.drawPath(star, P("#fff2a8", int(255 * (1 - k))))


# ---------------------------------------------------------------- background (room)
rng = random.Random(11)
PEOPLE = [(rng.uniform(0, 1), rng.choice([1, -1]), rng.choice(["#5b4b8a", "#3d5a80", "#7a3b4f", "#2f6b5a", "#8a5a2b"]),
           rng.uniform(30, 55), rng.random() < 0.7) for _ in range(7)]
BIRDS = [(rng.uniform(0, 1), rng.uniform(380, 520), rng.uniform(60, 110)) for _ in range(4)]
SNOW = [(rng.uniform(360, 720), rng.uniform(0, 1), rng.uniform(2, 5), rng.uniform(30, 60)) for _ in range(40)]
WX0, WY0, WX1, WY1 = 360, 300, 720, 830   # window
FLOOR = 1260


def outside(cv, t):
    k = tod(t)
    top, bot = sky_cols(k)
    cv.drawRect(skia.Rect.MakeLTRB(WX0, WY0, WX1, WY1), skia.Paint(Shader=skia.GradientShader.MakeLinear(
        [(0, WY0), (0, WY1)], [col(top), col(bot)])))
    sx, sy = 640 - k * 40, 380 + k * 70
    sun = mix("#fff3c4", "#ff9e6e", clamp(k / 2.5))
    cv.drawCircle(sx, sy, 110, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial((sx, sy), 110, [col(sun, 150), col(sun, 0)])))
    cv.drawCircle(sx, sy, 36, P(sun))
    bc = mix("#b7aecb", "#7a6a9a", clamp(k / 2.5))
    # buildings across the street
    for bx, bw, bh, c2 in ((340, 120, 330, "#c79a8a"), (470, 150, 260, "#b7aecb"), (630, 130, 360, "#a6b8c8")):
        y0 = 760 - bh
        fo(cv, rrect(bx, y0, bw, bh + 40, 4), mix(c2, "#6a5a8a", clamp(k / 2.5)), 5)
        for r in range(int(bh // 60)):
            for c in range(int(bw // 45)):
                lit = clamp(k - 1.0) * (1 if (r * 3 + c + int(bx)) % 3 else 0)
                cv.drawRect(skia.Rect.MakeXYWH(bx + 14 + c * 45, y0 + 20 + r * 60, 24, 32),
                            P(mix("#5f6f9a", "#ffd56b", lit)))
        # chimney + smoke
        cx_ = bx + bw - 30
        fo(cv, rrect(cx_, y0 - 40, 20, 44, 3), "#8f86ad", 4)
        for i in range(5):
            ph = (t * 0.3 + i / 5 + bx * 0.001) % 1
            cv.drawCircle(cx_ + 10 + ph * 50 + math.sin(ph * 6 + i) * 8, y0 - 46 - ph * 200, 10 + ph * 26,
                          P("#ece8f2", int(140 * (1 - ph))))
    # shop with sale sign
    fo(cv, rrect(450, 690, 200, 90, 4), "#3e3552", 5)
    blinkon = (t * 2.2) % 1 < 0.7
    cv.drawRect(skia.Rect.MakeXYWH(460, 640, 180, 46), P("#e8453c"))
    cv.drawRect(skia.Rect.MakeXYWH(460, 640, 180, 46), P(INK, 255, 4))
    text(cv, "КАВА", 550, 678, 36, "#ffd23f" if blinkon else "#ffffff")
    cv.drawRect(skia.Rect.MakeXYWH(470, 705, 180, 70), P("#ffd977", 200))
    # sidewalk + passers-by with bags
    cv.drawRect(skia.Rect.MakeLTRB(WX0, 770, WX1, WY1), P(mix("#9a93ae", "#5f5478", clamp(k / 2.5))))
    for ph, d, c, sp, bag in PEOPLE:
        x = WX0 - 60 + ((ph * 480 + d * t * sp) % 480)
        bob = abs(math.sin(t * 6 + ph * 9)) * 4
        fo(cv, poly([(x - 16, 830), (x, 768 - bob), (x + 16, 830)]), c, 4)
        fo(cv, oval(x, 760 - bob, 11, 12), "#f0c29e", 3)
        if bag:
            fo(cv, rrect(x + 10 * d, 790 - bob, 22, 24, 3), "#e8453c", 3)
            fo(cv, rrect(x - 30 * d, 794 - bob, 18, 20, 3), "#ffd23f", 3)
    # birds
    for ph, y, sp in BIRDS:
        x = WX0 - 40 + ((ph * 500 + t * sp) % 500)
        f = math.sin(t * 10 + ph * 7) * 10
        p = skia.Path(); p.moveTo(x - 16, y - f); p.quadTo(x - 8, y - 8, x, y); p.quadTo(x + 8, y - 8, x + 16, y - f)
        cv.drawPath(p, P(INK, 255, 4))
    # light snow on day 3
    if snowy(t):
        for x, ph, r, sp in SNOW:
            y = WY0 + ((ph * 530 + t * sp) % 530)
            cv.drawCircle(x + math.sin(t + ph * 9) * 8, y, r, P("#ffffff", 220))


def frame_pic(cv, t):
    """left wall: old print -> gilded storm painting"""
    u = up("pic", t); k = pop_k("pic", t)
    cx, cy = 150, 520
    cv.save(); cv.translate(cx, cy); cv.scale(k, k)
    if u < 0.5:
        fo(cv, rrect(-90, -110, 180, 210, 4), "#e9e1cf", 5)
        cv.drawRect(skia.Rect.MakeLTRB(-70, -90, 70, 80), P("#cfc6b2"))
        for i in range(5):  # faded engraving
            cv.drawLine(-60, -70 + i * 30, 60, -60 + i * 30, P("#a49a86", 255, 3))
        cv.drawLine(-90, -110, -60, -80, P("#b5a98f", 255, 3))
    else:
        fo(cv, rrect(-120, -130, 240, 250, 10), "#d9a53a", 7)
        cv.drawRect(skia.Rect.MakeLTRB(-96, -106, 96, 96), P("#2f3f6a"))
        w = math.sin(t * 3) * 8
        sea = skia.Path(); sea.moveTo(-96, 30)
        for i in range(5):
            sea.quadTo(-80 + i * 40, 0 + w * (1 if i % 2 else -1), -56 + i * 40, 30)
        sea.lineTo(96, 96); sea.lineTo(-96, 96); sea.close()
        cv.drawPath(sea, P("#3f78a8"))
        fo(cv, poly([(-10, 10), (30, 10), (22, 30), (-4, 30)]), "#7a4a2a", 3)
        cv.drawLine(10, 10, 10, -40, P(INK, 255, 4))
        cv.drawPath(poly([(12, -40), (40, -6), (12, -6)]), P("#ffffff"))
        cv.drawLine(-60, -90, -40, -30, P("#fff6c0", 220, 4)); cv.drawLine(-40, -30, -55, -20, P("#fff6c0", 220, 4))
        for gx in (-120, 120):
            cv.drawCircle(gx, -130, 12, P("#ffd23f")); cv.drawCircle(gx, 120, 12, P("#ffd23f"))
    cv.restore()
    sparkle(cv, cx, cy, t, U["pic"], 150)


def table_(cv, t):
    u = up("table", t); k = pop_k("table", t)
    cx, base = 140, FLOOR + 40
    cv.save(); cv.translate(cx, base); cv.scale(k, k)
    if u < 0.5:
        fo(cv, rrect(-120, -170, 240, 24, 4), "#b08a5a", 5)
        for lx in (-100, 92):
            fo(cv, rrect(lx, -150, 14, 150, 3), "#9a7448", 4)
        fo(cv, rrect(-60, -200, 70, 30, 3), "#efe7d4", 4)   # papers pile
        cv.drawLine(-50, -190, 0, -190, P("#a49a86", 255, 3))
    else:
        fo(cv, rrect(-140, -190, 280, 30, 8), "#7a3b22", 6)
        fo(cv, rrect(-130, -162, 260, 92, 6), "#8f4a2a", 5)
        for dx in (-70, 70):
            fo(cv, rrect(dx - 46, -150, 92, 66, 5), "#a85a34", 4)
            cv.drawCircle(dx, -117, 7, P("#ffd23f"))
        for lx in (-124, 110):
            fo(cv, rrect(lx, -72, 16, 72, 4), "#5a2a18", 4)
        fo(cv, rrect(40, -236, 26, 46, 4), "#ffd23f", 4)  # inkwell
        cv.drawLine(54, -236, 80, -290, P("#ffffff", 255, 5))
    cv.restore()
    sparkle(cv, cx, base - 120, t, U["table"], 160)


def shelf_(cv, t):
    u = up("shelf", t); k = pop_k("shelf", t)
    cx = 960
    if u < 0.5:
        cv.save(); cv.translate(cx, 600); cv.scale(k, k)
        sag = skia.Path(); sag.moveTo(-110, 0); sag.quadTo(0, 26, 110, 0); sag.lineTo(110, 14); sag.quadTo(0, 40, -110, 14); sag.close()
        fo(cv, sag, "#c9a77a", 5)
        for i, c in enumerate(("#6a8caf", "#c0504d", "#7a9a5a", "#d8a040")):
            x = -84 + i * 46
            cv.save(); cv.translate(x, 6 + (10 if 0 < i < 3 else 4)); cv.rotate(-8 + i * 5)
            fo(cv, rrect(-15, -110, 30, 110, 3), c, 4)
            cv.restore()
        cv.restore()
    else:
        cv.save(); cv.translate(cx, FLOOR + 30); cv.scale(k, k)
        fo(cv, rrect(-130, -860, 260, 860, 10), "#6a3a20", 6)
        fo(cv, poly([(-150, -860), (0, -910), (150, -860)]), "#5a2a18", 5)
        for r in range(4):
            y = -820 + r * 190
            cv.drawRect(skia.Rect.MakeLTRB(-110, y, 110, y + 160), P("#3e2214"))
            for i in range(6):
                c = ("#6a8caf", "#c0504d", "#7a9a5a", "#d8a040", "#8a6ab0", "#c08a5a")[(i + r) % 6]
                fo(cv, rrect(-104 + i * 35, y + 30 + (i % 2) * 10, 30, 130 - (i % 2) * 10, 3), c, 3)
                cv.drawLine(-96 + i * 35, y + 60, -80 + i * 35, y + 60, P("#ffd23f", 255, 3))
        cv.drawPath(oval(0, -880, 40, 14), P("#ffd23f"))
        cv.restore()
    sparkle(cv, cx, 700, t, U["shelf"], 200)


def mirror_clock(cv, t):
    if up("mirror", t) > 0.5:
        k = pop_k("mirror", t)
        cv.save(); cv.translate(790, 560); cv.scale(k, k)
        fo(cv, oval(0, 0, 50, 110), "#d9a53a", 7)
        cv.drawPath(oval(0, 0, 38, 96), skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear(
            [(-38, -96), (38, 96)], [col("#dff3ff"), col("#9fc3dd")])))
        cv.drawLine(-16, -50, 10, -80, P("#ffffff", 230, 6))
        cv.restore()
        sparkle(cv, 790, 560, t, U["mirror"], 120)
    else:  # old calendar
        fo(cv, rrect(750, 480, 80, 110, 3), "#efe7d4", 4)
        cv.drawRect(skia.Rect.MakeXYWH(750, 480, 80, 26), P("#c0504d"))
        text(cv, "24", 790, 570, 40, "#5a3a20")
    if up("clock", t) > 0.5:
        k = pop_k("clock", t)
        cv.save(); cv.translate(540, 200); cv.scale(k, k)
        fo(cv, oval(0, 0, 76, 76), "#d9a53a", 7)
        fo(cv, oval(0, 0, 60, 60), "#fff8e8", 4)
        for i in range(12):
            a = i / 12 * math.tau
            cv.drawCircle(math.cos(a) * 48, math.sin(a) * 48, 4, P(INK))
        a1 = t * 0.5; a2 = t * 6
        cv.drawLine(0, 0, math.sin(a1) * 30, -math.cos(a1) * 30, P(INK, 255, 7))
        cv.drawLine(0, 0, math.sin(a2) * 46, -math.cos(a2) * 46, P("#c0504d", 255, 4))
        sw = math.sin(t * 3) * 0.4
        cv.drawLine(0, 76, math.sin(sw) * 70, 76 + math.cos(sw) * 70, P(INK, 255, 4))
        cv.drawCircle(math.sin(sw) * 70, 76 + math.cos(sw) * 70, 14, P("#ffd23f"))
        cv.restore()
        sparkle(cv, 540, 200, t, U["clock"], 120)


def chair_(cv, t):
    u = up("chair", t); k = pop_k("chair", t)
    cx, base = 930, FLOOR + 140
    cv.save(); cv.translate(cx, base); cv.scale(k, k)
    if u < 0.5:  # shabby straw chair
        for lx in (-70, 60):
            fo(cv, rrect(lx, -360, 14, 360, 4), "#b08a5a", 4)
        fo(cv, rrect(-80, -190, 160, 26, 4), "#e0c07a", 5)
        for i in range(8):
            cv.drawLine(-74 + i * 20, -188, -66 + i * 20, -168, P("#b8963e", 255, 3))
        for y in (-340, -290, -240):
            fo(cv, rrect(-70, y, 144, 12, 3), "#b08a5a", 3)
        cv.drawLine(-30, -170, -40, -140, P("#e0c07a", 255, 3)); cv.drawLine(20, -168, 26, -136, P("#e0c07a", 255, 3))
    else:  # leather armchair
        fo(cv, rrect(-120, -380, 240, 260, 60), "#7a2a22", 6)
        for i in range(3):
            for j in range(2):
                cv.drawCircle(-60 + i * 60, -320 + j * 80, 7, P("#5a1a14"))
        fo(cv, rrect(-130, -170, 260, 110, 30), "#8f3428", 6)
        fo(cv, rrect(-160, -260, 60, 200, 30), "#7a2a22", 6)
        fo(cv, rrect(100, -260, 60, 200, 30), "#7a2a22", 6)
        for lx in (-130, 116):
            fo(cv, rrect(lx, -64, 16, 64, 5), "#3e2214", 4)
        cv.drawLine(-90, -350, -50, -365, P("#ffffff", 120, 6))
    cv.restore()
    sparkle(cv, cx, base - 200, t, U["chair"], 200)


def draw_background(cv, t, cam):
    k = tod(t)
    # wallpaper
    wall = mix("#e8cfa0", "#b98a7a", clamp(k / 2.5))
    cv.drawRect(skia.Rect.MakeLTRB(0, 0, W, FLOOR), P(wall))
    stripe = mix("#dcbf8c", "#a8786e", clamp(k / 2.5))
    for x in range(0, W, 90):
        cv.drawRect(skia.Rect.MakeXYWH(x + 30, 0, 26, FLOOR), P(stripe))
        for y in range(40, FLOOR, 120):
            cv.drawCircle(x + 43, y + (x // 90 % 2) * 60, 7, P(mix(stripe, "#c06a50", 0.3)))
    # baseboard
    fo(cv, rrect(-10, FLOOR - 30, W + 20, 40, 0), "#8a5a3a", 5)
    # floor planks
    fl = mix("#b27a4a", "#7a4f4a", clamp(k / 2.5))
    cv.drawRect(skia.Rect.MakeLTRB(0, FLOOR + 10, W, H), P(fl))
    for i in range(-6, 14):
        x0 = 540 + i * 90
        cv.drawLine(540 + (x0 - 540) * 0.55, FLOOR + 10, 540 + (x0 - 540) * 1.6, H, P(mix(fl, "#3e2214", 0.3), 255, 4))
    for y in (1420, 1620, 1850):
        cv.drawLine(0, y, W, y, P(mix(fl, "#3e2214", 0.2), 255, 3))
    # window frame + outside
    cv.save()
    cv.clipRect(skia.Rect.MakeLTRB(WX0, WY0, WX1, WY1))
    outside(cv, t)
    cv.restore()
    fo(cv, rrect(WX0 - 18, WY0 - 18, WX1 - WX0 + 36, WY1 - WY0 + 36, 6), "#ffffff", 6, a=0)
    cv.drawRect(skia.Rect.MakeLTRB(WX0, WY0, WX1, WY1), P("#f4efe6", 255, 22))
    cv.drawLine((WX0 + WX1) / 2, WY0, (WX0 + WX1) / 2, WY1, P("#f4efe6", 255, 16))
    cv.drawLine(WX0, 520, WX1, 520, P("#f4efe6", 255, 16))
    cv.drawRect(skia.Rect.MakeLTRB(WX0 - 11, WY0 - 11, WX1 + 11, WY1 + 11), P(INK, 255, 5))
    fo(cv, rrect(WX0 - 40, WY1 + 6, WX1 - WX0 + 80, 28, 6), "#f4efe6", 5)
    # sun patch on the floor
    sp = poly([(WX0 + 40, FLOOR + 30), (WX1 + 20, FLOOR + 30), (WX1 + 260, FLOOR + 380), (WX0 + 120, FLOOR + 380)])
    cv.drawPath(sp, P(mix("#fff0b0", "#ff9e6e", clamp(k / 2.5)), int(70 - 20 * clamp(k - 1.5))))
    # curtains
    newc = up("curtain", t) > 0.5
    cc, cc2 = ("#8a1f3a", "#6a1430") if newc else ("#d8cdb0", "#c2b694")
    for sgn, x in ((-1, WX0 - 30), (1, WX1 + 30)):
        sw = math.sin(t * 1.3 + sgn) * 6
        p = skia.Path(); p.moveTo(x - 60 * sgn * -1 * 0, WY0 - 60)
        p.lineTo(x + sgn * 70, WY0 - 60); p.quadTo(x + sgn * 80 + sw, 600, x + sgn * 90 + sw, WY1 + 70)
        p.lineTo(x - sgn * 40 + sw, WY1 + 70); p.quadTo(x - sgn * 10, 600, x - sgn * 50, WY0 - 60); p.close()
        fo(cv, p, cc, 5)
        for j in range(3):
            cv.drawLine(x - sgn * 20 + j * sgn * 30, WY0 - 40, x - sgn * 10 + j * sgn * 34 + sw, WY1 + 50, P(cc2, 255, 6))
    fo(cv, rrect(WX0 - 120, WY0 - 80, WX1 - WX0 + 240, 22, 10), "#8a5a3a", 4)
    if newc:
        sparkle(cv, WX0 - 30, 600, t, U["curtain"], 120); sparkle(cv, WX1 + 30, 600, t, U["curtain"], 120)
    frame_pic(cv, t)
    mirror_clock(cv, t)
    shelf_(cv, t)
    fridge_(cv, t)
    # plant by the window (life)
    fo(cv, rrect(WX1 - 40, WY1 - 50, 50, 46, 6), "#c0704a", 4)
    for i, a in enumerate((-30, 0, 30)):
        sw = math.sin(t * 1.2 + i) * 4
        cv.drawPath(oval(WX1 - 15 + a * 0.6 + sw, WY1 - 80, 12, 30), P("#5fa35a"))
    # carpet (new, centre) appears on day 3
    if up("carpet", t) > 0.5:
        kk = pop_k("carpet", t)
        cv.save(); cv.translate(500, 1610); cv.scale(kk, kk)
        fo(cv, oval(0, 0, 380, 120), "#9a2a3a", 6)
        cv.drawPath(oval(0, 0, 320, 92), P("#d9a53a", 255, 8))
        cv.drawPath(oval(0, 0, 200, 54), P("#2f4f7a", 255, 10))
        cv.restore()
    chair_(cv, t)
    # the old rug (survivor) under the cat
    fo(cv, oval(880, 1690, 210, 64), "#7a8a6a", 6)
    cv.drawPath(oval(880, 1690, 168, 46), P("#5f6f52", 255, 6))
    for i in range(-9, 10):
        cv.drawLine(880 + i * 20, 1752, 880 + i * 20 + 4, 1772, P("#7a8a6a", 255, 4))


def draw_foreground(cv, t):
    pass



# ---------------------------------------------------------------- fridge with the «cake» of payments
PAY = [("ТВ", 2500, "#e8453c"), ("ТЕЛЕФОН", 1200, "#3f80e8"), ("АЕРОГРИЛЬ", 900, "#ffb020"),
       ("КРІСЛО", 1400, "#3fbf8a"), ("НАВУШНИКИ", 600, "#9a5ad0")]
SALARY = 5200
FX, FTOP = 150, 760


def fridge_(cv, t):
    fo(cv, rrect(FX - 120, FTOP, 240, FLOOR + 40 - FTOP, 22), "#eef3f7", 6)
    cv.drawLine(FX - 120, FTOP + 170, FX + 120, FTOP + 170, P(INK, 255, 5))
    fo(cv, rrect(FX + 86, FTOP + 40, 14, 90, 6), "#9aa3b2", 3)
    fo(cv, rrect(FX + 86, FTOP + 200, 14, 120, 6), "#9aa3b2", 3)
    # magnets
    for i, (mx, my, c) in enumerate(((FX - 70, FTOP + 50, "#e8453c"), (FX - 20, FTOP + 90, "#ffd23f"), (FX + 40, FTOP + 60, "#3f80e8"))):
        cv.drawCircle(mx, my, 13, P(c)); cv.drawCircle(mx, my, 13, P(INK, 255, 3))
    if t < CAKE0:
        return
    cx, cy, r = FX - 8, FTOP + 360, 92
    tot = sum(p[1] for p in PAY)
    a0 = -90
    for i, (nm, v, c) in enumerate(PAY):
        k = ramp(t, CAKE0 + i * 0.42, CAKE0 + i * 0.42 + 0.35)
        if k <= 0:
            break
        sw = 360 * v / tot
        p = skia.Path(); p.moveTo(cx, cy); p.arcTo(skia.Rect.MakeXYWH(cx - r, cy - r, 2 * r, 2 * r), a0, sw * k, False); p.close()
        cv.drawPath(p, P(c, 230)); cv.drawPath(p, P(INK, 255, 4))
        am = math.radians(a0 + sw / 2)
        if k > 0.9:
            text(cv, nm, cx + math.cos(am) * (r + 4) * 0.62, cy + math.sin(am) * r * 0.62 + 6, 15, "#ffffff", FONT_XB, outline=4)
        a0 += sw
    a = ramp(t, CAKE0 + 2.3, CAKE0 + 2.6)
    if a > 0:
        text(cv, "6 600 ₴/міс", cx, cy - r - 14, 30, "#c0303a", FONT_BLACK, a=int(255 * a))
    k = ramp(t, S("l16"), S("l16") + 0.35, back)
    if k > 0:
        rs = r * math.sqrt(SALARY / tot) * 0.55 * k + 0.1
        cv.drawCircle(cx, cy + r + 90, rs, P("#ffffff")); cv.drawCircle(cx, cy + r + 90, rs, P("#2f8a4a", 255, 5))
        text(cv, "ЗАРПЛАТА", cx, cy + r + 84, 16, "#2f8a4a", FONT_XB, a=int(255 * clamp(k)))
        text(cv, "САШІ", cx, cy + r + 102, 16, "#2f8a4a", FONT_XB, a=int(255 * clamp(k)))


# ---------------------------------------------------------------- boxes
def box(cv, x, base, w, h, label, c="#c9925a", open_=True, inside=None):
    """коробка з відкритими клапанами; inside(cv) малює те, що всередині (кіт), між задньою і передньою стінкою"""
    top = base - h
    if open_:
        fo(cv, poly([(x - w / 2, top), (x - w / 2 - 34, top - 46), (x - w / 2 + 40, top - 40), (x - w / 2 + 50, top)]), mix(c, "#000000", 0.08), 4)
        fo(cv, poly([(x + w / 2, top), (x + w / 2 + 34, top - 46), (x + w / 2 - 40, top - 40), (x + w / 2 - 50, top)]), mix(c, "#000000", 0.08), 4)
        cv.drawPath(oval(x, top + 4, w / 2 - 4, 16), P(mix(c, "#000000", 0.45)))
    if inside:
        inside(cv)
    fo(cv, rrect(x - w / 2, top, w, h, 6), c, 6)
    cv.drawLine(x - w / 2 + 10, top + 26, x + w / 2 - 10, top + 26, P(mix(c, "#000000", 0.2), 255, 4))
    fo(cv, rrect(x - w * 0.32, top + h * 0.42, w * 0.64, min(52, h * 0.34), 8), "#ffffff", 3)
    sz = 26
    while tw(label, sz, FONT_XB) > w * 0.58 and sz > 12:
        sz -= 2
    text(cv, label, x, top + h * 0.42 + min(52, h * 0.34) / 2 + sz * 0.36, sz, "#25213a", FONT_XB)


# box: name -> (x, base, w, h, label, appears)
BOXES = {
    "tv": (880, 1760, 300, 170, "ТЕЛЕВІЗОР", -99),
    "phone": (470, 1800, 130, 74, "ТЕЛЕФОН", -99),
    "grill": (770, 1560, 150, 140, "АЕРОГРИЛЬ", CLICKS[0] + 0.55),
    "chair": (990, 1600, 190, 240, "КРІСЛО", CLICKS[1] + 0.55),
    "phones": (640, 1830, 116, 70, "НАВУШНИКИ", CLICKS[2] + 0.55),
}


def box_on(name, t):
    if scene(t) == "B":
        return False
    if scene(t) in ("A", "D"):
        return True
    return t >= BOXES[name][5]


def box_pop(name, t):
    d = t - BOXES[name][5]
    return 1 + 0.16 * math.sin(clamp(d / 0.35) * math.pi) if 0 <= d < 0.35 else 1.0


def cat_box(t):
    return "chair" if (scene(t) == "D" or (scene(t) == "C" and t >= CAT_MOVE + 0.5)) else "tv"


def draw_boxes(cv, t, cat_fn):
    for name in ("chair", "grill", "tv", "phone", "phones"):
        if not box_on(name, t):
            continue
        x, base, w, h, label, _ = BOXES[name]
        k = box_pop(name, t)
        cv.save(); cv.translate(x, base); cv.scale(k, k); cv.translate(-x, -base)
        inside = (lambda c: cat_fn(c)) if (cat_box(t) == name and not (CAT_MOVE <= t < CAT_MOVE + 0.5)) else None
        box(cv, x, base, w, h, label, inside=inside)
        cv.restore()


# ---------------------------------------------------------------- store
rng2 = random.Random(5)
SHOPPERS = [(rng2.uniform(0, 1), rng2.choice([1, -1]), rng2.choice(["#5b4b8a", "#3d5a80", "#7a3b4f", "#2f6b5a"]),
             rng2.uniform(60, 110), rng2.random() < 0.6) for _ in range(5)]


def tv_screen(cv, x, y, w, h, t):
    cv.save(); cv.clipRect(skia.Rect.MakeXYWH(x, y, w, h))
    cv.drawRect(skia.Rect.MakeXYWH(x, y, w, h), skia.Paint(Shader=skia.GradientShader.MakeLinear(
        [(x, y), (x, y + h)], [col("#6fd0ff"), col("#c8f0ff")])))
    cv.drawRect(skia.Rect.MakeXYWH(x, y + h * 0.75, w, h * 0.25), P("#7ccf6a"))
    bx = x + w * (0.5 + 0.35 * math.sin(t * 2.2))
    by = y + h * 0.72 - abs(math.sin(t * 4.4)) * h * 0.45
    cv.drawCircle(bx, by, h * 0.11, P("#ff6a3c")); cv.drawCircle(bx, by, h * 0.11, P(INK, 255, 3))
    cv.drawCircle(x + w * 0.82, y + h * 0.2, h * 0.09, P("#ffe14a"))
    cv.restore()


def store_bg(cv, t):
    cv.drawRect(skia.Rect.MakeLTRB(0, 0, W, FLOOR), P("#eef1f6"))
    for x in range(0, W, 180):
        cv.drawRect(skia.Rect.MakeXYWH(x, 0, 8, FLOOR), P("#dfe4ee"))
    # ceiling lights
    for x in (180, 540, 900):
        fo(cv, rrect(x - 110, 20, 220, 24, 10), "#ffffff", 4)
        cv.drawRect(skia.Rect.MakeXYWH(x - 140, 44, 280, 300), skia.Paint(Shader=skia.GradientShader.MakeLinear(
            [(0, 44), (0, 344)], [col("#fffbe0", 90), col("#fffbe0", 0)])))
    # red banner
    fo(cv, rrect(150, 80, 780, 110, 18), "#e8453c", 6)
    pulse = 1 + 0.04 * math.sin(t * 5)
    cv.save(); cv.translate(540, 160); cv.scale(pulse, pulse)
    text(cv, "0 ₴ СЬОГОДНІ!", 0, 0, 74, "#ffffff", outline=10)
    cv.restore()
    # TV wall 3x3
    for r in range(3):
        for c in range(3):
            x, y = 130 + c * 285, 250 + r * 190
            fo(cv, rrect(x - 10, y - 10, 270, 168, 10), "#1e1b2e", 5)
            tv_screen(cv, x, y, 250, 148, t)
    # monthly sign on a stand
    fo(cv, rrect(330, 840, 420, 120, 16), "#ffd23f", 6)
    text(cv, "ЛИШЕ 2 500 ₴/МІС", 540, 918, 50, "#25213a")
    cv.drawLine(540, 960, 540, 1240, P("#9aa3b2", 255, 14))
    # floor tiles
    cv.drawRect(skia.Rect.MakeLTRB(0, FLOOR, W, H), P("#d9dde6"))
    for i in range(-8, 16):
        x0 = 540 + i * 110
        cv.drawLine(540 + (x0 - 540) * 0.5, FLOOR, 540 + (x0 - 540) * 1.7, H, P("#c3c9d6", 255, 4))
    for y in (1330, 1440, 1590, 1790):
        cv.drawLine(0, y, W, y, P("#c3c9d6", 255, 4))
    # checkout counter with phones (right)
    fo(cv, rrect(860, 1040, 240, 240, 10), "#3f80e8", 6)
    fo(cv, rrect(850, 1020, 260, 34, 8), "#25213a", 5)
    for i in range(3):
        fo(cv, rrect(880 + i * 70, 940, 48, 82, 8), "#22202e", 4)
        cv.drawPath(rrect(886 + i * 70, 948, 36, 64, 5), P(("#9fd3ff", "#ffd23f", "#ff9aa8")[i]))
    text(cv, "КАСА", 980, 1160, 40, "#ffffff")
    # shoppers passing behind (life)
    for ph, d, c, sp, cart in SHOPPERS:
        x = -120 + ((ph * 1320 + d * t * sp) % 1320)
        bob = abs(math.sin(t * 6 + ph * 9)) * 6
        cv.save(); cv.translate(x, 1250); cv.scale(0.55, 0.55)
        fo(cv, poly([(-50, 0), (0, -260 - bob), (50, 0)]), c, 5)
        fo(cv, oval(0, -290 - bob, 38, 42), SKIN, 4)
        if cart:
            fo(cv, rrect(60 * d - 50, -130, 100, 90, 6), "#c3c9d6", 4)
            fo(cv, rrect(60 * d - 40, -190, 80, 64, 4), "#c9925a", 4)
            cv.drawCircle(60 * d - 36, -30, 12, P(INK)); cv.drawCircle(60 * d + 36, -30, 12, P(INK))
        cv.restore()


def terminal(cv, x, y, s=1.0, a=255):
    cv.save(); cv.translate(x, y); cv.scale(s, s); cv.rotate(-8)
    fo(cv, rrect(-46, -70, 92, 140, 14), "#25213a", 5, a=a)
    cv.drawPath(rrect(-36, -58, 72, 56, 6), P("#bff0c8", a))
    for i in range(3):
        for j in range(3):
            cv.drawCircle(-22 + j * 22, 18 + i * 18, 6, P("#8f98a8", a))
    cv.restore()


def consultant(cv, x, y, t, st):
    """консультант у жилетці (без реплік): жести, усмішка, термінал у руці"""
    s = 0.9
    cv.save(); cv.translate(x, y); cv.scale(-s, s)        # дивиться ліворуч, на Сашу
    br = math.sin(t * 2.0) * 3
    for sgn in (-1, 1):
        limb(cv, [(sgn * 30, -250), (sgn * 36, -10)], "#3a3f52", 52)
        fo(cv, oval(sgn * 40 + 10, -6, 42, 18), "#25213a", 5)
    torso = rrect(-84, -470 + br, 168, 250, 40)
    fo(cv, torso, "#ffffff", 6)
    fo(cv, poly([(-84, -440 + br), (-20, -440 + br), (-10, -230), (-84, -230)]), "#2f9a5a", 5)
    fo(cv, poly([(84, -440 + br), (20, -440 + br), (10, -230), (84, -230)]), "#2f9a5a", 5)
    fo(cv, rrect(30, -400 + br, 40, 22, 4), "#ffd23f", 3)       # бейдж
    a1, a2 = st.get("arm", (60, 120))
    sx, sy = 70, -430 + br
    ex, ey = sx + 110 * math.sin(math.radians(a1)), sy + 110 * math.cos(math.radians(a1))
    hx, hy = ex + 100 * math.sin(math.radians(a2)), ey + 100 * math.cos(math.radians(a2))
    limb(cv, [(sx, sy), (ex, ey), (hx, hy)], "#ffffff", 40)
    cv.drawCircle(hx, hy, 22, P(INK)); cv.drawCircle(hx, hy, 17, P(SKIN))
    limb(cv, [(-70, -430 + br), (-80, -320), (-70, -230)], "#ffffff", 40)
    cv.drawCircle(-70, -230, 20, P(INK)); cv.drawCircle(-70, -230, 15, P(SKIN))
    hy0 = -560 + br
    fo(cv, rrect(-20, -480 + br, 40, 30, 8), SKIN, 4)
    fo(cv, oval(0, hy0, 86, 98), SKIN, 6)
    hair = skia.Path(); hair.moveTo(-86, hy0 - 10); hair.quadTo(-80, hy0 - 110, 0, hy0 - 104)
    hair.quadTo(80, hy0 - 110, 86, hy0 - 10); hair.quadTo(40, hy0 - 70, -86, hy0 - 10); hair.close()
    fo(cv, hair, "#2a2a3a", 5)
    bl = st.get("blink", 1)
    for sgn in (-1, 1):
        cv.drawPath(oval(sgn * 32, hy0 - 4, 14, 16 * bl + 0.5), P("#ffffff")); cv.drawPath(oval(sgn * 32, hy0 - 4, 14, 16 * bl + 0.5), P(INK, 255, 4))
        if bl > 0.3:
            cv.drawCircle(sgn * 32 + 4, hy0 - 2, 7, P(INK))
        cv.drawLine(sgn * 32 - 14, hy0 - 34, sgn * 32 + 14, hy0 - 38, P("#2a2a3a", 255, 7))
    sm = skia.Path(); sm.moveTo(-36, hy0 + 40); sm.quadTo(0, hy0 + 74, 36, hy0 + 40); sm.close()
    fo(cv, sm, "#ffffff", 4)
    cv.restore()
    return (x - hx * s, y + hy * s)


# ---------------------------------------------------------------- props
def phone_prop(cv, hx, hy, mode, t, glow="#9fd3ff"):
    cv.save(); cv.translate(hx, hy)
    cv.rotate(8); cv.translate(-10, -70)
    fo(cv, rrect(-34, -62, 68, 124, 14), "#22202e", 5)
    cv.drawPath(rrect(-26, -50, 52, 96, 8), P(glow))
    for i in range(3):
        cv.drawPath(rrect(-20, -40 + i * 26, 30 + (i % 2) * 10, 16, 6), P("#ffffff"))
    cv.drawCircle(-24, 40, 13, P(SKIN)); cv.drawCircle(-24, 40, 13, P(INK, 255, 4))
    cv.restore()


def courier(cv, t, t0, label, w, h):
    """кур'єр заходить справа з коробкою, ставить її і йде"""
    d = t - t0
    if not (0 <= d < 1.5):
        return
    if d < 0.35:
        x = lerp(1250, 1010, ease_out(d / 0.35))
    elif d < 0.9:
        x = 1010
    else:
        x = lerp(1010, 1300, ease_in((d - 0.9) / 0.6))
    hold = d < 0.55
    bob = abs(math.sin(d * 14)) * 8 if (d < 0.35 or d > 0.9) else 0
    cv.save(); cv.translate(x, 1500 - bob); cv.scale(0.85, 0.85)
    for sgn in (-1, 1):
        limb(cv, [(sgn * 26, -250), (sgn * 30 + math.sin(d * 14) * 20 * sgn * (bob > 0), -10)], "#2d3352", 50)
    fo(cv, rrect(-80, -480, 160, 250, 36), "#ff8a1e", 6)
    text(cv, "ДОСТАВКА", 0, -360, 22, "#ffffff", FONT_XB)
    fo(cv, oval(0, -560, 80, 90), SKIN, 6)
    fo(cv, poly([(-84, -590), (0, -660), (84, -590), (90, -570), (-90, -570)]), "#ff8a1e", 5)
    for sgn in (-1, 1):
        cv.drawCircle(sgn * 28, -566, 7, P(INK))
    sm = skia.Path(); sm.moveTo(-24, -520); sm.quadTo(0, -500, 24, -520)
    cv.drawPath(sm, P(INK, 255, 5))
    if hold:
        box(cv, -90, -260, w * 0.9, h * 0.9, label, open_=False)
        cv.drawCircle(-150, -330, 18, P(SKIN)); cv.drawCircle(-30, -330, 18, P(SKIN))
    cv.restore()


def receipt(cv, x, y, t, t0):
    """довга чек-стрічка, що випадає з пакета, як серпантин"""
    d = t - t0
    if d < 0:
        return
    n = int(min(1, d / 0.9) * 40) + 2
    p = skia.Path(); p.moveTo(x, y)
    for i in range(1, n):
        yy = y + i * 9
        xx = x + math.sin(i * 0.45 + d * 3) * 34 - i * 2.5
        p.lineTo(xx, min(yy, 1700))
    cv.drawPath(p, P(INK, 255, 22)); cv.drawPath(p, P("#ffffff", 255, 14))


# ---------------------------------------------------------------- bank app full screen
NOTES = [("Списання 2 500 ₴", "Оплата частинами: Телевізор"), ("Списання 1 200 ₴", "Оплата частинами: Телефон"),
         ("Списання 900 ₴", "Оплата частинами: Аерогриль"), ("Списання 1 400 ₴", "Оплата частинами: Крісло"),
         ("Списання 600 ₴", "Оплата частинами: Навушники"), ("Недостатньо коштів", "Наступна спроба завтра")]
BAL0 = 6600
DEBIT = [2500, 1200, 900, 1400, 600, 0]


def coin(cv, x, y, r, a=255):
    cv.drawCircle(x, y, r, P("#ffd23f", a)); cv.drawCircle(x, y, r, P(INK, a, 4))
    text(cv, "₴", x, y + r * 0.38, r * 1.1, "#8a5a00", FONT_BLACK, a=a)


def bank_screen(cv, t):
    k = ramp(t, PH0, PH0 + 0.4, ease_out) * (1 - ramp(t, PH1 - 0.35, PH1, ease_in))
    if k <= 0:
        return
    sc = lerp(0.35, 2.3, k)
    cx, cy = lerp(700, 540, k), lerp(1000, 880, k)
    shake = 0.0
    for nt in NOTE_T:
        if 0 <= t - nt < 0.25:
            shake = math.sin((t - nt) * 90) * 7 * (1 - (t - nt) / 0.25)
    a = int(255 * clamp(k * 1.6))
    cv.drawRect(skia.Rect.MakeWH(W, H), P("#120f1f", int(150 * k)))
    cv.save(); cv.translate(cx + shake, cy); cv.scale(sc, sc)
    cv.drawPath(rrect(-222, -330, 444, 660, 58), P("#1e1b2e", a)); cv.drawPath(rrect(-222, -330, 444, 660, 58), P(INK, a, 6))
    cv.drawPath(rrect(-200, -306, 400, 612, 40), P("#fffaf0", a))
    cv.save(); cv.clipRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-200, -306, 400, 612), 40, 40))
    cv.drawRect(skia.Rect.MakeXYWH(-200, -306, 400, 150), P("#ffcf3f", a))
    coin(cv, -150, -256, 24, a)
    text(cv, "Копійка Банк", -112, -246, 28, "#25213a", FONT_XB, align="l", a=a)
    spent = sum(DEBIT[i] for i, nt in enumerate(NOTE_T) if t >= nt)
    bal = BAL0 - spent
    red = clamp(1 - bal / BAL0)
    text(cv, "Баланс", -170, -196, 20, "#5a4a20", FONT_SB, align="l", a=a)
    bs = f"{bal:,} ₴".replace(",", " ")
    text(cv, bs, -170, -166, 34, mix("#25213a", "#d0303a", red), FONT_BLACK, align="l", a=a)
    # notifications slide down from the top, newest on top
    shown = [i for i, nt in enumerate(NOTE_T) if t >= nt]
    for j, i in enumerate(reversed(shown)):
        d = t - NOTE_T[i]
        y = -130 + j * 74 - (1 - ease_out(clamp(d / 0.25))) * 80
        grey = i == 5
        cv.drawPath(rrect(-186, y, 372, 66, 16), P("#e6e3ee" if grey else "#ffffff", a))
        cv.drawPath(rrect(-186, y, 372, 66, 16), P("#9a96aa" if grey else "#e8453c", a, 3))
        coin(cv, -158, y + 33, 14, a)
        text(cv, NOTES[i][0], -136, y + 28, 20, "#7a7690" if grey else "#c0303a", FONT_XB, align="l", a=a)
        text(cv, NOTES[i][1], -136, y + 52, 16, "#25213a", FONT_SB, align="l", a=a)
        text(cv, "15 гру", 176, y + 28, 15, "#7a7690", FONT_SB, align="r", a=a)
    cv.restore()
    cv.drawPath(rrect(-50, -300, 100, 20, 10), P("#1e1b2e", a))
    cv.restore()


# ---------------------------------------------------------------- overlays
def board(cv, lines, cx, cy, a=255, scale=1.0, w=640):
    cv.save(); cv.translate(cx, cy); cv.scale(scale, scale)
    hh = sum(int(sz * 1.3) for _, sz, _ in lines) + 60
    cv.drawPath(rrect(-w / 2 + 8, -hh / 2 + 12, w, hh, 26), P("#000000", int(a * 0.25)))
    cv.drawPath(rrect(-w / 2, -hh / 2, w, hh, 26), P("#efe0bd", a))
    cv.drawPath(rrect(-w / 2, -hh / 2, w, hh, 26), P("#7a5a3a", a, 8))
    y = -hh / 2 + 30
    for s, sz, c in lines:
        y += sz * 1.1
        text(cv, s, 0, y, sz, c, a=a)
        y += sz * 0.2
    cv.restore()


def term_insert(cv, t, t0, t1, lines):
    a = fade_in_out(t, t0, t1, 0.2)
    if a <= 0:
        return
    k = back(clamp((t - t0) / 0.3))
    cv.save(); cv.translate(560, 420); cv.scale(0.6 + 0.4 * k, 0.6 + 0.4 * k)
    A = int(255 * a)
    cv.drawPath(rrect(-250, -190, 500, 380, 40), P("#25213a", A)); cv.drawPath(rrect(-250, -190, 500, 380, 40), P(INK, A, 6))
    cv.drawPath(rrect(-220, -160, 440, 230, 18), P("#bff0c8", A))
    y = -110
    for s, sz, c in lines:
        text(cv, s, 0, y, sz, c, FONT_BLACK, a=A); y += sz * 1.25
    tap = clamp((t - t0 - 0.5) / 0.25)
    bc = mix("#2f9a5a", "#ffd23f", tap if tap < 1 else 0)
    cv.drawPath(rrect(-150, 100, 300, 64, 32), P(bc, A))
    text(cv, "ПІДТВЕРДИТИ", 0, 144, 32, "#ffffff", FONT_XB, a=A)
    cv.restore()


def overlays(cv, t):
    term_insert(cv, t, TAP1 - 0.1, wt("l02", "це") + 0.1,
                [("4 платежі", 46, "#25213a"), ("по 2 500 ₴", 58, "#2f6a3a"), ("0 ₴ зараз", 34, "#5a6a5a")])
    term_insert(cv, t, TAP2 - 0.4, wt("l05", "майже") - 0.1, [("Телефон", 44, "#25213a"), ("лише 1 200 ₴", 54, "#2f6a3a"), ("на місяць", 34, "#5a6a5a")])
    B = [
        (S("l07") + 0.2, E("l08") + 0.4, [("ДОСЛІДЖЕННЯ CFPB, США", 40, "#5a3a20"), ("63 %", 120, "#c0303a"),
                                           ("мали кілька таких", 36, "#5a3a20"), ("покупок одночасно", 36, "#5a3a20")]),
        (wt("l14", "опитув") - 0.1, E("l14") + 0.4, [("ОПИТУВАННЯ LENDINGTREE", 38, "#5a3a20"), ("1 з 3", 116, "#c0303a"),
                                                    ("за рік запізнювався", 36, "#5a3a20"), ("з платежем", 36, "#5a3a20")]),
    ]
    for t0, t1, lines in B:
        a = fade_in_out(t, t0, t1, 0.2)
        if a > 0:
            board(cv, lines, 540, 330, int(255 * a), 0.8 + 0.2 * back(clamp((t - t0) / 0.3)))
    # analogy: dripping tap -> one big bill
    a = fade_in_out(t, S("l13") + 0.1, E("l13") + 0.2, 0.2)
    if a > 0:
        A = int(255 * a)
        cv.save(); cv.translate(540, 360); cv.scale(0.85 + 0.15 * back(clamp((t - S("l13")) / 0.3)), 0.85 + 0.15 * back(clamp((t - S("l13")) / 0.3)))
        cv.drawPath(rrect(-320, -200, 640, 400, 30), P("#efe0bd", A)); cv.drawPath(rrect(-320, -200, 640, 400, 30), P("#7a5a3a", A, 8))
        fo(cv, rrect(-250, -150, 150, 40, 10), "#9aa3b2", 5, a=A)
        fo(cv, rrect(-130, -150, 36, 90, 8), "#9aa3b2", 5, a=A)
        for i in range(4):
            ph = (t * 1.3 + i / 4) % 1
            y = -50 + ph * 260
            dp = skia.Path(); dp.moveTo(-112, y - 16); dp.quadTo(-98, y + 6, -112, y + 10); dp.quadTo(-126, y + 6, -112, y - 16)
            cv.drawPath(dp, P("#3f9ae8", int(A * (1 - ph * 0.6))))
        bk = clamp((t - wt("l13", "рахун")) / 0.3)
        if bk > 0:
            cv.save(); cv.translate(140, 10); cv.scale(back(bk), back(bk)); cv.rotate(6)
            fo(cv, rrect(-120, -150, 240, 300, 10), "#ffffff", 6, a=A)
            text(cv, "РАХУНОК", 0, -96, 32, "#25213a", FONT_BLACK, a=A)
            for j in range(4):
                cv.drawLine(-90, -50 + j * 36, 90, -50 + j * 36, P("#c9c4d6", A, 6))
            text(cv, "6 600 ₴", 0, 120, 44, "#c0303a", FONT_BLACK, a=A)
            cv.restore()
        cv.restore()


def cta(cv, t):
    k = clamp((t - S("l18")) / 0.4)
    cv.drawRect(skia.Rect.MakeWH(W, H), P("#1d1730", int(150 * k)))
    a = int(255 * k)
    cv.save(); cv.translate(540, 520); s = 0.8 + 0.2 * back(k); cv.scale(s, s)
    text(cv, "А ВИ КУПУВАЛИ", 0, -60, 84, "#ffffff", outline=18, a=a)
    text(cv, "ЩОСЬ ЧАСТИНАМИ?", 0, 50, 84, "#ffd23f", outline=18, a=a)
    cv.restore()
    pulse = 1 + 0.05 * math.sin(t * 6)
    cv.save(); cv.translate(540, 780); cv.scale(pulse, pulse)
    cv.drawPath(rrect(-210, -50, 420, 100, 50), P("#e8453c", a))
    text(cv, "ПІДПИСУЙСЯ", 0, 18, 50, "#ffffff", a=a)
    cv.restore()
    text(cv, "пиши в коментарях", 540, 900, 40, "#ffffff", FONT_XB, outline=10, a=a)
    text(cv, "Діалог вигаданий · мультфільм створено з допомогою ШІ", 540, 1840, 27, "#ffffff", FONT_SB, outline=8, a=a)
    text(cv, "Факти: CFPB (2025), LendingTree (2024)", 540, 1880, 27, "#ffffff", FONT_SB, outline=8, a=a)
    SUBS.draw(cv, t)


# ---------------------------------------------------------------- acting
from script_data import NAMES
KEYW = None
SUBS = Subs(LINES, NAMES, KEYW)
REST = ((-10, -4), (10, 4))
HIPS = ((-30, 20), (30, -20))
READ = ((-10, -4), (20, 160))           # телефон перед обличчям у правій руці
SHRUG = ((-50, -120), (50, 120))
OPEN = ((-40, -110), (40, 110))
POINT = ((-10, -4), (120, 150))
CARRY = ((-60, -120), (60, 120))

S_ARMS = Track(ease="back", keys=[
    (0, READ), (T_STORE, OPEN, 0.01), (TAP1 - 0.15, ((-10, -4), (100, 120)), 0.25), (TAP1 + 0.4, OPEN),
    (S("l04"), SHRUG), (S("l05") - 0.2, ((-10, -4), (90, 150))), (TAP2, ((-10, -4), (100, 120)), 0.2), (TAP2 + 0.5, OPEN),
    (S("l06"), REST), (EXIT0, CARRY, 0.3),
    (T_HOME, READ, 0.01), (CLICKS[0] - 0.1, READ), (S("l11"), HIPS), (T_MORN, READ, 0.01),
    (PH1, ((-60, -130), (20, 160)), 0.3), (S("l13"), REST), (S("l15"), ((-20, -60), (40, 110))), (S("l16"), REST),
    (S("l17"), HIPS), (S("l18"), OPEN),
])
N_ARMS = Track(ease="back", keys=[
    (0, HIPS), (S("l03"), ((-40, -100), (20, 60))), (S("l04"), HIPS), (S("l06"), ((-10, -4), (110, 140))), (S("l06") + 1.2, HIPS),
    (S("l07"), OPEN), (S("l08"), ((-10, -4), (130, 160))), (S("l09"), HIPS), (S("l10"), ((-40, -120), (20, 60))), (S("l11"), HIPS),
    (S("l13"), ((-35, -100), (30, 95))), (wt("l13", "рахун"), ((-10, -4), (130, 160))), (S("l14"), OPEN),
    (CAKE0, ((-120, -150), (10, 4)), 0.3), (CAKE0 + 2.4, ((-140, -160), (10, 4))), (S("l16") + 1.0, HIPS),
    (S("l17"), HIPS), (S("l18"), OPEN),
])
S_X = Track([(0, 560), (T_STORE, 430, 0.01), (EXIT0 + 0.2, 430), (T_HOME - 0.05, 900, 0.9, "inn"), (T_HOME, 640, 0.01)])
N_X = Track([(0, 300), (T_STORE, 200, 0.01), (T_HOME, 300, 0.01), (CAKE0 - 0.1, 300), (CAKE0 + 0.4, 340, 0.4)])
POS = {"S": 640, "N": 300, "M": 880}
LF = Life(LINES, FPS, pos=POS)


def cat_state(t):
    c = dict(pose="sit", d=-1, lid=0.5, look=-1)
    if t < 1.5:
        c.update(lid=0.0, wide=0.4)
    if inl("l09", t, 0.3):
        c.update(lid=0.55, look=-1)
    elif any(0 <= t - ck < 0.6 for ck in CLICKS):
        c.update(lid=0.0, wide=0.6, ears_flat=False, look=1, d=1)
    elif inl("l11", t, 0.3):
        c.update(lid=0.2, look=-1, htilt=-8)
    elif PH0 <= t < PH1:
        c.update(lid=0.95 if False else 0.4)
    elif inl("l17", t, 0.4):
        c.update(lid=0.75, htilt=-6)
    LF.apply("M", c, t, 3)
    return c


def scene_state(t):
    sc = scene(t)
    s = dict(arms=S_ARMS(t), walk=LF.walk_amount(S_X, t, 260), wphase=t * 9, look=-1 if sc == "B" else (-1 if LF.speaker(t) == "N" else 0.3))
    if LF.talking("S", t) and sc != "A":
        s["gest"] = 4 * LF.nod("S", t)
    if t < E("l01") + 0.2 or (PH0 <= t < E("l12") + 0.5):
        s.update(worried=1, wide=0.6)
    if inl("l02", t) or inl("l05", t) or inl("l10", t):
        s.update(smile=14, brow=0.6)
    if inl("l15", t):
        s.update(worried=0.6)
    LF.apply("S", s, t, 2)
    n = dict(arms=N_ARMS(t), walk=LF.walk_amount(N_X, t), wphase=t * 9 + 1)
    if inl("l03", t) or inl("l06", t):
        n.update(brow=0.8, lid=0.3)
    if CAKE0 <= t < S("l17"):
        n["look"] = -1
    LF.apply("N", n, t, 1)
    return s, n


def _cam():
    keys = [
        (0, (1.45, 600, 1180)),
        (E("l01") - 0.6, (1.15, 600, 1150), 0.6),
        (T_STORE, (1.0, 540, 960), 0.01),
        (S("l02") + 0.3, (1.15, 500, 1060), 0.4),
        (S("l03"), (1.25, 260, 1060), 0.3),
        (S("l04"), (1.3, 460, 1040), 0.3),
        (S("l05") - 0.3, (1.15, 700, 1040), 0.4),
        (S("l06"), (1.25, 300, 1060), 0.3),
        (EXIT0, (1.0, 540, 960), 0.5),
        (T_HOME, (1.1, 540, 1040), 0.01),
        (S("l07") + 0.3, (1.2, 380, 1040), 0.4),
        (S("l09"), (1.7, 880, 1560), 0.3),
        (S("l10") - 0.2, (1.05, 760, 1050), 0.4),
        (S("l11"), (1.6, 990, 1430), 0.3),
        (T_MORN, (1.2, 620, 1060), 0.01),
        (PH1, (1.45, 640, 900), 0.3),
        (S("l13") + 0.3, (1.1, 460, 1020), 0.5),
        (S("l14"), (1.2, 380, 1040), 0.4),
        (CAKE0, (1.55, 260, 1080), 0.5),
        (S("l16") + 1.2, (1.25, 420, 1060), 0.4),
        (S("l17"), (1.6, 990, 1430), 0.3),
        (S("l18"), (1.0, 540, 960), 0.6),
    ]
    cam = Camera(keys, 0.5)
    cam.punch([wt("l01", "нуль"), wt("l01", "п'ять"), wt("l02", "недорог"), wt("l05", "безкошт"), wt("l08", "шістдесят"),
               wt("l10", "копій"), wt("l12", "п'ятнадц"), wt("l16", "дорожч"), wt("l17", "мурчан")], 0.04)
    for nt in NOTE_T:
        cam.shake(nt, 0.25, 6)
    return cam


CAM = _cam()


# ---------------------------------------------------------------- frame
def draw_frame(cv, t):
    sc = scene(t)
    z, cx, cy = CAM(t)
    cv.clear(col("#000000"))
    cv.save()
    cv.translate(540, 960); cv.scale(z, z); cv.translate(-cx, -cy)
    s, n = scene_state(t)
    sx, nx = S_X(t), N_X(t)
    c = cat_state(t)
    if sc == "B":
        store_bg(cv, t)
        if t < EXIT0 + 0.3:
            human(cv, "N", nx, 1480, 0.9, n, t)
        consultant_hand = consultant(cv, 830, 1490, t, dict(blink=LF.blink("X", t),
                                     arm=(70, 150) if (TAP1 - 0.6 <= t < TAP1 + 0.6 or TAP2 - 0.8 <= t < TAP2 + 0.5) else (40, 60)))
        terminal(cv, consultant_hand[0], consultant_hand[1] - 30, 0.9)
        if S("l04") <= t:
            box(cv, 560, 1760, 300, 170, "ТЕЛЕВІЗОР", open_=False) if t < EXIT0 else None
        hands = human(cv, "S", sx, 1485, 0.92, s, t)
        if t >= EXIT0:
            hx = sx + (hands[0][0] + hands[1][0]) / 2 * 0.92
            hy = 1485 + (hands[0][1] + hands[1][1]) / 2 * 0.92
            box(cv, hx, hy + 60, 260, 150, "ТЕЛЕВІЗОР", open_=False)
            box(cv, hx + 10, hy - 90, 120, 70, "ТЕЛЕФОН", open_=False)
            receipt(cv, hx + 120, hy + 40, t, EXIT0 + 0.3)
    else:
        draw_background(cv, t, (z, cx, cy))
        if sc != "A":
            human(cv, "N", nx, 1480, 0.9, n, t)
        hands = human(cv, "S", sx, 1485, 0.92, s, t)
        rh = (sx + hands[1][0] * 0.92, 1485 + hands[1][1] * 0.92)
        if sc in ("A", "C") or (sc == "D" and t < PH1 + 0.2):
            phone_prop(cv, rh[0], rh[1], "read", t, "#ff8a8a" if sc in ("A", "D") else "#9fd3ff")

        def in_box(cv_):
            b = BOXES[cat_box(t)]
            cat(cv_, b[0] + 10, b[1] - b[3] + 110, 0.8, c, t)
        draw_boxes(cv, t, in_box)
        if CAT_MOVE <= t < CAT_MOVE + 0.5:            # стрибок у нову коробку
            k = (t - CAT_MOVE) / 0.5
            a, b = BOXES["tv"], BOXES["chair"]
            x = lerp(a[0], b[0], k); y = lerp(a[1] - a[3] + 110, b[1] - b[3] + 110, k) - math.sin(k * math.pi) * 180
            cat(cv, x, y, 0.8, dict(c, pose="leap", d=1), t)
        for i, ck in enumerate(CLICKS):
            nm = ("grill", "chair", "phones")[i]
            courier(cv, t, ck, BOXES[nm][4], BOXES[nm][2], BOXES[nm][3])
    cv.restore()
    # grading: warm light vs cool violet shadows; evening deeper
    k = tod(t) if sc != "B" else 0
    cv.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Shader=skia.GradientShader.MakeLinear(
        [(0, 1000), (0, H)], [col("#4a2f7a", 0), col("#3a2a6a", int(60 + 30 * clamp(k / 2)))])))
    cv.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Shader=skia.GradientShader.MakeRadial(
        (560, 520), 1000, [col("#ffd27a", 50), col("#ffd27a", 0)])))
    cv.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Shader=skia.GradientShader.MakeRadial(
        (540, 960), 1300, [col("#000000", 0), col("#1d1440", 80)])))
    bank_screen(cv, t)
    overlays(cv, t)
    # transitions: iris into the store and back home; dip to dark for the night skip
    transitions.iris(cv, transitions.progress(t, T_STORE, 0.5))
    transitions.iris(cv, transitions.progress(t, T_HOME, 0.5))
    dk = transitions.progress(t, T_MORN, 0.5)
    if dk > 0:
        cv.drawRect(skia.Rect.MakeWH(W, H), P("#0d0b18", int(235 * dk)))
    if t < S("l18"):
        SUBS.draw(cv, t)
    else:
        cta(cv, t)


if __name__ == "__main__":
    run.main(draw_frame, FPS)
