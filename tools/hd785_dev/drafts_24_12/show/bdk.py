import bpy,bmesh,sys,os,time; t=time.time()
from mlib import reset,std_mats,collection
import hd785_deck as DK, hd785_deck_rails as DR, hd785_ext_lib as X
reset(); M=std_mats(); X.mats(M); D='/tmp/claude-0/s/980377828174/scratchpad/w520/front/'
for n,f in (('deck',DK.build_deck),('deck_rails',DR.build_deck_rails)):
    c=collection(n); f(c,M); N=0; bad=[]
    for o in c.all_objects:
        if o.type!='MESH': continue
        N+=1; b=bmesh.new(); b.from_mesh(o.data); k=sum(len(e.link_faces)!=2 for e in b.edges); b.free()
        if k: bad.append((o.name,k))
    print(n,N,'масса %.0f'%sum(o.get('mass',0) for o in c.all_objects if o.type=='MESH'),'откр',bad[:8],'%.0f с'%(time.time()-t),flush=True)
bpy.ops.wm.save_as_mainfile(filepath=D+'f_deck.blend')
