"""Проверка заготовок отверстий блока без построения: металл вокруг точки входа, попарные наложения."""
import sys;import os;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','blender'))
import bpy,math,importlib
from mathutils import Vector
import hd785_block as HB
L=[]
def add(tag,hs):
    for h in hs: L.append((tag,)+tuple(h))
import hd785_geartrain as HG, hd785_housing as HHS, hd785_pan as HPN
X,Y=Vector((1,0,0)),Vector((0,1,0))
add('gear',[(p,X,r,l) for p,r,l in HG.block_holes()]); add('fwh',[(p,-X,r,l) for p,r,l in HHS.block_holes()]); add('pan',[(p,Y,r,l) for p,r,l in HPN.block_holes()])
for m in ('hd785_waterpump','hd785_thermostat','hd785_oilcooler','hd785_oilfilter','hd785_fuelblock'):
    try: add(m[6:],importlib.import_module(m).block_holes())
    except Exception as e: print('ПРОПУСК',m,repr(e)[:120])
for tag,pn,p,a,kind,r in HB._small():
    if kind!='camcup': add('small '+pn,[(p,-a,r,0.012)])
import hd785_oilpump as HOP; add('pump',HOP.lug_tap_holes()+HOP.valve_tap_holes())
bad=0
for t,p,a,r,l in L:
    a=Vector(a).normalized(); p=Vector(p)
    if abs(a.x)>0.9: m=HB.side_z(p.y)-abs(p.z)-r if p.y>HB.Y_RAIL else HB.Z_RAIL-abs(p.z)-r; m=min(m,p.y-HB.Y_BOT-r) if p.y<0.3 else m
    elif abs(a.y)>0.9 and p.y<0: m=HB.Z_RAIL-abs(p.z)-r
    elif abs(a.z)>0.9: m=0.01 if abs(abs(p.z)-HB.side_z(p.y))<0.0165 else -abs(abs(p.z)-HB.side_z(p.y))
    else: continue
    if m<0.003: bad+=1; print('КРАЙ %.1f мм'%(m*1e3),t,[round(q*1e3,1) for q in p],'r %.1f'%(r*1e3))
print('отверстий',len(L),'у края или мимо:',bad)
n=0
for i in range(len(L)):
    for j in range(i+1,len(L)):
        t1,p1,a1,r1,l1=L[i];t2,p2,a2,r2,l2=L[j]
        if abs(Vector(a1).dot(Vector(a2)))>0.99:
            a=Vector(a1).normalized(); d=Vector(p2)-Vector(p1); u=d.dot(a); q=(d-a*u).length
            s2=1 if Vector(a2).dot(a)>0 else -1; lo=max(0,min(u,u+s2*l2)); hi=min(l1,max(u,u+s2*l2))
            if hi>lo and q<r1+r2+0.0015 and q>0.0008: n+=1; print('СОСЕДИ %.1f'%((q-r1-r2)*1e3),t1,[round(v*1e3) for v in p1],t2,[round(v*1e3) for v in p2])
print('сближений < 1,5 мм:',n)
