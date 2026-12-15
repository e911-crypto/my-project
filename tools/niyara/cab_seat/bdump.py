import bpy, numpy as np
bpy.ops.wm.open_mainfile(filepath='/tmp/claude-0/s/980377828174/scratchpad/ny/ny_rig.blend', load_ui=False)
ny = bpy.data.objects['ny']
for b in ny.data.bones:
    if any(k in b.name for k in ('f_', 'palm', 'breast', 'pelvis', 'toe', '.001')) and not b.name.startswith(('DEF-f_index', 'DEF-thumb', 'DEF-palm.01')): continue
    print('%-22s h %s t %s len %.3f par %s' % (b.name, np.round(b.head_local, 4), np.round(b.tail_local, 4), b.length, b.parent.name if b.parent else '-'))
print([o.name for o in bpy.data.objects])
for o in bpy.data.objects:
    if o.type == 'MESH':
        V = np.array([v.co[:] for v in o.data.vertices]) @ np.array(o.matrix_world)[:3, :3].T + np.array(o.matrix_world)[:3, 3]
        print(o.name, len(V), V.min(0).round(3), V.max(0).round(3), [m.type for m in o.modifiers], o.parent.name if o.parent else '-')
