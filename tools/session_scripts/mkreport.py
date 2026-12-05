import base64, io, html, sys
from PIL import Image
S = sys.argv[1]
def img(path, w=900, crop=None):
    im = Image.open(path).convert("RGB")
    if crop: im = im.crop(crop)
    if im.width > w: im = im.resize((w, int(im.height * w / im.width)), Image.LANCZOS)
    b = io.BytesIO(); im.save(b, "JPEG", quality=80)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()
secs = [
 ("Спецодежда без дефектов", "Кокетка на спине — сетка ≈6 мм по ткани, без зелёных пятен и рваных краёв; полосы на брюках и рукавах — лицевой стороной наружу (раньше часть колец была вывернута и в игре не видна); подол — ровный срез; наколенники, кокетка и полосы берут веса ткани под собой и гнутся вместе с ней; задник ботинка ниже полосы, брюки поверх ботинка.",
  [(S+"/chk9/sheet.jpg", None)]),
 ("Присед: подол ложится на бёдра, шея не выходит сквозь куртку", "Корректирующая деформация, как в больших играх: при сгибе бедра передний низ куртки поднимается на 9 см и выходит вперёд на 4 см. Шея модели головы укорочена до уровня внутри воротника. Под каской — только волосы ниже её края, каска — глянцевый пластик.",
  [(S+"/chk6/sheet.jpg", None)]),
 ("Повседневная одежда вне смены", "Комплекты MakeHuman (CC0) подогнаны под тела игры: рубашка или футболка, джинсы, кроссовки; логотипы закрашены, носки под джинсами обрезаны; у женского комплекта — обычная прямая посадка. Однотонный верх — в цвет из описания сотрудника. В столовой бригада вне смены — в повседневной одежде.",
  [(S+"/chk2/sheet.jpg", None), (S+"/cant2/hall_s.jpg", None)]),
 ("Причёски из прядей", "Девушкам — причёски MakeHuman вместо сплошной оболочки: длинные волосы (фигура), каре без чёлки (персонаж); Азату — короткая текстурная стрижка. Блик вдоль прядей, физика прядей (ветер, инерция), пряди не проходят сквозь шею и спину.",
  [(S+"/hair4/heads_s.jpg", None)]),
 ("Ходьба по мокапу CMU", "Движение реального человека (база CMU) перенесено на скелет игры; фаза шага — по пройденному пути, таз — по опорной стопе: ступни стоят на покрытии, не скользят и не уходят в землю.",
  [(S+"/walk2/grid.jpg", None), (S+"/walk1/strip.jpg", None)]),
 ("Небо, карьер, фасады", "Небо с облаками (облачность по погоде, закат, звёзды); светлые слоистые уступы карьера, раскатанный снег на дне; фото-рельеф профлиста, кровли и бетона на фасадах; свет в помещениях ярче и теплее.",
  [(S+"/env_summary.jpg", None), (S+"/disp1/sheet.jpg", None)]),
]
commits = [l.split("|", 1) for l in open(S + "/commits.txt", encoding="utf-8").read().splitlines() if "|" in l]
css = """
:root{--bg:#f3f4f2;--fg:#1d2321;--muted:#5d6763;--card:#ffffff;--line:#d9ddd9;--acc:#127a52;--warn:#c9a20f;
--head:'Manrope','Segoe UI',system-ui,sans-serif;--body:'Inter','Segoe UI',system-ui,sans-serif;--mono:ui-monospace,'SFMono-Regular',Menlo,monospace}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--bg:#121614;--fg:#e6ebe8;--muted:#9aa5a0;--card:#1a201d;--line:#2c3430;--acc:#3fbf8a;--warn:#e2c041;color-scheme:dark}}
:root[data-theme="dark"]{--bg:#121614;--fg:#e6ebe8;--muted:#9aa5a0;--card:#1a201d;--line:#2c3430;--acc:#3fbf8a;--warn:#e2c041;color-scheme:dark}
body{background:var(--bg);color:var(--fg);font-family:var(--body);margin:0}
.wrap{max-width:980px;margin:0 auto;padding-block:28px 60px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}
h1{font-family:var(--head);font-size:1.9rem;margin:0 0 6px;text-wrap:balance}
.lead{color:var(--muted);margin:0 0 26px;max-width:65ch;line-height:1.5}
section{border-top:1px solid var(--line);padding-block:22px}
h2{font-family:var(--head);font-size:1.25rem;margin:0 0 8px;text-wrap:balance}
h2 .tag{display:inline-block;font:600 .7rem var(--mono);letter-spacing:.06em;color:var(--acc);border:1px solid var(--acc);border-radius:4px;padding:1px 6px;margin-right:8px;vertical-align:2px}
p{line-height:1.55;max-width:70ch;margin:0 0 14px}
.shots{display:grid;gap:12px}
.shots img{width:100%;height:auto;border-radius:6px;border:1px solid var(--line);display:block}
.log{font:0.8rem/1.6 var(--mono);color:var(--muted);overflow-x:auto;white-space:nowrap}
.log b{color:var(--fg);font-weight:600}
.note{background:var(--card);border:1px solid var(--line);border-left:4px solid var(--warn);border-radius:6px;padding:12px 14px;max-width:70ch;line-height:1.5}
"""
out = ['<title>Ночные правки Ёшлик-1</title><meta name="claude:viewport-fit-sides" content="cover">',
       '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600&family=Manrope:wght@600;700&display=swap">',
       "<style>" + css + "</style><div class='wrap'>",
       "<h1>Ночные правки Ёшлик-1</h1>",
       "<p class='lead'>Ночь на 1 декабря: персонажи (спецодежда, повседневная одежда, причёски, ходьба по мокапу) и окружение (небо, карьер, фасады, свет в помещениях). Все кадры — из игры. Изменения сохранены в git.</p>"]
for i, (t, d, shots) in enumerate(secs):
    out.append("<section><h2><span class='tag'>%s</span>%s</h2><p>%s</p><div class='shots'>" % (["ПЕРСОНАЖИ"]*5 + ["ОКРУЖЕНИЕ"])[i] if False else "<section><h2><span class='tag'>%s</span>%s</h2><p>%s</p><div class='shots'>" % ("ОКРУЖЕНИЕ" if i == 5 else "ПЕРСОНАЖИ", html.escape(t), html.escape(d)))
    for p, cr in shots:
        try: out.append("<img alt='%s' src='%s'>" % (html.escape(t), img(p, crop=cr)))
        except Exception as e: out.append("<p>(нет кадра: %s)</p>" % html.escape(str(e)))
    out.append("</div></section>")
out.append("<section><h2><span class='tag'>НЕ СДЕЛАНО</span>Отклонённые запросы</h2><div class='note'>Не делал облегающую спецодежду и подчёркивание груди, ягодиц и паха у девушек. Амортизация мягких тканей — в 3 раза (видимая поверхность 2–3,5 см, в пределах реального), без утрирования.</div></section>")
out.append("<section><h2><span class='tag'>GIT</span>Коммиты за ночь</h2><div class='log'>" + "<br>".join("<b>%s</b> %s" % (html.escape(h), html.escape(s)) for h, s in commits) + "</div></section></div>")
open(S + "/report_night.html", "w", encoding="utf-8").write("\n".join(out))
print("ok", sum(len(x) for x in out) // 1024, "КБ")
