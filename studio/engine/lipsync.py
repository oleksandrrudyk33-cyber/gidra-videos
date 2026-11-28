"""Синхронізація губ за фонемами (віземи), а не лише за гучністю.
Раніше рот був одним числом з RMS: відкривався-закривався «як дзьоб», однаково на «у» і на «а»,
і не змикався на м/б/п. Тепер кожна літера слова має форму рота (відкриття, ширина, округлість),
літери розкладаються на тривалість слова з таймінгів Edge TTS, а гучність лише модулює відкриття.
Губи випереджають звук на ~1 кадр, як у живій мові."""
import numpy as np

# (open, wide, round)
SH = {
    "A": (1.00, 0.20, 0.0),
    "E": (0.62, 0.60, 0.0),
    "I": (0.40, 0.90, 0.0),
    "O": (0.78, -0.25, 0.80),
    "U": (0.36, -0.55, 1.00),
    "M": (0.00, 0.05, 0.0),
    "F": (0.12, 0.30, 0.0),
    "SH": (0.30, -0.15, 0.55),
    "C": (0.30, 0.30, 0.0),
    "REST": (0.0, 0.10, 0.0),
}
CLS = {}
for ch in "ая": CLS[ch] = "A"
for ch in "еєи": CLS[ch] = "E"
for ch in "іїй": CLS[ch] = "I"
CLS["о"] = "O"
for ch in "ую": CLS[ch] = "U"
for ch in "мбп": CLS[ch] = "M"
for ch in "вф": CLS[ch] = "F"
for ch in "шжчщ": CLS[ch] = "SH"
VOW = set("аяеєиіїоую")
LEAD = 1.0 / 30           # губи на кадр раніше за звук


def letters(word):
    out = []
    for ch in word.lower():
        if ch in "ь'’ʼ-́":
            continue
        if ch.isalpha():
            out.append((CLS.get(ch, "C"), 2.2 if ch in VOW else 1.0))
    return out or [("C", 1.0)]


def shape_at(words, t):
    """words: [{'t','d','w'}] з часом відносно початку wav. -> (open, wide, round) до модуляції гучністю"""
    t += LEAD
    for w in words:
        if w["t"] <= t < w["t"] + w["d"]:
            ls = letters(w["w"])
            tot = sum(k for _, k in ls)
            x = (t - w["t"]) / max(w["d"], 1e-3) * tot
            acc = 0.0
            for i, (c, k) in enumerate(ls):
                if x < acc + k:
                    f = (x - acc) / k
                    a = SH[c]
                    b = SH[ls[i + 1][0]] if i + 1 < len(ls) else SH["REST"]
                    m = max(0.0, f - 0.55) / 0.45 * 0.6      # коартикуляція: в кінці літери тягнемося до наступної
                    return tuple(a[j] + (b[j] - a[j]) * m for j in range(3))
                acc += k
    return SH["REST"]


def track(words, env, fps=30):
    """-> список [open, wide, round] на кожен кадр (той самий індекс, що env)"""
    n = len(env)
    raw = np.zeros((n, 3))
    for i in range(n):
        o, w, r = shape_at(words, i / fps)
        e = env[i]
        amp = 0.0 if e < 0.03 else min(1.15, 0.5 + 0.7 * e)
        raw[i] = (o * amp, w, r)
    # згладжування: відкриття швидко, закриття трохи повільніше (без «тремтіння» між кадрами)
    out = raw.copy()
    for i in range(1, n):
        for j, (up, dn) in enumerate(((0.75, 0.55), (0.5, 0.5), (0.5, 0.5))):
            k = up if raw[i, j] > out[i - 1, j] else dn
            out[i, j] = out[i - 1, j] + (raw[i, j] - out[i - 1, j]) * k
    # змикання на м/б/п лишаємо різким, щоб губи справді стулялися
    for i in range(n):
        if raw[i, 0] < 0.02 and shape_at(words, i / fps) == SH["M"]:
            out[i, 0] = 0.0
    return [[round(float(a), 3) for a in row] for row in out]
