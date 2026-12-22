"""Таблица размеров детали из констант модуля: python3 measure_table.py <модуль.py> <docs/measure/имя.md> "<заголовок>".

Каждая константа верхнего уровня с комментарием в той же строке — строка таблицы «параметр | значение | источник». Размер, у которого в коде нет
комментария с источником, попадает в список «без источника» внизу: он должен быть подтверждён или помечен ОЦЕНКА. Раздел «## Проверки» и всё после
него, если файл уже есть, сохраняется — таблица пересобирается, проверки пишутся руками."""
import ast
import os
import re
import sys


def main(mod, out, title):
    s = open(mod, encoding="utf-8").read(); L = s.split("\n"); T = ast.parse(s); rows, bare = [], []
    for n in T.body:
        if not isinstance(n, ast.Assign):
            continue
        src = "\n".join(L[n.lineno - 1:n.end_lineno]); com = " ".join(m.group(1).strip() for m in re.finditer(r"\s#\s?(.*)$", src, re.M))
        com = re.sub(r"noqa\S*\s*\S*", "", com).strip()
        name = ", ".join(ast.unparse(t).strip("()") for t in n.targets); val = re.sub(r"\s+", " ", ast.unparse(n.value))
        if re.fullmatch(r"[A-Z0-9_, ]+", name) and re.fullmatch(r"\(?('[^']*'(, )?)+\)?", val):
            continue                                                        # обозначения рисунков, не размеры
        if not re.search(r"\d", val):
            continue
        val = val if len(val) < 230 else val[:226] + " …"
        (rows if com else bare).append((name, val.replace("|", "\\|"), com.replace("|", "\\|")))
    doc = ast.get_docstring(T) or ""; keep = ""
    if os.path.exists(out):
        k = open(out, encoding="utf-8").read(); i = k.find("\n## Проверки"); keep = k[i:] if i >= 0 else ""
    m = os.path.relpath(mod, os.path.join(os.path.dirname(os.path.abspath(out)), "..", ".."))
    t = "# %s\n\nКод: `%s`. Таблица собрана из констант модуля (`tools/hd785_catalog/measure_table.py`), поэтому совпадает с моделью. Метры, если не указано иное.\n\n" % (title, m)
    t += "## Источники и состав\n\n%s\n\n## Размеры\n\n| Параметр в коде | Значение | Источник, способ замера |\n|---|---|---|\n" % doc
    t += "".join("| `%s` | %s | %s |\n" % r for r in rows)
    if bare:
        t += "\n## Константы без записанного источника (подтвердить или пометить ОЦЕНКА)\n\n" + "".join("- `%s` = %s\n" % r[:2] for r in bare)
    open(out, "w", encoding="utf-8").write(t.rstrip() + "\n" + keep); print(out, "строк", len(rows), "без источника", len(bare))


if __name__ == "__main__":
    main(*sys.argv[1:4])
