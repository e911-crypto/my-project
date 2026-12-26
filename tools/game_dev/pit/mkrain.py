import sys; sys.path.insert(0,'/tmp/claude-0/s/718508550657/scratchpad/m48/pit')
from cabv import cab, C
h='6:1:9:rain:0:0:0:1:'
out=[]
def a(n,v,name): out.append(f'|{n}:{h}{v}|{name}')
hd=[k for k in C if k.startswith('7')]
k0=sys.argv[1] if len(sys.argv)>1 else hd[0]
a('r_kpp','344.4,-998.35,151.3,-22,3,4.2,50','133_blok_kondicioner_dozhd')
a('r_hd',cab(k0,28,2,9.5,58,-1.2),'134_samosval_dozhd')
if 'ЭКС-1' in C: a('r_ex',cab('ЭКС-1',30,2,13.0,60,-0.5),'135_ekskavator_dozhd')
g=[k for k in C if k in('В-1','121','ZL50G-1','SD32-1')]
if g: a('r_gr',cab(g[0],35,3,7.0,58,-0.8),'136_dozhd_tehnika')
open('/tmp/claude-0/s/718508550657/scratchpad/m48/pit/ocr.txt','w').write('\n'.join(out)+'\n'); print('\n'.join(out))
