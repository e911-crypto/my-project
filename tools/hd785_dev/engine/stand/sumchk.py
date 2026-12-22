import re,collections,sys
f=sys.argv[1]; d=collections.defaultdict(list)
for l in open(f):
    m=re.match(r'^   ([\d.]+) (\S+?)@(.+?) (\S+?)@(.*) \[',l)
    if m: d[(m[2],m[4])].append((float(m[1]),l.strip()))
    elif not l.startswith('   ') and 'ЗАЯВКА' not in l and 'СЧЁТ' not in l: print(l.strip()[:300])
for k,v in sorted(d.items(),key=lambda q:-max(q[1])[0]): print('%6.2f ×%-3d %s | %s'%(max(v)[0],len(v),' × '.join(k),max(v)[1][:170]))
z=[l for l in open(f) if 'МАЛО' in l]; print('мало металла:',len(z)); 
for l in z: print('  ',l.strip()[21:190])
