"""Ляльки Саші, Насті й Мордочки (однакові в усіх 19 епізодах, тепер в одному місці).
human(cv, who, x, y, s, st, t) / cat(cv, x, y, s, st, t) — ті самі ключі st, що й раніше, плюс:
  mwide, mround — форма рота з lipsync (ширина / округлість), mouth — відкриття;
  bob           — зсув голови по вертикалі (кивок), gest — амплітуда жесту під час мови;
  lid >= 0.95 у кота — заплющені очі (сон)."""
import math
import skia
from .gfx import P, fo, oval, rrect, poly, limb, INK, SKIN, clamp

def draw_mouth(cv, mx, my, m, wd=0.2, rd=0.0, smile=6, scale=1.0):
    """Рот за віземою. m < 0.07 — стулений (з посмішкою smile); інакше овал, ширина й округлість
    залежать від звука: «а» — широко й високо, «у/о» — вузько й кругло, «і/е» — широко й пласко з зубами."""
    cv.save(); cv.translate(mx, my); cv.scale(scale, scale)
    if m < 0.07:
        sm = skia.Path(); w = 18 + 4 * wd
        sm.moveTo(-w, 4); sm.quadTo(0, 4 + smile * (1 - 0.6 * rd), w, 4)
        cv.drawPath(sm, P(INK, 255, 5 + 2 * (m < 0.02)))
    else:
        rx = max(9.0, 17 + 9 * m + 9 * wd - 7 * rd)
        ry = 4 + 23 * m + 3 * rd
        cy = 6 + 8 * m
        mp = oval(0, cy, rx, ry)
        cv.drawPath(mp, P("#7d2534"))
        cv.save(); cv.clipPath(mp, doAntiAlias=True)
        if m > 0.22 and wd > 0.15:          # верхні зуби на широких голосних
            cv.drawRect(skia.Rect.MakeLTRB(-rx, cy - ry, rx, cy - ry + 0.32 * ry), P("#ffffff"))
        cv.drawPath(oval(0, cy + ry * 0.75, rx * 0.6, ry * 0.45), P("#e0606f"))   # язик
        cv.restore()
        cv.drawPath(mp, P(INK, 255, 4 + 1.5 * rd))
    cv.restore()


