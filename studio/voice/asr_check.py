"""Перевірка озвучки: розпізнає кожну репліку (faster-whisper medium) і порівнює з текстом.
Запуск у теці епізоду:  python3 <studio>/voice/asr_check.py [tts_dir]  -> asr_report.txt, asr_summary.json
Звіт (з 28.11.2026) показує:
  * raw WER   — стара метрика (для порівняння з попередніми збірками);
  * clean WER — без шуму оформлення (числа цифрами, й/і, злиття слів) = те, що реально чути;
  * КРИТИЧНО  — голос прочитав «м'який знак»/«наголос» (зламаний знак наголосу);
  * темп      — складів/с активного мовлення; > 6.8 означає, що голос ковтає склади;
  * слова без наголосу у словнику (stress_uk.txt), які варто перевірити на слух."""
import json, os, sys
sys.path.insert(0, os.getcwd()); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from script_data import LINES
import asr_metrics, stress, whisper_util as wu

FAST = 6.8
D = sys.argv[1] if len(sys.argv) > 1 else "tts"
R = [0, 0]; C = [0, 0]; crit = []; fast = []; rep = []; miss = set(); rates = []
for L in LINES:
    f = f"{D}/{L['id']}.wav"
    hyp = wu.transcribe(f)
    r = asr_metrics.compare(L["text"], hyp)
    rate = wu.speech_rate(L["text"], f); rates.append(rate)
    R[0] += r["raw"][0]; R[1] += r["raw"][1]; C[0] += r["clean"][0]; C[1] += r["clean"][1]
    tag = "OK " if not r["clean"][2] else "ERR"
    if r["critical"]:
        tag = "КРИТИЧНО"; crit.append(L["id"])
    if rate > FAST:
        fast.append(L["id"])
    s = f"{L['id']} {tag} | {L['text']}\n      ASR: {hyp}\n      темп {rate:.1f} скл/с" + (" (ШВИДКО)" if rate > FAST else "")
    s += "".join(f"\n      {o}: «{x}» → «{y}»" for o, x, y in r["clean"][2])
    noise = len(r["raw"][2]) - len(r["clean"][2])
    if noise > 0:
        s += f"\n      (+{noise} розбіжн. оформлення: числа/й-і/злиття, не на слух)"
    rep.append(s)
    for op, x, y in r["clean"][2]:          # лише слова з помилками: їх варто перевірити на слух
        miss.update(stress.missing(x))
summ = dict(raw_wer=round(R[0] / max(R[1], 1), 4), clean_wer=round(C[0] / max(C[1], 1), 4), raw=R, clean=C,
            critical=crit, fast=fast, mean_rate=round(sum(rates) / len(rates), 2))
rep.append(f"\nraw WER ≈ {summ['raw_wer']:.1%} ({R[0]}/{R[1]})  |  clean WER ≈ {summ['clean_wer']:.1%} ({C[0]}/{C[1]})"
           f"  |  критичних: {len(crit)}  |  середній темп {summ['mean_rate']} скл/с, швидких реплік: {len(fast)}")
if miss:
    rep.append("Слова з помилками, яких немає в stress_uk.txt (перевір наголос на слух, додай за потреби):\n  " + " ".join(sorted(miss)))
open("asr_report.txt", "w").write("\n".join(rep))
json.dump(summ, open("asr_summary.json", "w"), ensure_ascii=False, indent=1)
print(rep[-2] if miss else rep[-1])
