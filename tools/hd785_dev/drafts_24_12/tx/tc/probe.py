"""probe.py — проба тел внутренностей по одному: открытые рёбра, род, объём, время."""
import bpy, bmesh, sys, time, traceback
import hd785_tc_internals as I, hd785_eng_lib as EL
import numpy as np, hd785_sdf as SD
def rep(n, bm, t):
    q=bm.copy(); bmesh.ops.triangulate(q,faces=q.faces[:]); q.verts.index_update(); F=np.array([[v.index for v in f.verts] for f in q.faces]); sh=SD.shells(F,len(q.verts)); g=[SD.euler(F[s]) for s in sh[:4]]
    X=[v.co for v in q.verts]; b=[(min(c[i] for c in X)*1e3,max(c[i] for c in X)*1e3) for i in range(3)]
    print("%-10s граней %6d оболочек %2d (откр., род) %s объём %.1f см³ u %.1f…%.1f  %.1f с"%(n,len(F),len(sh),g,EL.vol(bm)/1e3,b[0][0],b[0][1],time.time()-t),flush=True); q.free()
want=sys.argv[1].split(",")
J=dict(turbine=I.turbine_bm,pump=I.pump_bm,stator=I.stator_bm,freewheel=I.freewheel,shaft=I.shaft_bm,boss=I.boss_bm,case=I.case_bm,housing=I.housing_bm,piston=I.piston_bm,disc=lambda:I.disc_bm(*I.DISCS[0]),
 plate=lambda:I.tooth(*I.PLATES[0],159.0,203.0,210.0,I.Z_PLATE,0.45,0.0785),b71=lambda:I.ball_brg(I.R_BRG71,16,True),b11550=lambda:I.ball_brg((42.42,74.97,-313.4,-285.6,19.8,58.7),11),nut=lambda:I.round_nut(-147.2,-130.7,65.02,88.0),
 snap=lambda:I.split("snap08530",14.0),taper=lambda:I.taper_brg(-437.95,-369.05,32.52,62.47,(0,0)),nut2=lambda:I.round_nut(-453.8,-439.05,31.02,45.0,4,(0,0),(2.0,2.0),4.0,8.0),cov108=lambda:I.cover_bm(108),cov91=lambda:I.cover_bm(91))
def gear(i):
    pn,z,a,dc=I.pto_centres()[i]; g,c,_=I.gear_bm(z,a,dc); EL.boolean(g,c,"DIFFERENCE"); return g
J["gear108"]=lambda:gear(0); J["gear91"]=lambda:gear(2)
for n in (J if want==["all"] else want):
    t=time.time()
    try: rep(n,J[n](),t)
    except Exception as e: print("СБОЙ",n,repr(e)[:300]); traceback.print_exc(limit=-3)
