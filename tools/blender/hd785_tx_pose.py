"""Положение агрегата ГТР + КПП на самосвале HD785-7 — ЕДИНСТВЕННОЕ место, где оно задано (23.12.2026, этап 1 раздела 8.6 docs/measure/tc_transmission_unit.md).

Начало осей узла — передний торец корпуса КПП (стык с ГТР) на оси агрегата: u — назад вдоль оси, v — вверх от оси, w — влево.
Оси машины: x — влево, y — вверх, z — вперёд; Blender машины = (x, −z, y). Наклон — как у двигателя (hd785_engine_pose.ALPHA), 5,07°.

Действует новое место NEW (с 23.12.2026). _OLD — прежнее, для чтения старых файлов."""
import math

TILT = math.radians(5.07)
_OLD = (0.78, 1.70 - 0.61 * math.sin(TILT))     # z; y: вход ГТР на высоте оси прежнего двигателя 1,70 (версия 18.12.2026)
NEW = (1.007, 1.586)                            # z; y: листы 9JY03181 и 9JY03222, от крестовины входа B 1,642; 1,642 (раздел 9 таблицы)
Z_CF, Y_CF = NEW                                # 23.12.2026: включено вместе с новыми корпусами (hd785_tx_case, hd785_tx_out, hd785_tc_case) и опорами hd785_tx_mount
_C, _S = math.cos(TILT), math.sin(TILT)
COL_U, COL_NW, COL_V, ORG = (0.0, _C, -_S), (-1.0, 0.0, 0.0), (0.0, _S, _C), (0.0, -Z_CF, Y_CF)      # столбцы матрицы узла в осях Blender машины: u, −w, v, начало


def unit_point(u, v=0.0):
    """Точка узла (u, v, w = 0) → машина (y, z)."""
    return (Y_CF + v * _C - u * _S, Z_CF - u * _C - v * _S)


def unit_matrix():
    """Матрица «оси модуля → Blender машины»."""
    from mathutils import Matrix
    return Matrix.Translation((0.0, -Z_CF, Y_CF)) @ Matrix.Rotation(math.pi / 2, 4, 'Z') @ Matrix.Rotation(TILT, 4, 'Y')
