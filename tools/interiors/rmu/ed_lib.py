"""Точечные правки скриптов игры: повторный запуск безвреден, запись через временный файл (жёсткие ссылки не портятся)."""
import sys, os
G = sys.argv[1]
def ed(fn, reps):
    p = G + "/" + fn; t = open(p).read(); n = 0
    for a, b in reps:
        if b in t: continue
        assert t.count(a) == 1, (fn, t.count(a), a[:110]); t = t.replace(a, b); n += 1
    if n: open(p + ".tmp", "w").write(t); os.replace(p + ".tmp", p)
    print(fn, "правок", n)
