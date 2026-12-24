import json,os,subprocess,concurrent.futures as cf
D=os.environ['S']+'/merge/game/assets/textures/'
A={'herringbone_pavement':'4k','brick_pavement_02':'2k'}
J=[]
for a,r in A.items():
    d=json.loads(subprocess.run(['curl','-sS','-m','30','-A','asset-fetch/1.0','https://api.polyhaven.com/files/'+a],capture_output=True).stdout); os.makedirs(D+a,exist_ok=True); print(a,list(d)[:12])
    for k,n in (('Diffuse','diff'),('nor_gl','nor'),('arm','arm')): J.append((d[k][r]['jpg']['url'],f'{D}{a}/{n}.jpg'))
def g(j): subprocess.run(['curl','-sS','--fail','--retry','3','-m','100','-A','asset-fetch/1.0',j[0],'-o',j[1]],check=True); return j[1].split('/')[-2:],os.path.getsize(j[1])//1024
with cf.ThreadPoolExecutor(9) as ex:
    for x in ex.map(g,J): print(x)
