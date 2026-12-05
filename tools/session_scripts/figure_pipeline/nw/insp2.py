import bpy, sys, json, numpy as np
bpy.ops.wm.open_mainfile(filepath=sys.argv[-1])
J = {k: np.array(v, float) for k, v in json.load(open("nw/J.json")).items()}
b=bpy.data.objects["mh_body"]; me=b.data; N=len(me.vertices)
P=np.array([d.co[:] for d in me.shape_keys.key_blocks[0].data])
W={g.name:np.zeros(N) for g in b.vertex_groups}; gn={g.index:g.name for g in b.vertex_groups}
for v in me.vertices:
    for g in v.groups: W[gn[g.group]][v.index]=g.weight
print(list(W))
for n in ["pelvis","spine","chest","neck","head","upperarm.L","forearm.L","hand.L","thigh.L","shin.L","foot.L","toe.L","eyes","jaw","soft_chest","soft_belly","soft_glute.L","thumb1.L","index1.L"]:
    if n in W:
        w=W[n]; c=(P*w[:,None]).sum(0)/max(w.sum(),1e-9); m=w>0.5
        print(n, "cen",c.round(3),"n>0.5",m.sum(), "z",P[m,2].min().round(3) if m.any() else None,P[m,2].max().round(3) if m.any() else None, "wsum",w.sum().round(1))
print("bbox",P.min(0).round(3),P.max(0).round(3))
tot=sum(W[n] for n in W if not n.startswith("soft_") and n not in("eyes","jaw")); print("tot min/max",tot.min(),tot.max(), (tot<0.5).sum())
# пересечения весов по высоте
for a_,b_ in (("pelvis","spine"),("spine","chest"),("chest","neck"),("neck","head"),("pelvis","thigh.L")):
    m=(W[a_]>0.25)&(W[b_]>0.25); print(a_,b_,"cross z",P[m,2].mean().round(3) if m.any() else None, "y", P[m,1].mean().round(3) if m.any() else None, m.sum())
h=bpy.data.objects["hair"].data; NC=len(h.curves); NP=len(h.points); Q=np.zeros(NP*3,np.float32); h.attributes["position"].data.foreach_get("vector",Q); Q=Q.reshape(NC,-1,3)
L=np.linalg.norm(np.diff(Q,axis=1),axis=2).sum(1); print("hair len pct",np.percentile(L,[0,10,50,90,100]).round(3))
print("root z pct",np.percentile(Q[:,0,2],[0,10,50,90,100]).round(3),"tip z pct",np.percentile(Q[:,-1,2],[0,10,50,90,100]).round(3))
print("tip y pct",np.percentile(Q[:,-1,1],[0,10,50,90,100]).round(3),"tip |x| pct",np.percentile(abs(Q[:,-1,0]),[0,10,50,90,100]).round(3))
hm=bpy.data.objects["helmet"]; HP=np.array([v.co[:] for v in hm.data.vertices]); print("helmet bbox",HP.min(0).round(3),HP.max(0).round(3))
print([a.name for a in h.attributes])
