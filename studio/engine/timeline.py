"""Таймлайн епізоду: розкладка реплік, «живий» ритм пауз, огинаючі рота й віземи.
У timeline.py епізоду:
    from engine.timeline import build, save
    out, total = build(LINES)          # LINES із script_data.py
    T = {o["id"]: o for o in out}
    ev = [...]                         # звукові події, як раніше
    save(out, total, ev)

Ритм (раніше — однаковий GAP 0.18–0.22 с між будь-якими репліками, тому діалог звучав «рвано»
й механічно):
  * той самий персонаж продовжує думку      -> 0.12 с
  * інший персонаж відповідає               -> 0.28 с
  * після питання «?»                       -> +0.08 с (час на реакцію)
  * після «…»                               -> +0.15 с
  * line["gap"] задає паузу вручну (можна від'ємну — перебивання), line["pre"] додається як раніше."""
import json, wave
import numpy as np
from . import lipsync

FPS = 30
SR = 48000
GAP_SAME, GAP_SWITCH = 0.12, 0.28


def load(id_, d="tts"):
    w = wave.open(f"{d}/{id_}.wav")
    a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    w.close()
    idx = np.where(np.abs(a) > 0.01)[0]
    if len(idx) == 0:
        return a, 0.0, len(a) / SR
    return a, idx[0] / SR, idx[-1] / SR


def gap_between(prev, cur):
    if "gap" in cur:
        return cur["gap"]
    g = GAP_SAME if prev["sp"] == cur["sp"] else GAP_SWITCH
    end = prev["text"].rstrip(" »\"")
    if end.endswith("?"):
        g += 0.08
    elif end.endswith("…") or end.endswith("..."):
        g += 0.15
    elif end.endswith("!"):
        g += 0.04
    return g


def envelope(a):
    hop = SR // FPS
    n = len(a) // hop
    rms = np.sqrt(np.mean(a[:n * hop].reshape(n, hop) ** 2, axis=1)) if n else np.zeros(0)
    ref = np.percentile(rms[rms > 0.005], 90) if np.any(rms > 0.005) else 1
    return np.clip(rms / ref, 0, 1.2)


def build(lines, tts_dir="tts", tail=3.0, start=0.0):
    t = start
    out, prev = [], None
    for L in lines:
        a, lead, end_ = load(L["id"], tts_dir)
        if prev is not None:
            t += gap_between(prev, L)
        t += L.get("pre", 0.0)
        s = t
        off = s - lead
        words = json.load(open(f"{tts_dir}/{L['id']}.json"))
        env = envelope(a)
        vis = lipsync.track(words, env, FPS)
        wabs = [dict(w=x["w"], t=round(off + x["t"], 3), d=round(x["d"], 3)) for x in words]
        e = off + end_
        out.append(dict(L, start=round(s, 3), end=round(e, 3), off=round(off, 3), words=wabs,
                        env=[round(float(x), 3) for x in env], vis=vis))
        t = e
        prev = L
    return out, round(t + tail, 3)


def wt(out, id_, word, default=None):
    """час першого слова репліки, що починається на word"""
    T = {o["id"]: o for o in out}
    for w in T[id_]["words"]:
        if w["w"].lower().startswith(word.lower()):
            return w["t"]
    return T[id_]["start"] if default is None else default


def save(out, total, events, path="timeline.json"):
    json.dump(dict(fps=FPS, total=total, lines=out, events=events), open(path, "w"), ensure_ascii=False, indent=0)
    print("total", total)
    for o in out:
        print(o["id"], o["start"], o["end"])
