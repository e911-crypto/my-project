"""Точечные правки общих скриптов под блок кабинетов РМУ: ed_off.py <game>. Повторный запуск безвреден. Пишет через временный файл (жёсткие ссылки)."""
import sys, os
G = sys.argv[1]
def ed(fn, reps):
    p = G + "/" + fn; t = open(p).read(); n = 0
    for a, b in reps:
        if b in t: continue
        assert t.count(a) == 1, (fn, t.count(a), a[:90]); t = t.replace(a, b); n += 1
    if n: open(p + ".tmp", "w").write(t); os.replace(p + ".tmp", p)
    print(fn, "правок", n)
ed("scripts/world/warehouse.gd", [
    ("for sx in [-1, 1]: k.box(M.grey, Vector3(0.12, 10, 18), o + Vector3(sx * 13, 5, 0))\n\tk.box(M.yellow, Vector3(26.5",
     "k.box(M.grey, Vector3(0.12, 10, 18), o + Vector3(-13, 5, 0))\n\t# восточная стена — с окнами кабинетов старшего механика и инженера (z 5,0…6,4 и 0,6…2,0; y 1,1…2,5)\n\tk.box(M.grey, Vector3(0.12, 1.1, 18), o + Vector3(13, 0.55, 0)); k.box(M.grey, Vector3(0.12, 7.5, 18), o + Vector3(13, 6.25, 0))\n\tfor p in [[-9.0, 0.6], [2.0, 5.0], [6.4, 9.0]]: k.box(M.grey, Vector3(0.12, 1.4, p[1] - p[0]), o + Vector3(13, 1.8, (p[0] + p[1]) * 0.5))\n\tk.box(M.yellow, Vector3(26.5")])
ed("scripts/world/site_detail.gd", [
    ("\tfor b in 4: k.box(M.steel_light, Vector3(5.5, 0.9, 0.5), Vector3(o.x - 9.0 + b * 6.0,", "\tfor b in 3: k.box(M.steel_light, Vector3(5.5, 0.9, 0.5), Vector3(o.x - 9.0 + b * 6.0,"),
    ("\tfor lx in [-8.0, 0.0, 8.0]: _lamp(Vector3(o.x + lx, y + 7.5, o.z + 1.0), 3.0, 22.0, true)", "\tfor l: Array in [[-8.0, 1.0, 14.0], [-0.5, 1.0, 13.0], [2.5, -5.5, 11.0]]: _lamp(Vector3(o.x + l[0], y + 7.5, o.z + l[1]), 3.0, l[2], true)   # не светят сквозь потолок кабинетов"),
    ("\tvar sx0 := o.x + 1.5; var sz0 := zb - 1.2", "\tvar sx0 := o.x + 0.7; var sz0 := zb - 1.2"),
    ("\tvar gx := sx0 + 2.8", "\tvar gx := sx0 + 2.0"),
    ("Vector3(o.x + 5.0, y + 0.27, o.z - 6.5)); k.box(M.steel, Vector3(0.9, 0.4, 0.6), Vector3(o.x + 5.0, y + 0.54, o.z - 6.5)); k.cyl(M.rubber, 0.35, 0.35, 0.25, Vector3(o.x + 6.1,", "Vector3(o.x + 3.4, y + 0.27, o.z - 6.5)); k.box(M.steel, Vector3(0.9, 0.4, 0.6), Vector3(o.x + 3.4, y + 0.54, o.z - 6.5)); k.cyl(M.rubber, 0.35, 0.35, 0.25, Vector3(o.x + 4.5,"),
    ("\t# кабинет старшего механика в северо-восточном углу: перегородки со стеклом", "\t# служебный блок: модель rmu_off.glb (кабинеты старшего механика и инженера, инструментальная, комната приёма пищи, санузел, щитовая) и отделка assets/rooms/rmu_off.scn\n\tif get_parent().has_method(\"_glb\") and get_parent()._glb(\"rmu_off\", Vector3(o.x, 0, o.z)): return\n\t# без модели — простой кабинет старшего механика в северо-восточном углу: перегородки со стеклом")])
