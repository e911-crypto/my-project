"""Стр. 208, вид сбоку, в осях машины: z вправо убывает (перёд слева), y вверх."""
import os, sys, cv2, numpy as np
S=os.environ['S']; A=cv2.imread(S+'/man/p600-0208.png',0); K=243.8*2
def uv(z,y): return ((2.37-y)*243.8+1494.27+204)*2, ((z+2.01)*243.8+607.24+415)*2     # u (столбец), v (строка)
def view(name,z0,z1,y0,y1,s,step=.1):
    W,H=int((z1-z0)*s),int((y1-y0)*s); xx,yy=np.meshgrid(np.arange(W),np.arange(H)); z=z1-xx/s; y=y1-yy/s; u,v=uv(z,y)
    im=cv2.cvtColor(cv2.remap(A,u.astype(np.float32),v.astype(np.float32),cv2.INTER_CUBIC),cv2.COLOR_GRAY2BGR)
    for g in np.arange(np.ceil(z0/step)*step,z1,step): x=int((z1-g)*s); cv2.line(im,(x,0),(x,H),(190,190,255),1); cv2.putText(im,'%.2f'%g,(x+2,12),0,.42,(0,0,255),1)
    for g in np.arange(np.ceil(y0/step)*step,y1,step): q=int((y1-g)*s); cv2.line(im,(0,q),(W,q),(255,190,190),1); cv2.putText(im,'%.2f'%g,(2,q-2),0,.42,(255,0,0),1)
    return im,(z1,y1,s)
def ln(im,f,z0,z1,c,o): 
    zz,yy,s=o; cv2.line(im,(int((zz-z0)*s),int((yy-f(z0))*s)),(int((zz-z1)*s),int((yy-f(z1))*s)),c,1,cv2.LINE_AA)
if __name__=='__main__':
    old=lambda z: 2.013-0.1963*(z+1.5); new=lambda z: old(z) if z<=-.75 else 1.866+(1.446-1.866)*(z+.75)/2.505; top=lambda z: 2.565-.1827*(z+1.4)
    for nm,a,b,c,d in (('r208a',-1.75,-0.45,1.75,2.65),('r208b',0.75,2.05,1.25,2.15),('r208c',-0.6,0.8,1.45,2.45)):
        im,o=view('',a,b,c,d,1000)
        ln(im,old,a,b,(0,160,0),o); ln(im,new,a,b,(0,0,255),o); ln(im,top,a,b,(0,0,255),o); cv2.imwrite(S+'/man/%s.png'%nm,im)
