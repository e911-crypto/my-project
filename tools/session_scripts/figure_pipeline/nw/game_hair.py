"""Волосы для игры: полоски-пряди получают развёртку (u — вдоль пряди 0..1, v — сторона и полуширина: 0,5 ± 0,5·w/WMAX).
По ней игровой шейдер (shaders/figure_hair.gdshader) находит ось пряди и разворачивает полоску лицом к камере; касательная
из развёртки — направление волоса (для бликов вдоль пряди)."""
import numpy as np
WMAX = 0.0012                                             # м (в масштабе модели до общего коэффициента роста)
def add_uv(obj, NPT=16):
    me = obj.data; nv = len(me.vertices); NS = nv // (NPT * 2); assert NS * NPT * 2 == nv
    V = np.zeros(nv * 3, np.float32); me.vertices.foreach_get("co", V); V = V.reshape(NS, NPT, 2, 3)
    half = 0.5 * np.linalg.norm(V[:, :, 1] - V[:, :, 0], axis=2)                       # (прядь, точка)
    u = np.broadcast_to(np.linspace(0, 1, NPT)[None, :, None], (NS, NPT, 2))
    wn = np.clip(half / WMAX, 0.02, 1.0)[..., None]; v = 0.5 + np.array([-0.5, 0.5])[None, None, :] * wn
    uvv = np.stack([u, v], -1).reshape(-1, 2)
    li = np.zeros(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", li)
    while me.uv_layers: me.uv_layers.remove(me.uv_layers[0])
    uvl = me.uv_layers.new(name="UVMap"); uvl.data.foreach_set("uv", uvv[li].astype(np.float32).ravel()); me.update()
    print("hair uv: strands %d, half-width mm: median %.3f, max %.3f" % (NS, 1000 * np.median(half), 1000 * half.max()))
    return NS
