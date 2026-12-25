# town_logic.py <map.json> — логика генплана: связность дорожек, тупики, подход к дверям, предметы на проезде
import sys,json,numpy as np
from collections import Counter
d=json.load(open(sys.argv[1])); NX,NZ=430-86,262-60; K=np.array(d['K']).reshape(NZ,NX); L=np.array(d['L']).reshape(NZ,NX); H=np.array(d['H']).reshape(NZ,NX)
walk=np.isin(K,[1,4,5,6])|(L>0); lab=np.zeros_like(K); n=0; X=lambda i:i+86; Z=lambda j:j+60; comp=[]
for j in range(NZ):
    for i in range(NX):
        if not walk[j,i] or lab[j,i]: continue
        n+=1; st=[(j,i)]; lab[j,i]=n; c=[]
        while st:
            a,b=st.pop(); c.append((a,b))
            for da in(-1,0,1):
                for db in(-1,0,1):
                    q,w=a+da,b+db
                    if 0<=q<NZ and 0<=w<NX and walk[q,w] and not lab[q,w]: lab[q,w]=n; st.append((q,w))
        comp.append(c)
comp.sort(key=len,reverse=True); print('связных частей',len(comp),[len(c) for c in comp[:8]])
for c in comp[1:]:
    if len(c)>=6: a=np.array(c); print('  отдельный участок',len(c),'м² около x',X(a[:,1].mean().round(1)),'z',Z(a[:,0].mean().round(1)),'вид',Counter(K[a[:,0],a[:,1]]).most_common(2))
# двери: у каждой в 1,6 м должно быть покрытие
nm=Counter(); bad=[]
for o in d['o']:
    p=o[0]; 
    if '_doors' in p and p.count('/')>=3:
        cx,cz=(o[1]+o[4])/2,(o[3]+o[6])/2; j,i=int(round(cz))-60,int(round(cx))-86
        if o[5]-o[2]<1.7: continue
        w=K[max(j-2,0):j+3,max(i-2,0):i+3]
        if not (w==9).all() and not np.isin(w,[1,4,5,6]).any() and L[j,i]<=0: bad.append((p.split('/')[-2],round(cx,1),round(cz,1)))
print('двери без подхода',len(bad),bad[:20])
# мелкие предметы (выше 0,3 м, меньше 3 м в плане) на проезжей части и на дорожке по её середине
on=Counter(); ex={}
for o in d['o']:
    w,h,q=o[4]-o[1],o[5]-o[2],o[6]-o[3]
    if h<.3 or w>3 or q>3 or w<.05: continue
    cx,cz=(o[1]+o[4])/2,(o[3]+o[6])/2; j,i=int(round(cz))-60,int(round(cx))-86
    if not(0<=j<NZ and 0<=i<NX): continue
    if o[2]>H[j,i]+1.2: continue
    if L[j,i]>0 or K[j,i]==6:
        k='/'.join(p for p in o[0].split('/')[4:7]); on[k]+=1; ex.setdefault(k,[]).append((round(cx,1),round(cz,1)))
print('на проезжей части / хоздворе:')
for k,v in on.most_common(40): print('  ',v,k,ex[k][:5])
