# Техническое задание заказчика (19.12.2026): ДВС HD785-7 — полная разработка, физическая модель, пробный запуск, неисправности

Текст заказчика без изменений. Указание заказчика: требования относятся не только к ДВС, а ко всем узлам самосвала.

ГЛОБАЛЬНОЕ ТЕХНИЧЕСКОЕ ЗАДАНИЕ' not in line: continue
    try: d=json.loads(line)
    except Exception: continue
    def walk(x):
        global best
        if isinstance(x,str):
            if 'ГЛОБАЛЬНОЕ ТЕХНИЧЕСКОЕ ЗАДАНИЕ' in x and 'КОНЕЧНЫЙ РЕЗУЛЬТАТ' in x: best=x
        elif isinstance(x,dict): [walk(v) for v in x.values()]
        elif isinstance(x,list): [walk(v) for v in x]
    walk(d)
if best:
    i=best.index('ГЛОБАЛЬНОЕ ТЕХНИЧЕСКОЕ ЗАДАНИЕ'); j=best.index('РЕАЛЬНОГО ДИЗЕЛЬНОГО ДВИГАТЕЛЯ.
