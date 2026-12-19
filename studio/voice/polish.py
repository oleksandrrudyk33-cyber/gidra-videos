"""Чистовий звук реплік: tts/raw/<id>.wav -> tts/<id>.wav (+ узгоджені tts/<id>.json).
Запуск у теці епізоду після tts.py (і tune.py):  python3 <studio>/voice/polish.py

Що робить (раніше кожен епізод мав свій squeeze.py або нічого):
  1. Зрізає тишу на початку й кінці до 40 мс (раніше timeline.py вгадував початок порогом 0.01).
  2. Стискає довгі паузи всередині репліки (>0.42 с -> 0.34 с) — рівніший ритм, без «провалів».
  3. Фільтр голосу: зріз гулу < 80 Гц, легка присутність +2 дБ на 3.2 кГц, м'який компресор.
  4. Вирівнює гучність усіх реплік до однакової (активний RMS −19 dBFS, пік ≤ −1.5 dBFS):
     Поліна й Остап більше не «стрибають» за гучністю між репліками.
  5. Фейди 8 мс на краях (без клацань).
Таймінги слів у JSON перераховуються під усі зрізи, тож губи й субтитри лишаються синхронними."""
import json, os, subprocess, sys
import numpy as np
sys.path.insert(0, os.getcwd())
from script_data import LINES

SR = 48000
HOP = 240                  # 5 мс
PAD = 0.04
MAXP, MINCUT = 0.34, 0.42
TARGET_RMS = 10 ** (-19 / 20)
PEAK = 10 ** (-1.5 / 20)
FILTER = ("highpass=f=80:p=2,equalizer=f=3200:t=q:w=1.2:g=2,"
          "acompressor=threshold=-22dB:ratio=2.2:attack=6:release=90:makeup=1")


def read(path, filt=None):
    cmd = ["ffmpeg", "-v", "error", "-i", path] + (["-af", filt] if filt else []) + ["-f", "f32le", "-ac", "1", "-ar", str(SR), "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).copy()


def write(path, x):
    y = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    import wave
    w = wave.open(path, "w"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(y.tobytes()); w.close()


def frames_rms(x):
    n = len(x) // HOP
    return np.sqrt(np.mean(x[:n * HOP].reshape(n, HOP) ** 2, axis=1) + 1e-12)


def ensure_raw(id_):
    """старий епізод (tts/<id>.* без tts/raw): переносимо сирі файли в tts/raw один раз"""
    import shutil
    os.makedirs("tts/raw", exist_ok=True)
    for ext in ("wav", "json", "mp3"):
        src, dst = f"tts/{id_}.{ext}", f"tts/raw/{id_}.{ext}"
        if not os.path.exists(dst) and os.path.exists(src):
            shutil.copy(src, dst)


def polish(id_):
    ensure_raw(id_)
    raw = f"tts/raw/{id_}.wav"
    x = read(raw, FILTER)
    r = frames_rms(x)
    thr = max(0.004, np.percentile(r, 95) * 0.06)
    loud = r > thr
    idx = np.where(loud)[0]
    if len(idx) == 0:
        return None
    # segments to keep: [(src_start, src_end)] in samples
    a0 = max(0, idx[0] * HOP - int(PAD * SR))
    a1 = min(len(x), (idx[-1] + 1) * HOP + int(PAD * SR))
    keep, cur = [], a0
    i = idx[0]
    while i <= idx[-1]:
        if not loud[i]:
            j = i
            while j <= idx[-1] and not loud[j]:
                j += 1
            dur = (j - i) * HOP / SR
            if dur > MINCUT:
                mid = int(MAXP * SR / 2)
                keep.append((cur, i * HOP + mid)); cur = j * HOP - mid
            i = j
        else:
            i += 1
    keep.append((cur, a1))
    y = np.concatenate([x[s:e] for s, e in keep])
    # gain: active RMS -> target, peak cap
    ry = frames_rms(y)
    act = ry[ry > thr]
    g = TARGET_RMS / (np.sqrt(np.mean(act ** 2)) if len(act) else 1)
    g = min(g, PEAK / (np.max(np.abs(y)) + 1e-9))
    y = y * g
    f = int(0.008 * SR)
    y[:f] *= np.linspace(0, 1, f); y[-f:] *= np.linspace(1, 0, f)
    write(f"tts/{id_}.wav", y)

    def m(t):                      # source time -> new time
        s = t * SR; acc = 0
        for ks, ke in keep:
            if s < ks:
                return acc / SR
            if s <= ke:
                return (acc + s - ks) / SR
            acc += ke - ks
        return acc / SR
    words = json.load(open(f"tts/raw/{id_}.json"))
    for w in words:
        t1 = m(w["t"] + w["d"]); w["t"] = round(m(w["t"]), 3); w["d"] = round(max(0.05, t1 - w["t"]), 3)
    json.dump(words, open(f"tts/{id_}.json", "w"), ensure_ascii=False)
    return len(x) / SR, len(y) / SR, 20 * np.log10(g + 1e-9)


if __name__ == "__main__":
    ids = sys.argv[1:] or [L["id"] for L in LINES]
    tot0 = tot1 = 0
    for id_ in ids:
        r = polish(id_)
        if r:
            tot0 += r[0]; tot1 += r[1]
            print(f"{id_}: {r[0]:.2f} -> {r[1]:.2f} с, підсилення {r[2]:+.1f} дБ")
    print(f"разом {tot0:.1f} -> {tot1:.1f} с")
