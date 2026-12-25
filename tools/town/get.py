# get.py <разрешение> <имя…> — модели Poly Haven (glTF)
import urllib.request,json,os,sys,concurrent.futures as cf
S='/tmp/claude-0/s/858335381994/scratchpad/ph/src/'; H={'User-Agent':'asset-fetch/1.0'}
def rd(u): return urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=90).read()
def one(a):
    r,n=a; d=S+n+'/'
    try:
        j=json.loads(rd(f'https://api.polyhaven.com/files/{n}'))['gltf']; r=r if r in j else sorted(j)[0]; g=j[r]['gltf']; os.makedirs(d,exist_ok=True); L=[(n+'.gltf',g['url'],g['size'])]+[(k,v['url'],v['size']) for k,v in g.get('include',{}).items()]; t=0
        for k,u,s in L:
            f=os.path.normpath(d+k); assert f.startswith(d); os.makedirs(os.path.dirname(f),exist_ok=True)
            if not os.path.exists(f) or os.path.getsize(f)!=s: open(f,'wb').write(rd(u))
            t+=s
        return f'{n} {r} {t/1e6:.1f} МБ'
    except Exception as e: return f'{n} ОШИБКА {e}'
if __name__=='__main__':
    with cf.ThreadPoolExecutor(8) as x:
        for q in x.map(one,[(sys.argv[1],n) for n in sys.argv[2:]]): print(q,flush=True)
