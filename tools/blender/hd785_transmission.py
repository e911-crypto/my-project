"""ГТР и КПП HD785-7 (каталог F3300) — сборщик агрегата, версия 4 (23.12.2026).

Версии 1–3 (условные кольца, болты-цилиндры, корпуса из призм) удалены, они есть в истории git. Здесь только порядок сборки и общие точки;
формы и размеры — в модулях и их таблицах:
  hd785_tc_case      — корпуса ГТР 561-13-71010 и 561-13-83111, смазка, седло, клапан; внутри зовёт hd785_tc_internals и hd785_tc_valve
                       (рис. 250–257, разрез 9JB03518; docs/measure/tc_transmission_unit.md);
  hd785_tx_out       — корпус КПП 561-15-81031, задний корпус, выходной вал с уплотнениями (рис. 264, 267; docs/measure/tx_case_81031.md);
  hd785_tx_inner     — муфты, планетарные ряды, валы, плита 561-15-71181 (рис. 258–267, разрез 9JB04221; docs/measure/tx_inner_9JB04221.md);
  hd785_tx_ctrl      — клапаны, фильтр, поддон, датчики, жгут, трубки (рис. 268–272, 290; docs/measure/tx_ctrl.md);
  hd785_tx_mount     — опоры в раме (рис. 273, 320), строятся сразу в осях машины;
  hd785_tx_dims      — размеры, общие для нескольких модулей; hd785_tx_pose — место агрегата в машине (только там).

Оси агрегата: u — от стыка ГТР — КПП назад, v — вверх, w — влево; сетка модулей = (u, −w, v), м. В машину — hd785_tx_mount.to_machine().

Передаточные числа (мануал SRU05908-00, стр. 24): 1-я 4,696; 2-я 3,333; 3-я 2,475; 4-я 1,838; 5-я 1,365; 6-я 1,000; 7-я 0,742;
задний ход: низкая 5,244, высокая 3,894. Числа зубьев — там же и в hd785_tx_inner. Коэффициент момента ГТР при остановленной турбине 1,99 (стр. 12).
Нет в каталоге заказчика: группы F3300-008019 / 008020 (подшипник и манжета выходного вала) — НЕТ ДАННЫХ номеров.
"""
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hd785_tx_dims import U_FLANGE as _UF  # noqa: E402
from hd785_tx_pose import TILT, Y_CF, Z_CF, unit_matrix, unit_point  # noqa: E402,F401 — место агрегата задано только там

# привалочные плоскости площадок под чашки крестовин карданных валов (docs/measure/drive_shafts.md, «Муфты»): на высоту буртика внутрь
U_PAD_IN, U_PAD_OUT = -0.6038, (_UF[1] - 0.4) / 1e3   # = hd785_tc_internals.U_PAD; разрез 9JB03518 при верном масштабе даёт крайний торец u −0,6103
STAGES = ("tc", "case", "inner", "ctrl")


def build_transmission(coll, M, stages=STAGES):
    """Агрегат в осях (u, −w, v) в группу coll; stages — часть агрегата. Память: корпуса ГТР и КПП по ≈ 3…5 ГБ, поэтому очистка после каждого шага."""
    import hd785_eng_lib as EL
    import hd785_tc_case as TC
    import hd785_tc_internals as TCI
    import hd785_tx_ctrl as CT
    import hd785_tx_inner as TI
    import hd785_tx_out as TO
    assert abs(TCI.U_PAD - U_PAD_IN) < 1e-9
    run = dict(tc=TC.build, case=TO.build, inner=TI.build_tx_inner, ctrl=CT.build_tx_ctrl)
    for s in stages:
        n = len(coll.objects); run[s](coll, M); EL.purge(); print("агрегат, шаг %s: %d деталей" % (s, len(coll.objects) - n), flush=True)
    return coll


def build_machine(coll, M, stages=STAGES):
    """Агрегат с опорами в осях машины."""
    import hd785_tx_mount as MN
    build_transmission(coll, M, stages); T = MN.to_machine(); bpy.context.view_layer.update()
    for o in coll.objects:
        o.matrix_world = T @ o.matrix_world
    MN.build_mount(coll, M); return coll


if __name__ == "__main__":
    import mlib as ML
    out = sys.argv[1]; bpy.ops.wm.read_factory_settings(use_empty=True); c = bpy.data.collections.new("power_tx"); bpy.context.scene.collection.children.link(c)
    build_machine(c, ML.std_mats(), tuple(sys.argv[2].split(",")) if len(sys.argv) > 2 else STAGES)
    print("ДЕТАЛЕЙ", len(c.objects), "масса %.0f кг" % sum(float(o.get("mass", o.get("mass_kg", 0)) or 0) for o in c.objects)); bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
