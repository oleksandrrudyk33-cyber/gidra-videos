"""Субтитри по 1–2 слова (жирні, з контуром) — спільна версія.
Покращення: службові слова (й, і, в, у, з, із, на, до, а, та, не, що, як...) не висять у кінці фрази,
а йдуть разом із наступним словом; ключові слова підсвічуються автоматично (числа, довгі слова),
якщо епізод не дав свого KEYW; кожен фрагмент тримається щонайменше 0.28 с."""
from .gfx import P, rrect, text, tw, FONT_XB, clamp, smooth

FUNC = {"й", "і", "в", "у", "з", "із", "зі", "на", "до", "а", "та", "не", "що", "як", "ні", "це", "же", "ж", "би", "б",
        "по", "від", "під", "за", "ми", "ти", "я", "він", "вона", "аж", "чи", "о", "ой", "ну", "то", "так"}
NUMW = ("один", "два", "дві", "три", "чотир", "п'ят", "шіст", "сім", "вісім", "дев'ят", "десят", "сто", "тисяч", "двадцят",
        "тридцят", "сорок", "мільйон")
SPC = {"S": "#3f80e8", "N": "#ec6a8c", "M": "#f39a3b"}


def bare(w):
    return w.strip("!?.,…«»—:;\"()").lower()


def chunks(line, min_dur=0.28, max_chars=15):
    ws = line["words"]
    out, i = [], 0
    while i < len(ws):
        grp = [ws[i]]
        nxt = ws[i + 1] if i + 1 < len(ws) else None
        if nxt:
            a, b = bare(ws[i]["w"]), bare(nxt["w"])
            ends = ws[i]["w"].rstrip()[-1:] in ".!?…"
            if not ends and (a in FUNC or ((len(a) <= 3 or len(b) <= 2) and b not in FUNC)) and len(a) + len(b) <= max_chars:
                grp.append(nxt)
        # службове слово в кінці групи -> тягнемо ще одне
        if (len(grp) == 2 and bare(grp[-1]["w"]) in FUNC and i + 2 < len(ws)
                and (len(bare(ws[i + 2]["w"])) <= 9 or all(bare(g["w"]) in FUNC for g in grp))):
            grp.append(ws[i + 2])
        out.append(grp)
        i += len(grp)
    res = []
    for j, g in enumerate(out):
        t0 = g[0]["t"]
        t1 = out[j + 1][0]["t"] if j + 1 < len(out) else g[-1]["t"] + g[-1]["d"] + 0.35
        res.append([t0, max(t1, t0 + min_dur), [w["w"] for w in g]])
    for j in range(1, len(res)):          # мінімальна тривалість зсуває старт наступного
        res[j][0] = max(res[j][0], res[j - 1][1] - 0.0)
    return [tuple(r) for r in res]


def is_key(w, keyw):
    u = bare(w)
    if keyw:
        return u.upper() in keyw
    return len(u) >= 8 or u.startswith(NUMW) or any(c.isdigit() for c in u)


class Subs:
    def __init__(self, lines, names, keyw=None, colors=None, y=1730):
        self.lines = lines
        self.names = names
        self.keyw = {k.upper() for k in keyw} if keyw else None
        self.c = colors or SPC
        self.y = y
        self.CH = {l["id"]: chunks(l) for l in lines}

    def draw(self, cv, t, skip=()):
        for l in self.lines:
            if l["id"] in skip:
                continue
            for t0, t1, ws in self.CH[l["id"]]:
                if t0 <= t < t1:
                    k = clamp((t - t0) / 0.09)
                    sc = 0.86 + 0.14 * smooth(k) + 0.03 * (1 - k) * k * 4
                    cv.save(); cv.translate(540, self.y); cv.scale(sc, sc)
                    nm = self.names[l["sp"]]
                    w = tw(nm, 30, FONT_XB) + 34
                    cv.drawPath(rrect(-w / 2, -150, w, 46, 23), P(self.c[l["sp"]]))
                    text(cv, nm, 0, -116, 30, "#ffffff", FONT_XB)
                    s = " ".join(x.upper() for x in ws)
                    size = 104
                    while tw(s, size) > 980:
                        size -= 4
                    x = -tw(s, size) / 2
                    for wd in ws:
                        u = wd.upper()
                        text(cv, u, x, 0, size, "#ffd23f" if is_key(wd, self.keyw) else "#ffffff", align="l", outline=22)
                        x += tw(u + " ", size)
                    cv.restore()
                    return True
        return False
