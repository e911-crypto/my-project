import bpy,re
with bpy.data.libraries.load('/tmp/claude-0/s/980377828174/scratchpad/w520/show/chas.blend') as (a,b): b.objects=[n for n in a.objects if '@J3220-1110' in n]
for o in sorted(b.objects,key=lambda o:o.name):
    if o.type!='MESH' or re.search('bolt|wash|nut|clip|screw',o.name): continue
    P=[o.matrix_world@v.co for v in o.data.vertices]; X=[p.x for p in P]; Y=[p.z for p in P]; Z=[-p.y for p in P]
    print(o.name[:58].ljust(58),'x %.3f…%.3f  y %.3f…%.3f  z %.3f…%.3f'%(min(X),max(X),min(Y),max(Y),min(Z),max(Z)))
