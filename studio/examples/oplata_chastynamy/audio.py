"""Synth music + sfx, mix with voices -> mix.wav (then loudnorm to -14 LUFS)."""
import json, wave
import numpy as np

SR = 48000
TL = json.load(open("timeline.json"))
N = int(TL["total"] * SR) + SR
rng = np.random.default_rng(3)
L = {l["id"]: l for l in TL["lines"]}


def env_adsr(n, a=0.005, r=0.3):
    t = np.arange(n) / SR
    e = np.minimum(1, t / a) * np.exp(-t / r)
    return e


def pluck(f, dur, r=0.25, harm=(1, 0.5, 0.25)):
    n = int(dur * SR); t = np.arange(n) / SR
    s = sum(h * np.sin(2 * np.pi * f * (i + 1) * t) for i, h in enumerate(harm))
    return s * env_adsr(n, 0.004, r)


def bell(f, dur):
    n = int(dur * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t / 0.15) + 0.2 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t / 0.08)
    return s * env_adsr(n, 0.003, 0.5)


def add(buf, sig, t, g=1.0):
    i = int(t * SR)
    if i < 0:
        sig = sig[-i:]; i = 0
    j = min(len(buf), i + len(sig))
    if j <= i:
        return
    buf[i:j] += sig[:j - i] * g


def hz(m):
    return 440 * 2 ** ((m - 69) / 12)


# ------------------------------------------------ music: легкий «магазинний» свінг, C major, 4/4, 116 bpm
music = np.zeros(N)
beat = 60 / 116
prog = [(36, [60, 64, 67]), (33, [60, 64, 69]), (41, [60, 65, 69]), (43, [59, 62, 67])]
mel = [76, None, 74, 72, 74, None, 76, 79, 77, None, 76, 74, 72, None, None, None,
       72, None, 74, 76, 77, None, 79, 77, 76, 74, None, 72, 74, None, None, None]
t = 0.0; bar = 0; mi = 0
while t < TL["total"]:
    root, ch = prog[bar % 4]
    add(music, pluck(hz(root), 0.9, 0.25, (1, 0.6, 0.3)), t, 0.45)
    add(music, pluck(hz(root + 7), 0.5, 0.2, (1, 0.6, 0.3)), t + 2 * beat, 0.35)
    for bb in (1, 3):
        for m in ch:
            add(music, pluck(hz(m), 0.3, 0.08, (1, 0.4, 0.2)), t + bb * beat + 0.06, 0.09)
    for bb in range(4):
        m = mel[mi % len(mel)]; mi += 1
        if m is not None and bar >= 1:
            add(music, pluck(hz(m), 0.45, 0.16, (1, 0.5, 0.3, 0.15)), t + bb * beat * (1.0 if bb % 2 == 0 else 1.08), 0.17)
    t += 4 * beat; bar += 1

# comic silence after the reveal line, back with the cat
gate = np.ones(N)
a_, b_ = int((L["l16"]["end"] + 0.05) * SR), int((L["l17"]["start"] + 0.2) * SR)
gate[a_:b_] = 0.2
a_, b_ = int((L["l12"]["start"] - 0.9) * SR), int((L["l12"]["end"] + 0.3) * SR)
gate[a_:b_] = 0.35                       # тривожна тиша під сповіщеннями банку
gate = np.convolve(gate, np.ones(int(0.05 * SR)) / int(0.05 * SR), mode="same")
music *= gate
fade = np.ones(N); fe = int((TL["total"] - 1.2) * SR); fade[fe:] = np.linspace(1, 0, N - fe)
music *= fade

# ------------------------------------------------ sfx
sfx = np.zeros(N)


def noise(dur):
    return rng.standard_normal(int(dur * SR))


def lowpass(x, a):
    y = np.zeros_like(x); acc = 0.0
    for i in range(len(x)):
        acc += a * (x[i] - acc); y[i] = acc
    return y


def whoosh(dur, up=True):
    n = noise(dur)
    tt = np.linspace(0, 1, len(n))
    e = np.sin(np.pi * tt) ** 2
    hp = n - lowpass(n, 0.05)
    return lowpass(hp, 0.25) * e


