"""Спільне зведення: «дакінг» музики за реальною огинаючою голосу (sidechain), а не за межами реплік.
Раніше музика просідала прямокутником на весь час репліки (з 0.12 с згладжуванням) — у паузах
посеред фрази лишалася приглушеною, а на стиках реплік «дихала» ривками.
    from voice.mixdown import duck
    music *= duck(vox, SR, depth=0.45)"""
import numpy as np


def duck(vox, sr=48000, depth=0.45, attack=0.06, release=0.35, thr=0.01):
    hop = sr // 100
    n = len(vox) // hop + 1
    pad = np.pad(np.abs(vox), (0, n * hop - len(vox)))
    env = pad.reshape(n, hop).max(axis=1)
    target = np.where(env > thr, depth, 1.0)
    g = np.ones(n)
    a, r = 1 - np.exp(-1 / (attack * 100)), 1 - np.exp(-1 / (release * 100))
    for i in range(1, n):
        k = a if target[i] < g[i - 1] else r
        g[i] = g[i - 1] + (target[i] - g[i - 1]) * k
    # трохи «заздалегідь»: музика починає приглушуватись за 50 мс до голосу
    g = np.minimum(g, np.roll(g, -5))
    return np.repeat(g, hop)[:len(vox)]
