import bpy, numpy as np, json
bpy.ops.wm.open_mainfile(filepath='/tmp/claude-0/s/980377828174/scratchpad/ny/ny_rig.blend', load_ui=False)
ny = bpy.data.objects['ny']; out = {}
for b in ny.data.bones:
    M = np.array(b.matrix_local); out[b.name] = {'M': M.tolist(), 'len': b.length, 'par': b.parent.name if b.parent else None}
json.dump(out, open('/tmp/claude-0/s/980377828174/scratchpad/ny/rest.json', 'w'))
def rotx(a): c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
for n in ('DEF-upper_arm.L', 'DEF-forearm.L', 'DEF-hand.L', 'DEF-f_index.01.L', 'DEF-f_middle.01.L', 'DEF-thumb.01.L', 'DEF-thumb.02.L', 'DEF-thigh.L', 'DEF-shin.L', 'DEF-foot.L', 'DEF-spine', 'DEF-spine.003', 'DEF-shoulder.L',
          'DEF-forearm.R', 'DEF-f_index.01.R', 'DEF-shin.R', 'DEF-hand.R', 'DEF-thumb.02.R'):
    b = ny.data.bones.get(n)
    if b is None: print('нет', n); continue
    M = np.array(b.matrix_local)[:3, :3]
    tail_l = np.array([0, b.length, 0]); moved = M @ (rotx(np.radians(30)) @ tail_l) - M @ tail_l
    print('%-18s x %s y %s z %s  +30x→ %s' % (n, M[:, 0].round(3), M[:, 1].round(3), M[:, 2].round(3), moved.round(4)))
print([b.name for b in ny.data.bones if 'L' in b.name.split('.')[-1] and ('f_' in b.name or 'thumb' in b.name or 'palm' in b.name)])
