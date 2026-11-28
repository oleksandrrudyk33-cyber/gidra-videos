"""Переходи між сценами (раніше їх не було: кожен епізод — одна декорація, бо зміна сцени
виглядала як різка склейка). Використання в draw_frame:
    k = transitions.progress(t, T_CUT, dur=0.5)     # 0..1..0 навколо моменту зміни сцени
    ... малюємо сцену A якщо t < T_CUT, інакше B ...
    transitions.iris(cv, k)                         # або whip(cv, k, direction)
Звук: додайте подію "swish"/"card" на T_CUT - dur/2."""
import math
import skia
from .gfx import W, H, P, INK, clamp, smooth


def progress(t, t_cut, dur=0.5):
    """0 далеко від склейки, 1 рівно в момент склейки"""
    d = abs(t - t_cut) / (dur / 2)
    return 1 - smooth(clamp(d)) if d < 1 else 0.0


def iris(cv, k, color="#1d1730", cx=540, cy=900):
    """коло, що закривається до точки і розкривається вже в новій сцені"""
    if k <= 0:
        return
    r = (1 - k) * math.hypot(W, H) * 0.62
    p = skia.Path(); p.addRect(skia.Rect.MakeWH(W, H))
    p.addCircle(cx, cy, max(r, 0.1)); p.setFillType(skia.PathFillType.kEvenOdd)
    cv.drawPath(p, P(color))
    if r > 2:
        cv.drawCircle(cx, cy, r, P("#ffd23f", 255, 10))


def whip_offset(t, t_cut, dur=0.45, dist=1400):
    """зсув камери для «whip-pan»: сцена A відлітає ліворуч, B прилітає справа (додати до x камери)"""
    d = (t - t_cut) / (dur / 2)
    if -1 < d < 0:
        return -dist * smooth(1 + d) * 0 + dist * (smooth(d + 1)) ** 2
    if 0 <= d < 1:
        return -dist * (1 - smooth(d)) ** 2
    return 0.0


def blur_streaks(cv, k, a=160):
    """смуги руху поверх кадру під час whip-pan"""
    if k <= 0:
        return
    for i in range(14):
        y = (i * 151) % H
        cv.drawRect(skia.Rect.MakeXYWH(0, y, W, 18 + (i % 3) * 10), P("#ffffff", int(a * k * (0.3 + 0.7 * ((i * 37) % 10) / 10))))