def human(cv, who, x, y, s, st, t):
    """st: dict with arms ((a1,a2),(a1,a2)), look, mouth, blink, brow, walk, lean, tilt, worried"""
    cv.save()
    cv.translate(x, y)
    cv.scale(s, s)
    cv.rotate(st.get("lean", 0))
    walk = st.get("walk", 0.0)
    wp = st.get("wphase", 0.0)
    breath = math.sin(t * 2.2 + (0 if who == "S" else 1.3)) * 4
    bounce = -abs(math.sin(wp)) * 14 * walk
    cv.translate(0, bounce)
    trousers = "#2d3352" if who == "S" else "#343a5e"
    # legs
    for sgn in (-1, 1):
        sw = math.sin(wp) * 26 * walk * sgn
        hip = (sgn * 34, -250)
        foot = (sgn * 40 + sw, -10)
        limb(cv, [hip, ((hip[0] + foot[0]) / 2 + sw * 0.2, -130), foot], trousers, 58)
        fo(cv, oval(foot[0] + 12 * sgn * 0.3 + 10, -6, 46, 20), "#eceff4", 5)
    if who == "S" and st.get("robe"):
        sk = poly([(-102, -270), (102, -270), (122, -70), (-122, -70)])
        fo(cv, sk, "#c8283a", 6)
        cv.drawLine(0, -262, 16, -74, P("#8e1426", 255, 6))
        cv.drawLine(-122, -84, 122, -84, P("#ffd23f", 255, 8))
    # torso
    sh = 95 if who == "S" else 86
    ty = -470 + breath
    torso = skia.Path()
    torso.moveTo(-sh, ty + 30); torso.quadTo(-sh, ty, -sh + 40, ty)
    torso.lineTo(sh - 40, ty); torso.quadTo(sh, ty, sh, ty + 30)
    torso.lineTo(sh - 18, -230); torso.lineTo(-sh + 18, -230); torso.close()
    if who == "S" and st.get("robe"):
        fo(cv, torso, "#c8283a", 6)
        fo(cv, poly([(-34, ty + 2), (34, ty + 2), (0, ty + 150)]), "#3f80e8", 4)
        cv.drawLine(-40, ty + 4, 6, -236, P("#ffd23f", 255, 10))
        cv.drawLine(40, ty + 4, -6, -236, P("#ffd23f", 255, 10))
        fo(cv, rrect(-sh + 14, -262, 2 * sh - 28, 22, 8), "#8e1426", 4)
        fo(cv, oval(56, -236, 16, 22), "#8e1426", 4)
    elif who == "S":
        fo(cv, torso, "#363b52", 6)
        shirt = poly([(-36, ty + 4), (36, ty + 4), (30, -232), (-30, -232)])
        fo(cv, shirt, "#3f80e8", 5)
        cv.drawLine(-36, ty + 10, -30, -230, P("#272b3d", 255, 5))
        cv.drawLine(36, ty + 10, 30, -230, P("#272b3d", 255, 5))
    else:
        fo(cv, torso, "#ec6a8c", 6)
        cv.drawLine(-sh + 24, -262, sh - 24, -262, P("#d0507a", 255, 8))
        cv.drawPath(oval(0, ty + 6, 34, 14), P("#d0507a"))
    # arms
    arms = st.get("arms", ((-10, -5), (10, 5)))
    hands = []
    for i, sgn in enumerate((-1, 1)):
        a1, a2 = arms[i]
        if sgn == 1 and st.get("gest"):
            a2 += st["gest"]
        sx, sy = sgn * (sh - 14), ty + 26
        ex, ey = sx + 120 * math.sin(math.radians(a1)), sy + 120 * math.cos(math.radians(a1))
        hx, hy = ex + 112 * math.sin(math.radians(a2)), ey + 112 * math.cos(math.radians(a2))
        sleeve = ("#c8283a" if st.get("robe") else "#363b52") if who == "S" else "#ec6a8c"
        if who == "S":
            limb(cv, [(sx, sy), (ex, ey)], sleeve, 46)
            limb(cv, [(ex, ey), (hx, hy)], SKIN, 34)
            # tattoo on the right forearm
            if sgn == 1:
                mx, my = (ex * 0.55 + hx * 0.45), (ey * 0.55 + hy * 0.45)
                cv.drawCircle(mx, my, 7, P("#2f4d7a"))
                cv.drawCircle(mx + (hx - ex) * 0.18, my + (hy - ey) * 0.18, 5, P("#2f4d7a"))
                cv.drawCircle(mx - (hx - ex) * 0.18, my - (hy - ey) * 0.18, 5, P("#2f4d7a"))
            cv.drawLine(ex, ey, ex + (hx - ex) * 0.08, ey + (hy - ey) * 0.08, P("#ffd23f" if st.get("robe") else "#272b3d", 255, 40))
        else:
            limb(cv, [(sx, sy), (ex, ey), (hx - (hx - ex) * 0.2, hy - (hy - ey) * 0.2)], sleeve, 42)
        cv.drawCircle(hx, hy, 24, P(INK)); cv.drawCircle(hx, hy, 19, P(SKIN))
        hands.append((hx, hy))
    st["_hands"] = hands
    # neck + head
    tilt = st.get("tilt", 0)
    cv.save()
    cv.translate(0, ty)
    cv.rotate(tilt)
    fo(cv, rrect(-24, -40, 48, 50, 10), SKIN, 5)
    cv.translate(0, st.get("bob", 0))
    hy0 = -150
    look = st.get("look", 0.0)
    if who == "N":
        # hair back + bun
        fo(cv, oval(0, hy0 - 100, 46, 40), "#7a4630", 6)
        fo(cv, oval(0, hy0 - 6, 118, 124), "#7a4630", 6)
    fo(cv, oval(-106, hy0 + 6, 20, 26), SKIN, 5)
    fo(cv, oval(106, hy0 + 6, 20, 26), SKIN, 5)
    head = oval(0, hy0, 104, 118)
    fo(cv, head, SKIN, 6)
    if who == "S":
        hair = skia.Path(); hair.moveTo(-100, hy0 - 20)
        hair.quadTo(-100, hy0 - 120, 0, hy0 - 120); hair.quadTo(100, hy0 - 120, 100, hy0 - 20)
        hair.quadTo(60, hy0 - 78, -20, hy0 - 74); hair.quadTo(-80, hy0 - 70, -100, hy0 - 20); hair.close()
        fo(cv, hair, "#3a2b24", 5)
        beard = skia.Path(); beard.moveTo(-100, hy0 + 6)
        beard.quadTo(-96, hy0 + 130, 0, hy0 + 132); beard.quadTo(96, hy0 + 130, 100, hy0 + 6)
        beard.quadTo(70, hy0 + 40, 40, hy0 + 40); beard.quadTo(0, hy0 + 26, -40, hy0 + 40); beard.quadTo(-70, hy0 + 40, -100, hy0 + 6); beard.close()
        fo(cv, beard, "#5b3d2a", 5)
    else:
        fringe = skia.Path(); fringe.moveTo(-104, hy0 + 10)
        fringe.quadTo(-110, hy0 - 120, 0, hy0 - 118); fringe.quadTo(110, hy0 - 120, 104, hy0 + 10)
        fringe.quadTo(80, hy0 - 70, 10, hy0 - 72); fringe.quadTo(-70, hy0 - 64, -104, hy0 + 10); fringe.close()
        fo(cv, fringe, "#7a4630", 5)
        cv.drawCircle(-62, hy0 + 40, 18, P("#f08aa0", 120)); cv.drawCircle(62, hy0 + 40, 18, P("#f08aa0", 120))
    # eyes
    blink = st.get("blink", 1.0)
    wide = st.get("wide", 0.0)
    lid = st.get("lid", 0.0)
    for sgn in (-1, 1):
        ex, ey = sgn * 40, hy0 - 6
        er = 22 + 6 * wide
        cv.drawPath(oval(ex, ey, er, er * 1.15 * blink + 0.5), P("#ffffff"))
        cv.drawPath(oval(ex, ey, er, er * 1.15 * blink + 0.5), P(INK, 255, 4))
        if blink > 0.3:
            cv.drawCircle(ex + look * 9, ey + 2, 10 - 2 * wide, P(INK))
            cv.drawCircle(ex + look * 9 + 3, ey - 2, 3, P("#ffffff"))
        if lid > 0:
            cv.drawRect(skia.Rect.MakeLTRB(ex - er - 2, ey - er * 1.2 - 2, ex + er + 2, ey - er * 1.2 + er * 2.3 * lid * 0.5), P(SKIN))
            cv.drawLine(ex - er, ey - er * 1.2 + er * 2.3 * lid * 0.5, ex + er, ey - er * 1.2 + er * 2.3 * lid * 0.5, P(INK, 255, 4))
        brow = st.get("brow", 0.0)
        worried = st.get("worried", 0.0)
        by = ey - 42 - brow * 14
        bc = "#3a2b24" if who == "S" else "#6a3a28"
        cv.drawLine(ex - 18, by + worried * sgn * -8 * -1 * (1), ex + 18, by - worried * sgn * 8, P(bc, 255, 8))
    # nose
    cv.drawPath(oval(0, hy0 + 18, 12, 10), P("#e3a57f"))
    # mouth (віземи: mouth = відкриття, mwide = ширина, mround = округлість)
    my = hy0 + 58 if who == "S" else hy0 + 62
    if who == "S":
        must = skia.Path(); must.moveTo(-42, my - 8); must.quadTo(0, my - 30, 42, my - 8); must.quadTo(0, my - 14, -42, my - 8)
        fo(cv, must, "#4a3021", 4)
    draw_mouth(cv, 0, my, st.get("mouth", 0.0), st.get("mwide", 0.2), st.get("mround", 0.0), st.get("smile", 6))
    cv.restore()
    cv.restore()
    return hands


