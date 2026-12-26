import sys,struct,json
d=open(sys.argv[1],'rb').read(); n=struct.unpack('<I',d[12:16])[0]; g=json.loads(d[20:20+n])
print('узлов',len(g.get('nodes',[])),'сеток',len(g.get('meshes',[])),'материалов',len(g.get('materials',[])),'картинок',len(g.get('images',[])),'анимаций',len(g.get('animations',[])))
A=g['accessors']; use={}
for i,m in enumerate(g.get('meshes',[])):
    t=sum((A[p['indices']]['count'] if 'indices' in p else A[p['attributes']['POSITION']]['count'])//3 for p in m['primitives'])
    bb=[A[p['attributes']['POSITION']] for p in m['primitives']]
    mn=[min(b['min'][q] for b in bb) for q in range(3)]; mx=[max(b['max'][q] for b in bb) for q in range(3)]
    use[i]=(m.get('name','')[:36],t,[round(mx[q]-mn[q],2) for q in range(3)],[p.get('material') for p in m['primitives']])
L=int(sys.argv[2]) if len(sys.argv)>2 else 40
for i,v in sorted(use.items(),key=lambda q:-q[1][1])[:L]: print(i,*v)
print([ (m.get('name','')[:22]) for m in g.get('materials',[])][:60])
