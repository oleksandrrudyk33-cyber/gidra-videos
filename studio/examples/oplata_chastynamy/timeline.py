"""Timeline «Оплата частинами» на спільному рушії."""
from engine.timeline import build, save, wt as _wt
from script_data import LINES

out, total = build(LINES, tail=2.4)
T = {o["id"]: o for o in out}
S = lambda i: T[i]["start"]
E = lambda i: T[i]["end"]
wt = lambda i, w: _wt(out, i, w)
ev = []
ev.append(dict(t=0.15, s="buzz"))
ev.append(dict(t=wt("l01", "нуль"), s="sting"))
ev.append(dict(t=S("l02") - 0.55 - 0.25, s="swish"))           # iris -> store
ev.append(dict(t=S("l02") - 0.25, s="ding"))                   # TAP1
ev.append(dict(t=wt("l05", "телефон") + 0.15, s="ding"))       # TAP2
ev.append(dict(t=E("l06") + 0.35, s="unroll"))                 # receipt ribbon
ev.append(dict(t=S("l07") - 0.45 - 0.25, s="swish"))           # iris -> home
ev.append(dict(t=S("l08") + 0.2, s="card"))
for w in ("аерогр", "крісл", "навуш"):
    ev.append(dict(t=wt("l10", w) - 0.25, s="ding"))
    ev.append(dict(t=wt("l10", w) + 0.3, s="thud"))
ev.append(dict(t=S("l11") - 0.1, s="leap"))
ev.append(dict(t=E("l11") + 0.3 - 0.25, s="swish"))            # night skip
for i in range(6):
    ev.append(dict(t=E("l11") + 0.6 + 0.45 + i * 0.5, s="buzz" if i < 5 else "error"))
ev.append(dict(t=wt("l13", "рахун"), s="pop"))
ev.append(dict(t=wt("l14", "опитув") - 0.1, s="card"))
for i in range(5):
    ev.append(dict(t=S("l15") - 0.2 + i * 0.42, s="marker"))
ev.append(dict(t=S("l16"), s="sting"))
ev.append(dict(t=S("l17") - 0.3, s="purr"))
ev.append(dict(t=S("l18"), s="pop_ui"))
save(out, total, ev)
