"""«Життя» персонажів: кліпання, рух голови під мову, реакції слухачів, ходьба.
Раніше в кожному епізоді:
  * кліпання строго кожні 3.7 с і миттєве (0.1 -> 1.0) — помітно «механічне»;
  * голова нерухома під час мови, слухачі застиглі, погляд задавався вручну на кожну репліку;
  * walk = 1/0 (ривок на старті й зупинці кроку).
Використання в render.py:
    from engine.life import Life
    LF = Life(TL["lines"], pos={"S": 640, "N": 300, "M": 880})
    st = dict(...); LF.apply("N", st, t)   # доповнить mouth/vis, blink, tilt, bob, brow, look (якщо не задано)
"""
import math, random
from .gfx import clamp, smooth, noise1


class Life:
    def __init__(self, lines, fps=30, pos=None, seed=7):
        self.lines = lines
        self.fps = fps
        self.pos = dict(pos or {})
        self.blinks = {}
        rng = random.Random(seed)
        total = (lines[-1]["end"] + 10) if lines else 120
        for who in ("S", "N", "M", "X", "Y", "Z"):
            ts, t = [], rng.uniform(0.4, 2.0)
            while t < total:
                ts.append(t)
                if rng.random() < 0.15:               # подвійне кліпання
                    ts.append(t + 0.32)
                t += rng.uniform(2.2, 5.6)
            self.blinks[who] = ts
        # наголошені моменти мови: початок довгих/виділених слів -> кивок головою
        self.beats = {}
        for L in lines:
            b = self.beats.setdefault(L["sp"], [])
            for i, w in enumerate(L["words"]):
                ww = w["w"].strip("!?.,…«»—:;")
                if len(ww) >= 6 or w["w"].endswith("!") or i == 0:
                    b.append((w["t"], 1.0 if (w["w"].endswith("!") or len(ww) >= 8) else 0.6))

    # ---------------------------------------------------------------- speech
    def speaking(self, t):
        for L in self.lines:
            i = int((t - L["off"]) * self.fps)
            if 0 <= i < len(L["env"]):
                return L, i
        return None, -1

    def speaker(self, t, pad=0.15):
        for L in self.lines:
            if L["start"] - pad <= t < L["end"] + pad:
                return L["sp"]
        return None

    def mouth(self, who, t):
        """-> (open, wide, round); (0, .1, 0) якщо мовчить"""
        L, i = self.speaking(t)
        if L and L["sp"] == who:
            if "vis" in L:
                return tuple(L["vis"][i])
            return (L["env"][i], 0.2, 0.0)
        return (0.0, 0.1, 0.0)

    def talking(self, who, t):
        L, _ = self.speaking(t)
        return bool(L and L["sp"] == who and L["start"] - 0.05 <= t <= L["end"] + 0.05)

    # ---------------------------------------------------------------- face
    def blink(self, who, t):
        """1 = відкрите, ~0.05 = закрите; змикання 70 мс, розмикання 110 мс"""
        v = 1.0
        for b in self.blinks.get(who, ()):
            d = t - b
            if -0.0 <= d < 0.07:
                v = min(v, 1 - 0.95 * smooth(d / 0.07))
            elif 0.07 <= d < 0.10:
                v = min(v, 0.05)
            elif 0.10 <= d < 0.21:
                v = min(v, 0.05 + 0.95 * smooth((d - 0.10) / 0.11))
            elif d < 0:
                break
        return v

    def nod(self, who, t):
        """затухаючий «пружинний» кивок на наголошених словах (градуси, + вниз)"""
        s = 0.0
        for tb, k in self.beats.get(who, ()):
            d = t - tb + 0.05
            if 0 <= d < 0.6:
                s += k * math.sin(d * 14) * math.exp(-d * 6)
            elif d < 0:
                break
        return s * 3.2

    def listen_nod(self, who, t):
        """слухач ледь киває наприкінці чужих фраз"""
        s = 0.0
        for L in self.lines:
            if L["sp"] != who and -0.1 <= t - L["end"] < 0.7:
                d = t - L["end"] + 0.1
                s += math.sin(d * 9) * math.exp(-d * 4) * 2.0
        return s

    def look_to_speaker(self, who, t):
        sp = self.speaker(t)
        if sp and sp != who and sp in self.pos and who in self.pos:
            dx = self.pos[sp] - self.pos[who]
            return clamp(dx / 250, -1, 1)
        return None

    # ---------------------------------------------------------------- body
    @staticmethod
    def walk_amount(track, t, full=220.0):
        """плавна 0..1 залежно від швидкості переміщення (замість 1/0)"""
        return smooth(track.speed(t) / full)

    def apply(self, who, st, t, seed=0.0):
        """Доповнює стан персонажа живою анімацією. Значення, задані сценою, мають пріоритет;
        кивки й «дихання» голови ДОДАЮТЬСЯ до заданого tilt."""
        o, w, r = self.mouth(who, t)
        st.setdefault("mouth", o)
        st.setdefault("mwide", w)
        st.setdefault("mround", r)
        st.setdefault("blink", self.blink(who, t))
        talking = self.talking(who, t)
        idle = noise1(t * 0.6, seed + sum(map(ord, who)) % 7) * 1.4
        st["tilt"] = st.get("tilt", 0) + idle + (self.nod(who, t) if talking else self.listen_nod(who, t))
        st["bob"] = st.get("bob", 0) + (self.nod(who, t) * 1.6 if talking else 0)
        if talking and "brow" not in st:
            st["brow"] = 0.25 + 0.35 * clamp(self.nod(who, t) / 3.2)
        if "look" not in st:
            lk = self.look_to_speaker(who, t)
            st["look"] = lk if lk is not None else noise1(t * 0.3, seed + 3) * 0.4
        return st
