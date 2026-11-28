"""Compress long pauses inside each TTS line (>0.38 s -> 0.34 s), keep word timings in sync."""
import json, wave, sys, numpy as np
from script_data import LINES
SR = 48000; MAXP = 0.34; HOP = 480
ids = sys.argv[1:] or [l["id"] for l in LINES]
for id_ in ids:
    w = wave.open(f"tts/{id_}.wav"); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).copy(); w.close()
    x = a.astype(np.float32) / 32768
    n = len(x) // HOP
    loud = np.array([np.sqrt(np.mean(x[i*HOP:(i+1)*HOP]**2)) > 0.006 for i in range(n)])
    idx = np.where(loud)[0]
    if len(idx) == 0: continue
    cuts = []  # (start_sample, removed)
    i = idx[0]
    while i < idx[-1]:
        if not loud[i]:
            j = i
            while j < n and not loud[j]: j += 1
            dur = (j - i) * HOP / SR
            if dur > MAXP + 0.04:
                keep = int(MAXP * SR); s0 = i * HOP + keep // 2; rem = (j - i) * HOP - keep
                cuts.append((s0, rem))
            i = j
        else: i += 1
    if not cuts: continue
    out = []; pos = 0
    for s0, rem in cuts:
        out.append(a[pos:s0]); pos = s0 + rem
    out.append(a[pos:]); b = np.concatenate(out)
    w = wave.open(f"tts/{id_}.wav", "w"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(b.tobytes()); w.close()
    def m(t):
        sm = t * SR; sh = 0
        for s0, rem in cuts:
            if sm >= s0 + rem: sh += rem
            elif sm > s0: sh += sm - s0
        return (sm - sh) / SR
    ws = json.load(open(f"tts/{id_}.json"))
    for wd in ws:
        t1 = m(wd["t"] + wd["d"]); wd["t"] = round(m(wd["t"]), 3); wd["d"] = round(max(0.05, t1 - wd["t"]), 3)
    json.dump(ws, open(f"tts/{id_}.json", "w"), ensure_ascii=False)
    print(id_, "removed", round(sum(r for _, r in cuts) / SR, 2), "s")
