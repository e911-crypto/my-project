# касания быстрой сводки без тех, что закрываются заявками на отверстия: filt.py <eng_q.blend> <ov.log> <мин. глубина> [пропуск regex]
import bpy,sys,re,json,glob,os,numpy as np
R=os.environ["R"]; b,log,mn=sys.argv[1],sys.argv[2],float(sys.argv[3]); sk=re.compile(sys.argv[4] if len(sys.argv)>4 else "$^")
bpy.ops.wm.open_mainfile(filepath=b); Q=[]
for f in glob.glob(R+"/n8/mrg/*.req.json"):
    n=os.path.basename(f)[:-9]
    if n not in open(R+"/n8/new/units_nh.txt").read().split()+["harness"]: continue
    d=json.load(open(f)); Q+=[(x["host"],np.array(x["p"]),np.array(x["a"]),x.get("r",5),x.get("depth",20)) for x in (d if isinstance(d,list) else d.get("req",[]))]
print(">> заявок",len(Q)); H=np.array([q[1] for q in Q]); C={}
def box(n):
    if n not in C:
        o=bpy.data.objects[n]; v=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get("co",v); m=np.array(o.matrix_world); v=(v.reshape(-1,3)@m[:3,:3].T+m[:3,3])*1e3; v=np.stack([v[:,0],v[:,2],-v[:,1]],1); C[n]=(v.min(0),v.max(0))
    return C[n]
G={}
for l in open(log,errors="replace"):
    m=re.match(r"IN\s+([\d.]+) мм\s+(\d+) верш\.\s+(.*?)  x  (.*)$",l.rstrip())
    if not m or float(m[1])<mn or sk.search(l): continue
    a,c=m[3].strip(),m[4].strip()
    if a not in bpy.data.objects or c not in bpy.data.objects: print("?",a,c); continue
    ok=False
    for h,p in ((a,c),(c,a)):
        lo,hi=box(p)
        for (hn,pp,ax,r,dp) in Q:
            if hn in h:
                w=[pp+ax*t for t in np.linspace(0,dp,5)]
                if any(((x>lo-6)&(x<hi+6)).all() for x in w): ok=True; break
        if ok: break
    if ok: continue
    la,ha=box(a); lc,hc=box(c); lo,hi=np.maximum(la,lc),np.minimum(ha,hc); k=(re.sub(r"\.\d+$","",a)[:44],re.sub(r"\.\d+$","",c)[:44]); G.setdefault(k,[]).append((float(m[1]),lo,hi))
for k,v in sorted(G.items(),key=lambda t:-max(q[0] for q in t[1])):
    d,lo,hi=max(v,key=lambda q:q[0]); print(">> %5.2f ×%-2d %s × %s  x%.0f…%.0f y%.0f…%.0f z%.0f…%.0f"%(d,len(v),*k,lo[0],hi[0],lo[1],hi[1],lo[2],hi[2]))
