"""Порівняння тексту репліки з розпізнаванням Whisper.
Дві метрики:
  raw   — як раніше (asr_check.py до 28.11.2026): кожна різниця слів = помилка.
  clean — без «шуму оформлення», якого слухач не чує:
          * числа словами vs цифрами («тисяча шістсот п'ятий» = «1605», «35-му» = «тридцять п'ятому»);
          * «й» = «і», «у» = «в» (милозвучність, на слух те саме);
          * злиття/розрив слів з тими самими літерами («на горі» = «нагорі», «виду в» = «видув»);
          * російські літери у виводі Whisper (ы, э, ё, ъ) зводяться до українських.
Усе інше (троянди→троянде, кульки→кульке, відро→ведро) лишається помилкою, бо це чути.
Окремо ловить КРИТИЧНІ артефакти TTS: голос промовив «м'який знак», «наголос», «апостроф»
(так буває, коли U+0301 стоїть не там)."""
import difflib, re
try:
    from . import numbers_uk
except ImportError:
    import numbers_uk

ACUTE = "́"
_RU = str.maketrans({"ы": "и", "э": "е", "ё": "е", "ъ": "'"})
_SUFFIX = {"го", "му", "ий", "й", "х", "ти", "ми", "ої", "ого", "ому", "а", "е", "і", "ій", "у", "ю", "ім", "ий", "ри", "ти"}
CRIT = re.compile(r"м'як\w* знак|наголос|апостроф|акут", re.I)
TOK = re.compile(r"[а-яіїєґыэёъ']+|\d+|%")


def tokens(s):
    s = s.replace(ACUTE, "").lower().replace("’", "'").replace("ʼ", "'").replace("`", "'")
    return TOK.findall(s)


def raw_norm(s):
    s = s.replace(ACUTE, "").lower().replace("’", "'")
    return re.findall(r"[а-яіїєґ']+|\d+", s)


def clean_norm(s):
    t = [w.translate(_RU) for w in tokens(s)]
    out = []
    for w in t:
        if w == "%":
            out.append("відсот"); continue
        if w.startswith("відсот"):
            w = "відсот"
        if out and out[-1].isdigit() and w in _SUFFIX:   # «35-му», «20-х», «6 го»
            continue
        out.append({"й": "і", "у": "в"}.get(w, w))
    out = numbers_uk.to_digits(out)
    return [{"й": "і", "у": "в"}.get(w, w) for w in out]


def _diff(a, b, lenient):
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    errs, n = [], 0
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            continue
        x, y = " ".join(a[i1:i2]), " ".join(b[j1:j2])
        if lenient and x.replace(" ", "") == y.replace(" ", ""):
            continue
        errs.append((op, x, y)); n += max(i2 - i1, j2 - j1)
    return n, errs


def compare(text, hyp):
    """-> dict(raw=(errors, words, list), clean=(errors, words, list), critical=[...])"""
    a, b = raw_norm(text), raw_norm(hyp)
    rn, rerr = _diff(a, b, False)
    ca, cb = clean_norm(text), clean_norm(hyp)
    cn, cerr = _diff(ca, cb, True)
    return dict(raw=(rn, len(a), rerr), clean=(cn, len(ca), cerr), critical=CRIT.findall(hyp.lower().replace("’", "'")))


def score(text, hyp):
    """0..1, 1 = збіг (для tune.py). Критичний артефакт = 0."""
    r = compare(text, hyp)
    if r["critical"]:
        return 0.0
    n, tot, _ = r["clean"]
    return max(0.0, 1 - n / max(tot, 1))


def rescore_report(path):
    """Перераховує старий asr_report*.txt новою метрикою (аудіо не потрібне)."""
    lines = open(path, encoding="utf-8").read().split("\n")
    R = [0, 0]; C = [0, 0]; crit = 0
    for i, l in enumerate(lines):
        m = re.match(r"^(l\w+) (OK |ERR) \| (.*)$", l)
        if m and i + 1 < len(lines) and lines[i + 1].strip().startswith("ASR:"):
            hyp = lines[i + 1].strip()[4:].strip()
            r = compare(m.group(3), hyp)
            R[0] += r["raw"][0]; R[1] += r["raw"][1]; C[0] += r["clean"][0]; C[1] += r["clean"][1]
            crit += bool(r["critical"])
    return dict(raw=R, clean=C, critical=crit)


if __name__ == "__main__":
    import sys
    for p in sys.argv[1:]:
        r = rescore_report(p)
        print(f"{p}: raw {r['raw'][0]}/{r['raw'][1]} = {r['raw'][0]/max(r['raw'][1],1):.1%}, "
              f"clean {r['clean'][0]}/{r['clean'][1]} = {r['clean'][0]/max(r['clean'][1],1):.1%}, critical {r['critical']}")
