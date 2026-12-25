import random,sys,struct,collections,re
pid=sys.argv[1]; R=[]; M=[]
for l in open(f'/proc/{pid}/maps'):
    p=l.split(); a,b=[int(x,16) for x in p[0].split('-')]; nm=p[5] if len(p)>5 else ''
    if nm=='' and 'rw' in p[1] and b-a>(1<<21): R.append((a,b))
    if nm.startswith('/') and '.so' in nm or 'Godot' in nm: M.append((a,b,int(p[2],16),nm))
tot=sum(b-a for a,b in R); print('анонимных',len(R),tot>>20,'МБ'); random.seed(3); f=open(f'/proc/{pid}/mem','rb',0); out=open('@S@/m48/memx/s.bin','wb'); idx=[]
n=0
for i in range(1400):
    q=random.randrange(tot)
    for a,b in R:
        if q<b-a: break
        q-=b-a
    ad=a+(q&~32767)
    try: f.seek(ad); d=f.read(32768)
    except OSError: continue
    if d.count(0)==len(d): n+=1; continue
    idx.append((ad,out.tell())); out.write(d)
print('пустых',n,'снято',len(idx)); C=collections.Counter(); K=collections.Counter()
D=open('@S@/m48/memx/s.bin','rb').read()
for ad,o in idx:
    w=struct.unpack('<4096Q',D[o:o+32768]); hit=0
    for x in w:
        for a,b,off,nm in M:
            if a<=x<b: C[(nm.split('/')[-1],x-a+off)]+=1; hit+=1; break
    z=sum(1 for x in w if x==0); K[(z*8//4096, min(9,hit*10//400))]+=1
for k,v in C.most_common(25): print(v,k[0],hex(k[1]))
print('доля нулей/указателей',sorted(K.items(),key=lambda t:-t[1])[:12])
