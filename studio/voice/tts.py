"""Спільна озвучка Edge TTS для всіх епізодів. Запуск у теці епізоду:  python3 <studio>/voice/tts.py [id ...]
Читає script_data.py (LINES, VOICES). Для кожної репліки бере line["say"] (якщо є) або line["text"].
Нове (28.11.2026):
  * кеш: репліка перезаписується лише коли змінилися say/голос/темп (tts/meta.json); `--force` = усі;
  * 4 запити паралельно, повтори з паузою;
  * захист наголосів: U+0301 після ї/й/ь/приголосної прибирається (голос тоді читає «м'який знак»),
    про що пишеться попередження;
  * line["rate"] / line["pitch"] перекривають голос для однієї репліки (напр. повільніше для складної фрази);
  * темп-контроль: якщо репліка вийшла швидшою за 7.0 складів/с активного мовлення (голос ковтає
    короткі слова: «до ялинки» -> «дуялинки»), її перезаписано на 5 % повільніше (лише цю репліку);
  * сирий звук у tts/raw/<id>.wav, далі polish.py робить чистовий tts/<id>.wav."""
import asyncio, hashlib, json, os, subprocess, sys
sys.path.insert(0, os.getcwd()); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edge_tts
import stress
import numpy as np
from script_data import LINES, VOICES

PROXY = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
os.makedirs("tts/raw", exist_ok=True)
META_F = "tts/meta.json"
META = json.load(open(META_F)) if os.path.exists(META_F) else {}


FAST = 7.0
VOWELS = "аеєиіїоуюяАЕЄИІЇОУЮЯ"


def pace(text, wav):
    """складів за секунду активного мовлення"""
    import wave
    w = wave.open(wav); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768; w.close()
    hop = 480; n = len(x) // hop
    r = np.sqrt(np.mean(x[:n * hop].reshape(n, hop) ** 2, axis=1))
    act = (r > max(0.006, np.percentile(r, 95) * 0.08)).sum() * hop / 48000
    return sum(c in VOWELS for c in text) / max(act, 0.3)


def voice_of(L):
    v = dict(VOICES[L["sp"]])
    for k in ("rate", "pitch", "voice"):
        if k in L:
            v[k] = L[k]
    return v


def key_of(L):
    v = voice_of(L)
    return hashlib.md5(json.dumps([stress.guard(L.get("say", L["text"]))[0], v], ensure_ascii=False).encode()).hexdigest()


async def synth(say, v, mp3):
    c = edge_tts.Communicate(say, v["voice"], rate=v["rate"], pitch=v["pitch"], boundary="WordBoundary", proxy=PROXY)
    audio, words = bytearray(), []
    async for ch in c.stream():
        if ch["type"] == "audio":
            audio += ch["data"]
        elif ch["type"] == "WordBoundary":
            words.append(dict(t=round(ch["offset"] / 1e7, 3), d=round(ch["duration"] / 1e7, 3),
                              w=stress.strip(ch["text"]).replace("ʼ", "'")))
    if not audio:
        raise RuntimeError("empty audio")
    open(mp3, "wb").write(audio)
    return words


async def one(L, sem):
    say, warn = stress.guard(L.get("say", L["text"]))
    for w in warn:
        print(f"  ! {L['id']}: прибрано наголос у «{w}» (небезпечна позиція)")
    v = voice_of(L)
    base = f"tts/raw/{L['id']}"
    async with sem:
        for attempt in range(5):
            try:
                words = await synth(say, v, base + ".mp3")
                break
            except Exception as e:
                print("  retry", L["id"], e)
                await asyncio.sleep(2 * (attempt + 1))
        else:
            raise SystemExit(f"TTS failed for {L['id']}")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", base + ".mp3", "-ar", "48000", "-ac", "1", base + ".wav"], check=True)
    rate = pace(L["text"], base + ".wav")
    if rate > FAST and "rate" not in L and not L.get("fast_ok"):
        v2 = dict(v, rate=f"{int(v['rate'].rstrip('%')) - 5:+d}%")
        async with sem:
            try:
                words = await synth(say, v2, base + ".mp3")
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", base + ".mp3", "-ar", "48000", "-ac", "1", base + ".wav"], check=True)
                print(f"  ~ {L['id']}: темп {rate:.1f} скл/с -> перезапис з rate {v2['rate']} ({pace(L['text'], base + '.wav'):.1f})")
            except Exception as e:
                print("  pace retry failed", L["id"], e)
    json.dump(words, open(base + ".json", "w"), ensure_ascii=False)
    META[L["id"]] = key_of(L)
    print(L["id"], len(words), "слів")


async def main():
    force = "--force" in sys.argv
    ids = [a for a in sys.argv[1:] if not a.startswith("--")]
    todo = [L for L in LINES if (not ids or L["id"] in ids)
            and (force or ids or META.get(L["id"]) != key_of(L) or not os.path.exists(f"tts/raw/{L['id']}.wav"))]
    sem = asyncio.Semaphore(4)
    await asyncio.gather(*(one(L, sem) for L in todo))
    json.dump(META, open(META_F, "w"), ensure_ascii=False, indent=0)
    print(f"готово: {len(todo)} нових/змінених із {len(LINES)}")

if __name__ == "__main__":
    asyncio.run(main())