def cat(cv, x, y, s, st, t):
    """st: pose 'sit'|'loaf'|'leap'|'scream'|'walk'; face dir d; lid; mouth; tail"""
    pose = st.get("pose", "sit")
    d = st.get("d", 1)
    cv.save()
    cv.translate(x, y)
    cv.scale(s * d, s)
    cv.rotate(st.get("rot", 0))
    orange, dark, light = "#f39a3b", "#d6702a", "#fbd3a2"
    m = st.get("mouth", 0.0)
    breath = math.sin(t * 2.6) * 3
    if pose == "scream":
        cv.translate(0, -30 - abs(math.sin(t * 40)) * 6)
    # tail
    tw_ = math.sin(t * 2.2) * 14 + st.get("tail", 0)
    tp = skia.Path()
    if pose in ("sit", "scream"):
        tp.moveTo(-70, -20); tp.cubicTo(-150, -10, -160 + tw_, -110, -120 + tw_, -150)
    elif pose == "leap":
        tp.moveTo(-110, -60); tp.cubicTo(-170, -70, -210, -40, -240, -80 + tw_ * 0.5)
    else:
        tp.moveTo(-100, -30); tp.cubicTo(-160, -20, -170 + tw_, -80, -140 + tw_, -110)
    cv.drawPath(tp, P(INK, 255, 40)); cv.drawPath(tp, P(orange, 255, 28))
    # body
    if pose == "sit":
        body = oval(0, -90 + breath * 0.3, 92, 98 + breath * 0.5)
    elif pose == "scream":
        body = oval(0, -100, 100, 108)
    elif pose == "leap":
        body = oval(10, -80, 140, 62)
    else:  # loaf / walk
        body = oval(0, -62 + breath * 0.3, 128, 66)
    if pose == "scream":  # spiky fur
        sp = skia.Path()
        for i in range(28):
            a = i / 28 * math.tau
            r = (112 if i % 2 else 132)
            px, py = 0 + math.cos(a) * r, -100 + math.sin(a) * r * 1.05
            (sp.moveTo if i == 0 else sp.lineTo)(px, py)
        sp.close()
        fo(cv, sp, orange, 6)
    fo(cv, body, orange, 6)
    # stripes
    for i in range(3):
        if pose in ("sit", "scream"):
            cv.drawLine(-60 + i * 22, -170 + i * 6, -40 + i * 22, -140 + i * 6, P(dark, 255, 10))
        else:
            cv.drawLine(-40 + i * 34, -120, -30 + i * 34, -90, P(dark, 255, 10))
    # belly / paws
    if pose in ("sit", "scream"):
        cv.drawPath(oval(20, -70, 50, 60), P(light))
        fo(cv, oval(-20, -6, 30, 16), orange, 5)
        fo(cv, oval(40, -6, 30, 16), orange, 5)
    elif pose == "leap":
        fo(cv, oval(130, -60, 34, 14), orange, 5)
        fo(cv, oval(-110, -40, 34, 14), orange, 5)
    else:
        wp = st.get("wphase", 0)
        for px in (-70, 70):
            off = math.sin(wp + px) * 16 if pose == "walk" else 0
            fo(cv, oval(px + off, -6, 30, 14), orange, 5)
    # collar
    if st.get("collar"):
        pass
    # head
    hx, hy = (40, -190) if pose in ("sit", "scream") else ((150, -110) if pose == "leap" else (100, -110))
    if pose == "scream":
        hx, hy = 30, -205
    st["_neck"] = (x + d * s * (hx - 30), y + s * (hy + 60))
    cv.save(); cv.translate(hx, hy)
    cv.rotate(st.get("htilt", 0) + 0.8 * st.get("tilt", 0))
    ear_f = -20 if st.get("ears_flat") else 0
    for ex in (-1, 1):
        ep = poly([(ex * 30, -50), (ex * (62 + (-ear_f if ex > 0 else -ear_f) * 0.5), -110 - ear_f), (ex * 70, -34)])
        fo(cv, ep, orange, 5)
        cv.drawPath(poly([(ex * 40, -52), (ex * 60, -92 - ear_f), (ex * 62, -46)]), P("#f6b0a0"))
    fo(cv, oval(0, 0, 86, 74), orange, 6)
    cv.drawLine(-14, -70, -10, -46, P(dark, 255, 9)); cv.drawLine(10, -72, 10, -46, P(dark, 255, 9))
    cv.drawPath(oval(10, 28, 40, 26), P(light))
    lid = st.get("lid", 0.0)
    if lid < 0.95:                       # кіт теж кліпає (повільно, по-котячому)
        lid = max(lid, (1 - st.get("blink", 1.0)) * 0.9)
    wide = st.get("wide", 0.0)
    for ex in (-30, 34):
        er = 20 + 10 * wide
        cv.drawPath(oval(ex, -8, er, er * 1.1), P("#a8d86a")); cv.drawPath(oval(ex, -8, er, er * 1.1), P(INK, 255, 4))
        cv.drawPath(oval(ex + 4 * st.get("look", 0), -8, 5 + 6 * wide, er * 0.9), P(INK))
        if lid >= 0.95:   # fully closed (sleeping)
            cv.drawPath(oval(ex, -8, er + 3, er * 1.1 + 3), P(orange))
            cl = skia.Path(); cl.moveTo(ex - er, -6); cl.quadTo(ex, 8, ex + er, -6)
            cv.drawPath(cl, P(INK, 255, 5))
        elif lid > 0:
            yy = -8 - er * 1.1 + er * 2.2 * lid * 0.55
            cv.drawRect(skia.Rect.MakeLTRB(ex - er - 3, -8 - er * 1.1 - 3, ex + er + 3, yy), P(orange))
            cv.drawLine(ex - er, yy, ex + er, yy + (4 if ex < 0 else -4), P(INK, 255, 5))
    cv.drawPath(poly([(2, 16), (18, 16), (10, 26)]), P("#e8708a"))
    if m > 0.08:
        wd, rd = st.get("mwide", 0.2), st.get("mround", 0.0)
        fo(cv, oval(10, 44 + 10 * m, max(8, 14 + 12 * m + 6 * wd - 5 * rd), 4 + 24 * m + 3 * rd), "#7d2534", 4)
        if pose == "scream":
            for fx in (-6, 26):
                cv.drawPath(poly([(fx, 36), (fx + 6, 36), (fx + 3, 48)]), P("#ffffff"))
    else:
        mp = skia.Path(); mp.moveTo(-6, 36); mp.quadTo(2, 44, 10, 34); mp.quadTo(18, 44, 26, 36)
        cv.drawPath(mp, P(INK, 255, 4))
    for wy in (24, 36):
        cv.drawLine(40, wy, 100, wy - 6, P(INK, 200, 3)); cv.drawLine(-20, wy, -80, wy - 6, P(INK, 200, 3))
    if st.get("collar"):
        cv.drawPath(oval(6, 66, 62, 12), P("#d93a3a"))
        cv.drawPath(oval(6, 66, 62, 12), P(INK, 255, 4))
        cv.drawCircle(6, 80, 9, P("#ffd34a")); cv.drawCircle(6, 80, 9, P(INK, 255, 3))
    cv.restore()
    cv.restore()
    return st["_neck"]


