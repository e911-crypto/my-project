import bpy,json,re,sys,collections
d=json.load(open(__import__('os').environ['HD785_ROOT']+'/data/catalog_hd785.json')); by=collections.Counter(); sub=0
for f in ('acR.blend','xo.blend'):
    bpy.ops.wm.open_mainfile(filepath=f)
    for o in bpy.data.objects:
        if o.type!='MESH': continue
        if o.get('sub'): sub+=1; continue
        t,p,g=o.name.split('@')[:3]; by[(p,re.sub(r'\.\d+$','',g))]+=1
print('sub',sub,'всего',sum(by.values()))
for f in d['figs']:
    if not re.match('H3530|H3410-03600[2456]$',f['no']): continue
    T=G=0; miss=[]
    A=2 if f['no'] in ('H3530-011002','H3530-011007') else 1
    for pos,n,nm,q,_ in f['r']:
        q=int(q or 0)
        if not n: T+=q*(2 if f['no']=='H3410-036005' else 1); continue
        if 'Assembly' in nm and n in ('721-32-10C71','561-60-82100','706-73-85600'): continue
        q*= (1 if (A==2 and pos in ('12','13','14')) else A)*(2 if (f['no']=='H3410-036005' and n!='561-60-62110') else 1); g=by[(n,f['no'])]; T+=q; G+=min(g,q)
        if g<q: miss.append('%s %s %s %d/%d'%(pos,n,nm[:14],g,q))
    if f['no']=='H3410-036005': G+=by[('(706-73-85600)',f['no'])]
    print(f['no'],'%d/%d'%(G,T),'; '.join(miss))