def thump(f0=90, dur=0.25):
    n = int(dur * SR); tt = np.arange(n) / SR
    f = f0 * np.exp(-tt * 6)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / 0.08) + 0.3 * lowpass(noise(dur), 0.1) * np.exp(-tt / 0.05)


def popsnd():
    n = int(0.18 * SR); tt = np.arange(n) / SR
    f = 900 * np.exp(-tt * 18) + 200
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / 0.06)


def hoot():
    out = np.zeros(int(1.0 * SR))
    for st, d in ((0, 0.35), (0.45, 0.45)):
        n = int(d * SR); tt = np.arange(n) / SR
        f = 420 * (1 + 0.02 * np.sin(2 * np.pi * 6 * tt)) * (1 - 0.08 * tt / d)
        s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * tt / d) ** 1.5
        out[int(st * SR):int(st * SR) + n] += s
    return out


def shimmer():
    out = np.zeros(int(1.6 * SR))
    for i, m in enumerate((81, 84, 88, 91, 93)):
        b_ = bell(hz(m), 1.0)
        add(out, b_, i * 0.09, 0.5)
    return out


def sting():
    out = np.zeros(int(1.2 * SR))
    for m in (38, 45, 50, 53):
        n = int(1.0 * SR); tt = np.arange(n) / SR
        s = np.sign(np.sin(2 * np.pi * hz(m) * tt)) * 0.3 + np.sin(2 * np.pi * hz(m) * tt)
        add(out, lowpass(s, 0.08) * np.exp(-tt / 0.35), 0, 0.5)
    return out


def cricket():
    out = np.zeros(int(1.0 * SR))
    for c in range(3):
        n = int(0.09 * SR); tt = np.arange(n) / SR
        s = np.sin(2 * np.pi * 4300 * tt) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 60 * tt))) * np.sin(np.pi * tt / 0.09)
        add(out, s, c * 0.32, 1)
    return out


def swap():
    out = np.zeros(int(0.7 * SR))
    add(out, popsnd(), 0, 0.8)
    for i, m in enumerate((84, 88, 91)):
        add(out, bell(hz(m), 0.6), 0.05 + i * 0.06, 0.4)
    return out


def register():
    out = np.zeros(int(1.2 * SR))
    for i in range(4):
        add(out, thump(300, 0.06), i * 0.07, 0.4)
    add(out, bell(hz(96), 1.0), 0.35, 1.0); add(out, bell(hz(100), 0.8), 0.38, 0.6)
    return out


def unroll():
    n = noise(1.0); tt = np.linspace(0, 1, len(n))
    return (n - lowpass(n, 0.2)) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 28 * tt))) * np.exp(-tt * 1.5)


def ring():
    out = np.zeros(int(1.3 * SR))
    for k in range(2):
        for i in range(8):
            n = int(0.05 * SR); tt = np.arange(n) / SR
            f = 1300 if i % 2 == 0 else 1650
            add(out, np.sin(2 * np.pi * f * tt) * np.hanning(n), k * 0.65 + i * 0.05, 0.8)
    return out


def ping():
    out = np.zeros(int(0.6 * SR))
    add(out, bell(hz(88), 0.4), 0, 0.8); add(out, bell(hz(93), 0.4), 0.09, 0.8)
    return out


def hang():
    out = np.zeros(int(1.0 * SR))
    for i in range(3):
        n = int(0.16 * SR); tt = np.arange(n) / SR
        add(out, np.sin(2 * np.pi * 425 * tt) * np.minimum(1, np.minimum(tt, tt[::-1]) * 200), i * 0.3, 0.7)
    return out


def tweet():
    out = np.zeros(int(0.8 * SR))
    for st in (0, 0.18, 0.4):
        n = int(0.1 * SR); tt = np.arange(n) / SR
        f = 3000 + 1800 * tt / 0.1
        add(out, np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * tt / 0.1), st, 1)
    return out


