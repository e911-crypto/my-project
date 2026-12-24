import bpy, bmesh, os
import hd785_frontsupport as FS, hd785_housing as HHS, hd785_frame as HF, hd785_block as HB
print(FS.__file__, HHS.__file__, HHS.MNT_X, FS.E_G, HHS.MNT_B)
bo=HB._boolean
def tr(o,b,op="DIFFERENCE",*a,**k):
    f=lambda ob:[ (round(min(v.co[i] for v in ob),4),round(max(v.co[i] for v in ob),4)) for i in range(3)]
    if not o.name.startswith("rear_support_br"): return bo(o,b,op,*a,**k)
    x=f(b.verts); n0=len(o.data.vertices); v0=HB._vol(o); r=bo(o,b,op,*a,**k); print(op,"резец",x,"|",n0,"→",len(o.data.vertices),"%.1f → %.1f"%(v0*1e6,HB._vol(o)*1e6),f(o.data.vertices)[0]); return r
HB._boolean=tr
exec(open(os.environ["R"]+"/tx/mnt/rs.py").read())
