# рабочая копия 4.8 → репозиторий (без .godot, heads, *.orig); печатает, что изменилось
import os,shutil,filecmp,sys
A='@S@/m48/game/'; B='/home/user/my-project/game/'; dry='--go' not in sys.argv; new=[];upd=[];gone=[]
def walk(r):
    o=set()
    for d,ds,fs in os.walk(r):
        ds[:]=[x for x in ds if x not in ('.godot','heads')]
        for f in fs:
            if not f.endswith(('.orig','.tmp')): o.add(os.path.relpath(os.path.join(d,f),r))
    return o
a,b=walk(A),walk(B)
for f in sorted(a):
    if f not in b: new.append(f)
    elif not filecmp.cmp(A+f,B+f,shallow=False): upd.append(f)
gone=sorted(b-a); print('новых',len(new),'изменено',len(upd),'нет в рабочей',len(gone)); 
sz=lambda L:sum(os.path.getsize(A+f) for f in L)/1e6
print('МБ новых %.1f, изменённых %.1f'%(sz(new),sz(upd))); big=sorted(new+upd,key=lambda f:-os.path.getsize(A+f))[:12]; print([(f,round(os.path.getsize(A+f)/1e6,1)) for f in big]); print('нет в рабочей:',gone[:40])
if not dry:
    for f in new+upd: os.makedirs(os.path.dirname(B+f),exist_ok=True); t=B+f+'.sy'; (os.link if os.path.getsize(A+f)>1e6 and f.startswith('assets/') else shutil.copy2)(A+f,t); os.replace(t,B+f)      # крупные ассеты — жёсткой ссылкой (место на диске); на месте их не переписывать
    for f in ('assets/models/buildings/canteen.lights.json','assets/models/buildings/dispatch.lights.json'):
        if f in gone: os.remove(B+f)
