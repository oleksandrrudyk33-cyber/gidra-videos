"""Камера: ключі як раніше, плюс плавні «наїзди» на словах, тряска та «ручна» камера.
Раніше акцент на слові робився як z *= 1.04 рівно на 0.12 с — ступінчастий стрибок кадру (смикання).
    from engine.camera import Camera
    CAM = Camera(keys, tr=0.5)                    # keys: [(t, (zoom, x, y)[, tr[, ease]])]
    CAM.punch(word_times, amount=0.035)           # м'які наїзди
    CAM.shake(t0, dur=0.5, amp=18)                # тряска від удару
    z, x, y = CAM(t)
"""
import math
from .gfx import Track, W, H, clamp, noise1


class Camera:
    def __init__(self, keys, tr=0.5, ease="smooth", drift=1.0):
        self.tr = Track(keys, tr, ease)
        self.punches = []
        self.shakes = []
        self.drift = drift

    def punch(self, times, amount=0.035, dur=0.45):
        self.punches += [(t, amount, dur) for t in times]
        return self

    def shake(self, t0, dur=0.5, amp=18):
        self.shakes.append((t0, dur, amp))
        return self

    def __call__(self, t):
        z, x, y = self.tr(t)
        # «ручна» камера: повільний гладкий дрейф замість одного синуса
        z *= 1 + 0.012 * self.drift * noise1(t * 0.35, 1)
        x += 9 * self.drift * noise1(t * 0.4, 2)
        y += 6 * self.drift * noise1(t * 0.33, 5)
        for t0, a, d in self.punches:
            k = (t - t0) / d
            if 0 <= k < 1:
                z *= 1 + a * math.sin(math.pi * k) ** 2 * (1 - 0.3 * k)
        for t0, d, amp in self.shakes:
            k = (t - t0) / d
            if 0 <= k < 1:
                f = (1 - k) ** 2
                x += math.sin((t - t0) * 70) * amp * f
                y += math.cos((t - t0) * 61) * amp * 0.8 * f
        z = max(z, 1.0)
        hw, hh = 540 / z, 960 / z
        return z, clamp(x, hw, W - hw), clamp(y, hh, H - hh)
