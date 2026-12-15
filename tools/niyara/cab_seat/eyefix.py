"""Материалы глаз: проекции «со снимка» (eye20 — белок/уголок, car — маска слёзного мясца, lsh6 — тень век) в исходной сцене
сделаны по МИРОВЫМ координатам точки (Geometry > Position) для стоящей фигуры: глаза на высоте 1,58 м. В позе (кабина, глаза
на 4,38 м) координаты уходят за край текстур (EXTEND), и глаз заливается тёмным краем — «чёрные глаза».
Исправление: те же координаты, но в системе головы в покое — пустышка ref_head_rest на кости DEF-spine.006, совпадающая с
мировой системой при позе покоя; для уголков (canth*, координаты были от объекта глаза — при повороте глаза уезжали бы
вместе с ним) — пустышки ref_eyeA/B в центре глаза в покое, тоже на кости головы. Процедурная радужка (Object-координаты самого
глаза) по-прежнему поворачивается вместе с яблоком — это и есть взгляд."""
import bpy
import numpy as np
from mathutils import Matrix

HEAD_BONE = 'DEF-spine.006'


def fix_eye_materials(ny):
    sc = bpy.context.scene; vl = bpy.context.view_layer
    pp = ny.data.pose_position; ny.data.pose_position = 'REST'; vl.update()

    def mk(name, M):
        e = bpy.data.objects.get(name) or bpy.data.objects.new(name, None)
        if e.name not in sc.collection.objects: sc.collection.objects.link(e)
        e.empty_display_size = 0.01
        e.parent = ny; e.parent_type = 'BONE'; e.parent_bone = HEAD_BONE
        vl.update(); e.matrix_world = Matrix(M.tolist()); vl.update()
        return e

    E0 = mk('ref_head_rest', np.eye(4))
    ref = {}
    for k in ('eyeA', 'eyeB'):
        M = np.eye(4); M[:3, 3] = np.array(bpy.data.objects[k].matrix_world)[:3, 3]   # центр глаза в покое, оси мира
        ref[k] = mk('ref_' + k, M)
    done = []
    for k, ck in (('eyeA', 'canthA'), ('eyeB', 'canthB')):
        for on in (k, ck):
            m = bpy.data.objects[on].data.materials[0]; nt = m.node_tree
            geo = [n for n in nt.nodes if n.type == 'NEW_GEOMETRY']
            if geo:
                tc = nt.nodes.new('ShaderNodeTexCoord'); tc.object = E0; tc.name = tc.label = 'rest_head_coords'
                for g in geo:
                    for l in list(nt.links):
                        if l.from_node == g and l.from_socket.name == 'Position':
                            to = l.to_socket; nt.links.remove(l); nt.links.new(tc.outputs['Object'], to); done.append((m.name, 'Position->ref_head_rest'))
            for n in nt.nodes:
                if n.type == 'TEX_COORD' and n.object is not None and n.object.name == k:
                    n.object = ref[k]; done.append((m.name, 'object %s->ref_%s' % (k, k)))
    ny.data.pose_position = pp; vl.update()
    return done