def ding():
    out = np.zeros(int(0.9 * SR))
    add(out, bell(hz(91), 0.6), 0, 0.9); add(out, bell(hz(96), 0.7), 0.1, 0.9)
    return out


def buzz():
    n = int(0.28 * SR); tt = np.arange(n) / SR
    return np.sign(np.sin(2 * np.pi * 170 * tt)) * 0.5 * (0.6 + 0.4 * np.sin(2 * np.pi * 30 * tt)) * np.minimum(1, np.minimum(tt, tt[::-1]) * 60)


def error():
    out = np.zeros(int(0.7 * SR))
    for i, f in enumerate((330, 247)):
        n = int(0.22 * SR); tt = np.arange(n) / SR
        add(out, np.sign(np.sin(2 * np.pi * f * tt)) * 0.4 * np.minimum(1, np.minimum(tt, tt[::-1]) * 80), i * 0.24, 1)
    return out


def marker():
    n = noise(0.3); tt = np.linspace(0, 1, len(n))
    return (n - lowpass(n, 0.5)) * np.sin(np.pi * tt) * (0.5 + 0.5 * np.sin(2 * np.pi * 40 * tt))


def purr():
    n = lowpass(noise(1.4), 0.03); tt = np.linspace(0, 1, len(n))
    return n * (0.5 + 0.5 * np.sin(2 * np.pi * 24 * tt * 1.4)) * np.sin(np.pi * tt)


GAIN = dict(swap=0.55, register=0.5, unroll=0.45, bird=0.12, card=0.5, swish=0.45, dig=0.9, toss=0.4, leap=0.5, pop=0.9, thud=0.7, owl=0.25, shimmer=0.35,
            sting=0.55, ring=0.35, ping=0.45, hang=0.35, ding=0.45, buzz=0.3, error=0.35, marker=0.25, purr=0.35, cricket=0.15, pop_ui=0.5, scream=0.0)
for e in TL["events"]:
    s = e["s"]
    sig = {"card": lambda: whoosh(0.45), "swish": lambda: whoosh(0.22), "dig": lambda: thump(70, 0.3),
           "toss": lambda: whoosh(0.35), "leap": lambda: whoosh(0.3), "pop": popsnd, "thud": lambda: thump(120, 0.2),
           "owl": hoot, "shimmer": shimmer, "sting": sting, "cricket": cricket, "pop_ui": popsnd,
           "scream": lambda: np.zeros(10), "swap": swap, "register": register, "unroll": unroll, "bird": tweet, "ring": ring, "ping": ping, "hang": hang, "ding": ding, "buzz": buzz, "error": error, "marker": marker, "purr": purr}[s]()
    sig = sig / (np.max(np.abs(sig)) + 1e-9)
    add(sfx, sig, e["t"], GAIN[s])

# ambience: soft wind + distant birds
amb = lowpass(noise(TL["total"] + 1), 0.01)
amb = amb[:N] if len(amb) >= N else np.pad(amb, (0, N - len(amb)))
amb = amb / np.max(np.abs(amb)) * 0.03

# ------------------------------------------------ voices
vox = np.zeros(N)
for l in TL["lines"]:
    w = wave.open(f"tts/{l['id']}.wav")
    a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64) / 32768
    if False:  # scream: add echo
        e = np.zeros(len(a) + int(0.9 * SR)); e[:len(a)] += a
        for k_, g in ((0.18, 0.45), (0.36, 0.25), (0.54, 0.12)):
            e[int(k_ * SR):int(k_ * SR) + len(a)] += a * g
        a = e * 1.1
    add(vox, a, l["off"], 1.0)

from voice.mixdown import duck as sidechain
music *= sidechain(vox, SR, 0.45)
mix = vox * 1.0 + music * 0.55 + sfx * 0.6 + amb
mix = mix[:int(TL["total"] * SR)]
mix /= max(1.0, np.max(np.abs(mix)) / 0.95)
with wave.open("mix_raw.wav", "w") as f:
    f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR)
    f.writeframes((mix * 32767).astype(np.int16).tobytes())
print("ok", len(mix) / SR)
