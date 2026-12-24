import bpy,numpy as np,re,sys
sys.argv=['x']; exec(open('/tmp/claude-0/s/980377828174/scratchpad/w520/show/tk.py').read().split('for f in sys.argv')[0])
f='/tmp/claude-0/s/980377828174/scratchpad/w520/show/show_v4.blend'
with bpy.data.libraries.load(f,link=False) as (s,d):
    d.objects=[n for n in s.objects if n.startswith(('hydtank@','hydtank_bracket_front@','hyd_dv_body1','hydtank_bracket_top@','fueltank@'))]
for o in d.objects:
    if o: bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update()
for o in d.objects:
    if o and o.type=='MESH': a,b=box(o); print(o.name[:60].ljust(60),np.round(a,3),np.round(b,3))
