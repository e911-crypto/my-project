"""Наружные узлы кабины и доступа — в сцену самосвала (22.12.2026): кабина K0200, палуба L.H. K3110, лестница J3240 и трап R.H., дополнительные узлы.
add_exterior.py <вход.blend> <выход.blend> [узлы через запятую] — коллекции узлов удаляются и строятся заново; остальная сцена не меняется.
FROM=<show.blend>:<коллекция>[,…] — взять недостающие коллекции из полной сцены (для пробной копии)."""
import importlib
import os
import sys
import time

os.environ["NORENDER"] = "1"
HERE = os.path.dirname(os.path.abspath(__file__)); BL = os.path.join(HERE, "..", "..", "blender"); sys.path.insert(0, BL)
import bpy  # noqa: E402

UNITS = {"cab": ("hd785_cab_shell", "build"), "cab_step": ("hd785_cab_step", "build_cab_step"), "stairway": ("hd785_stairway", "build_with_pads"),
         "exterior": ("hd785_exterior", "build_exterior"), "guards": ("hd785_guards", "build_guards"),
         "cowl": ("hd785_cowl", "build_cowl"), "rear_panel": ("hd785_rear_panel", "build_rear_panel"), "deck": ("hd785_deck", "build_deck"), "deck_rails": ("hd785_deck_rails", "build_deck_rails"),
         "greasepump": ("hd785_greasepump", "build_greasepump"), "front_support": ("hd785_front_support", "build_front_supports")}
OBSOLETE = {"cooling": ("@M3110-028001",), "body": ("plate@561-84-82220@",)}                              # детали, перенесённые в новые коллекции (облицовка — cowl)


def clean_and_patch():
    """Удалить детали, перенесённые в новые узлы, и заменить бампер в раме (один раз, отметка fr["bumper_v2"])."""
    import hd785_exterior as E
    for cn, keys in OBSOLETE.items():
        c = bpy.data.collections.get(cn); n = 0
        for o in list(c.objects) if c else []:
            if any(k in o.name for k in keys):
                bpy.data.objects.remove(o, do_unlink=True); n += 1
        print("убрано из", cn, n)
    fr = [o for o in bpy.data.collections["chassis"].objects if o.name.startswith("frame_weldment")]
    if fr and not fr[0].get("bumper_v3"):
        v0, v1, n = E.patch_bumper(fr[0]); print("рама: бампер заменён, оболочек удалено %d, объём %.4f → %.4f м³" % (n, v0, v1)); assert 4 <= n <= 40, n
        fr[0]["bumper_v3"] = 1
    if fr and not fr[0].get("post_head_v2"):
        n = E.patch_head(fr[0]); print("рама: блоки на стойках заменены", n); assert n == 2, n
        fr[0]["post_head_v2"] = 1
    if fr and not fr[0].get("post_head_v3"):
        import hd785_front_support as FS
        n, v0, v1 = FS.patch_post(fr[0]); print("рама: полки и головы стоек под болты опор: оболочек %d, объём %.4f → %.4f м³" % (n, v0, v1)); assert n == 4 and abs(v1 - v0) < 0.03, (n, v0, v1)
        fr[0]["post_head_v3"] = 1


def new_body(path):
    """Заменить детали коллекции body деталями из файла кузова (hd785_body_build)."""
    C = bpy.data.collections["body"]; k = len(C.objects)
    for o in list(C.objects):
        me = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0:
            bpy.data.meshes.remove(me)
    with bpy.data.libraries.load(path, link=False) as (f, to):
        to.objects = list(f.objects)
    for o in to.objects:
        if o is not None and o.type == "MESH":
            C.objects.link(o); o["coll"] = "body"; o["hide"] = False
    bpy.context.view_layer.update(); print("кузов: было %d, стало %d" % (k, len(C.objects)), flush=True)


def new_receiver():
    """Перестроить приёмник выпуска на кузове (коллекция body_exhaust) по hd785_exhaust_pipe.receiver — лучами по кузову сцены."""
    import hd785_exhaust_pipe as P
    import mlib
    c = bpy.data.collections.get("body_exhaust"); bpy.context.view_layer.update()
    for o in list(c.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.context.view_layer.update(); r = P.receiver(c, mlib.std_mats())
    for o in r:
        o["coll"] = "body_exhaust"; o["hide"] = False
        b = P.bmesh.new(); b.from_mesh(o.data); n = sum(1 for e in b.edges if not e.is_manifold); b.free()
        if n:
            print("  незамкнуто", o.name, n)
    print("приёмник: деталей", len(r))


def build_units(names, path):
    """Построить узлы в пустом файле (в полной сцене каждый пересчёт нормалей обновлял бы всю модель) и сохранить."""
    import mlib
    bpy.ops.wm.read_factory_settings(use_empty=True)
    M = mlib.std_mats(); t = time.time(); done = []
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for n in names:
        mod, fn = UNITS[n]
        if not os.path.exists(os.path.join(BL, mod + ".py")):
            print("нет модуля", mod); continue
        c = bpy.data.collections.new(n); bpy.context.scene.collection.children.link(c); getattr(importlib.import_module(mod), fn)(c, M); done.append(n)
        for o in c.objects:
            o.data.use_fake_user = False
        print("%s: %d деталей, %.0f кг, %.0f с" % (n, len(c.objects), sum(o.get("mass", 0) for o in c.objects), time.time() - t), flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=path)
    return done


def take(src, cs):
    """Взять коллекции cs из файла src, прежние с теми же именами удалить."""
    for cn in cs:
        old = bpy.data.collections.get(cn)
        if old:
            for o in list(old.objects):
                me = o.data; bpy.data.objects.remove(o, do_unlink=True)
                if me and me.users == 0:
                    bpy.data.meshes.remove(me)
            bpy.data.collections.remove(old)
    with bpy.data.libraries.load(src, link=False) as (f, to):
        to.collections = [c for c in cs if c in f.collections]
    for c in to.collections:
        bpy.context.scene.collection.children.link(c); print("взято", c.name, len(c.objects), flush=True)
    bpy.context.view_layer.update()


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("-")]
    tmp = a[1] + ".units.blend"; names = build_units(a[2].split(",") if len(a) > 2 else list(UNITS), tmp)
    bpy.ops.wm.open_mainfile(filepath=a[0])
    if os.environ.get("FROM"):
        src, cs = os.environ["FROM"].rsplit(":", 1); take(src, cs.split(","))
    take(tmp, names); os.remove(tmp); clean_and_patch()
    if os.environ.get("BODY"):
        new_body(os.environ["BODY"])
    if os.environ.get("RECEIVER"):
        new_receiver()
    bpy.ops.wm.save_as_mainfile(filepath=a[1])
