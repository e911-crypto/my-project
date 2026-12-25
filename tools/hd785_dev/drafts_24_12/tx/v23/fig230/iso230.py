"""калибровка рис. 230 (изометрия) по отверстиям рамы: u = u0 + c·k·(−z − x), v = v0 + k·(0,5·(−z + x) − y); центры пятен — по картинке"""
import cv2,os,numpy as np
S=os.environ['S']; a=cv2.imread(S+'/cat/fig_230.png',0)
P=[('бобышка 1',(1.0302,2.765,2.5),(291,445)),('бобышка 2',(1.0302,2.53,2.5),(290,479.5)),('бобышка 3',(1.0302,2.685,2.335),(312,463)),('бобышка 4',(1.0302,2.570,2.335),(313,483)),
('плита КПП 1',(.788,1.701,1.582),(437,652)),('плита КПП 2',(.788,1.731,1.434),(457,660)),('бак 1',(.788,1.875,.6205),(562,698)),('бак 2',(.788,1.9015,.479),(580,705)),('бак 3',(.788,1.9005,-.0755),(651,746)),('бак 4',(.788,1.9005,-.2165),(670,757)),('короткий',(.788,1.600,-.149),(660,796)),('труба',(.79,2.37,-2.01),(904,823))]
def blob(uv,r=6):
    u,v=map(int,uv); w=a[v-r:v+r+1,u-r:u+r+1]<128; n,l,s,c=cv2.connectedComponentsWithStats(w.astype(np.uint8),connectivity=8); 
    best=max(range(1,n),key=lambda i:s[i][4]) if n>1 else 0; x,y,ww,hh=s[best][:4]; return (u-r+x+(ww-1)/2,v-r+y+(hh-1)/2) if n>1 and ww<11 and hh<13 else uv
c=np.sqrt(3)/2
def rows(x,y,z): return [[c*(-z-x),1,0],[.5*(-z+x)-y,0,1]]
def fit(Q):
    A=np.array(sum((rows(*p) for _,p,_ in Q),[])); b=np.array([w for *_,uv in Q for w in uv],float); s=np.linalg.lstsq(A,b,rcond=None)[0]; r=(A@s-b).reshape(-1,2); return s,r
Q=[(n,p,blob(uv) if n!='труба' else uv) for n,p,uv in P]; k,r=fit(Q)
def proj(p): return np.array(rows(*p))@k
def zy(u,v,x): Z=(u-k[1])/(k[0]*c)+x; z=-Z; y=.5*(Z+x)-(v-k[2])/k[0]; return z,y
def zx(u,v,y):
    m=(u-k[1])/(k[0]*c); n=2*((v-k[2])/k[0]+y); return -(m+n)/2,(n-m)/2      # z, x при известной высоте
if __name__=='__main__':
    print('масштаб %.1f пкс/м'%k[0]); 
    for (n,p,uv),e in zip(Q,r): print(n,uv,'невязка %.1f %.1f пкс'%tuple(e))
