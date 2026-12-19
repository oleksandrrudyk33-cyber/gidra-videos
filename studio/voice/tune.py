"""Автопідбір вимови. Запуск у теці епізоду після tts.py:  python3 <studio>/voice/tune.py [id ...]
Для кожної репліки з помилками розпізнавання (clean-метрика, див. asr_metrics.py) пробує варіанти й
бере той, що розпізнається найточніше. Переписує tts/raw/<id>.*, пише рядок `say`/`rate` у tune_log.txt
(їх варто перенести в script_data.py, щоб наступна збірка одразу була правильною).

Що змінилося 28.11.2026 (за аналізом 19 звітів ASR):
  * оцінка за clean-метрикою: «1605» замість «тисяча шістсот п'ятий» більше не вважається помилкою,
    тож tune не «лікує» те, що на слух правильне;
  * варіант, після якого голос каже «м'який знак»/«наголос», отримує 0 балів і ніколи не вибирається;
  * наголос ставиться лише безпечно (stress.mark_safe): не на ї, не перед хвостом «-ть/-ць»;
  * нові варіанти: повільніший темп репліки (−6 %), кома після початкової частки «А/І/Ну/То»,
    кома перед «злиплим» словом («як я з мисками» -> «як я, з мисками»)
    (Whisper і слухач чули «акін», «адешторт», «ацрл»), наголос на сусідньому слові;
  * при рівних балах перевага варіанту з меншою кількістю змін (менше знаків наголосу)."""
import asyncio, json, os, re, subprocess, sys
sys.path.insert(0, os.getcwd()); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edge_tts
import stress, asr_metrics, whisper_util as wu
from script_data import LINES, VOICES

PROXY = os.environ.get("HTTPS_PROXY")
W = r"(?<![а-яіїєґ'])"; WE = r"(?![а-яіїєґ'])"


def slower(rate, by=6):
    v = int(rate.replace("%", "")) - by
    return f"{v:+d}%"


async def synth(say, v, base):
    c = edge_tts.Communicate(say, v["voice"], rate=v["rate"], pitch=v["pitch"], boundary="WordBoundary", proxy=PROXY)
    audio, words = bytearray(), []
    async for ch in c.stream():
        if ch["type"] == "audio":
            audio += ch["data"]
        elif ch["type"] == "WordBoundary":
            words.append(dict(t=round(ch["offset"] / 1e7, 3), d=round(ch["duration"] / 1e7, 3),
                              w=stress.strip(ch["text"]).replace("ʼ", "'")))
    open(base + ".mp3", "wb").write(audio)
    return words


def mark_word(text, w):
    return re.sub(rf"(?i){W}{re.escape(w)}{WE}", lambda m: stress.mark_safe(m.group(0)), text)


def variants(text, bad, rate):
    """-> [(say, rate, cost)]"""
    out = []
    words = re.findall(r"[а-яіїєґ']+", stress.strip(text).lower())
    for w in bad:
        mk = mark_word(text, w)
        if mk != text:
            out.append((mk, rate, 1))
        if w in words:                                  # сусіднє слово теж буває винне (злиття)
            i = words.index(w)
            for j in (i - 1, i + 1):
                if 0 <= j < len(words):
                    mk2 = mark_word(mk, words[j])
                    if mk2 != mk:
                        out.append((mk2, rate, 2))
    allm = text
    for w in bad:
        allm = mark_word(allm, w)
    out.append((allm, rate, len(bad)))
    out.append((text, slower(rate), 1))                  # повільніше
    out.append((allm, slower(rate), len(bad) + 1))
    for w in bad:                                       # мікропауза перед словом, яке «злиплося» з коротким сусідом
        cm = re.sub(rf"(?i)(?<![,.!?…—])\s+({W}{re.escape(w)}{WE})", r", \1", text, count=1)
        if cm != text:
            out.append((cm, rate, 1))
    c = re.sub(r"(^|[.!?…]\s+)(А|І|Ну|То|Ой|Так)\s+(?=[А-ЯІЇЄҐа-яіїєґ])", r"\1\2, ", text)
    if c != text:
        out.append((c, rate, 1))                           # кома після частки
    out.append((text.replace("'", "ʼ"), rate, 1))
    out.append((re.sub(r"\s—\s", ", ", text), rate, 1))
    seen, res = set(), []
    for s, r, k in out:
        if (s, r) not in seen and not (s == text and r == rate):
            seen.add((s, r)); res.append((s, r, k))
    return res


RAW = "tts/raw" if os.path.isdir("tts/raw") else "tts"     # сумісність зі старими епізодами (без tts/raw)


async def main():
    ids = sys.argv[1:]
    os.makedirs("tts/tune", exist_ok=True)
    log = []
    for L in LINES:
        if ids and L["id"] not in ids:
            continue
        v = dict(VOICES[L["sp"]]); v.update({k: L[k] for k in ("rate", "pitch", "voice") if k in L})
        cur = f"{RAW}/{L['id']}.wav"
        hyp = wu.transcribe(cur)
        s0 = asr_metrics.score(L["text"], hyp)
        if s0 >= 0.999:
            continue
        r = asr_metrics.compare(L["text"], hyp)
        bad = []
        for op, x, y in r["clean"][2]:
            bad += [w for w in x.split() if not w.isdigit()]
        say0 = L.get("say", L["text"])
        best = (s0, 0, say0, v["rate"], None, hyp)
        for k, (say, rate, cost) in enumerate(variants(say0, bad, v["rate"])):
            base = f"tts/tune/{L['id']}_{k}"
            vv = dict(v, rate=rate)
            for attempt in range(3):
                try:
                    words = await synth(say, vv, base); break
                except Exception:
                    await asyncio.sleep(2)
            else:
                continue
            h = wu.transcribe(base + ".mp3")
            s = asr_metrics.score(L["text"], h)
            if s > best[0] + 0.02 or (s >= best[0] - 1e-9 and best[4] is not None and cost < best[1] and s > s0):
                best = (s, cost, say, rate, (base, words), h)
        line = f"{L['id']} {s0:.2f} -> {best[0]:.2f}"
        if best[4]:
            base, words = best[4]
            os.replace(base + ".mp3", f"{RAW}/{L['id']}.mp3")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{RAW}/{L['id']}.mp3", "-ar", "48000", "-ac", "1",
                            f"{RAW}/{L['id']}.wav"], check=True)
            json.dump(words, open(f"{RAW}/{L['id']}.json", "w"), ensure_ascii=False)
            line += f" | say={best[2]!r}" + (f" rate={best[3]!r}" if best[3] != v["rate"] else "")
        else:
            line += " | без змін"
        line += f"\n      ASR: {best[5]}"
        log.append(line); print(line)
    open("tune_log.txt", "w").write("\n".join(log))

if __name__ == "__main__":
    asyncio.run(main())
