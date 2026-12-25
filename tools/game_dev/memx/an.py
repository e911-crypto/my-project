import sys,re,collections,numpy as np
pid=sys.argv[1]; M=[]
for l in open(f'/proc/{pid}/maps'):
    p=l.split(); 
    if len(p)>5 and ('.so' in p[5] or 'Godot' in p[5]): a,b=[int(x,16) for x in p[0].split('-')]; M.append((a,b,int(p[2],16),p[5].split('/')[-1]))
D=np.fromfile('@S@/m48/memx/s.bin',dtype='<u8').reshape(-1,4096)
print(D.shape,'доля нулевых слов',(D==0).mean())
C=collections.Counter()
for a,b,o,n in M:
    q=D[(D>=a)&(D<b)]
    for v,c in zip(*np.unique(q-a+o,return_counts=True)): C[(n,int(v))]+=int(c)
for (n,v),c in C.most_common(24): print(c,n,hex(v))
B=D.tobytes(); T=collections.Counter(m.group().decode('latin1') for m in re.finditer(rb'[A-Za-z_][A-Za-z0-9_.:]{6,40}',B)); print(T.most_common(70))
# типы блоков: по первым словам
H=collections.Counter()
for r in D: H[tuple('0' if x==0 else 'p' if (x>>40)==0x7f>>0 or (x>>32)>0x7000 else 's' for x in r[:6])]+=1
print(H.most_common(8))
