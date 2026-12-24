import cv2,os,numpy as np
S=os.environ["S"]
for f,sg in ((414,1),(415,1),(416,1),(417,1),(419,-1),(420,-1),(421,-1)):
    p=S+"/cat/fig_%d.png"%f
    if not os.path.exists(p): print(f,"нет"); continue
    im=cv2.GaussianBlur(cv2.resize(cv2.imread(p,0),None,fx=2,fy=2,interpolation=cv2.INTER_LINEAR),(0,0),1.6); L=cv2.createLineSegmentDetector(cv2.LSD_REFINE_ADV).detect(im)[0].reshape(-1,4)/2
    out=[]
    for x0,y0,x1,y1 in L:
        l=np.hypot(x1-x0,y1-y0)
        if l<28: continue
        a=np.degrees(np.arctan2((y1-y0),(x1-x0)*sg)); a=(a+90)%180-90
        if 42<a<60:
            t=np.tan(np.radians(a))/0.57735; ya=np.degrees(np.arctan(t))-45; out.append((ya,l,(x0+x1)/2,(y0+y1)/2))
    out.sort(key=lambda q:-q[1]); w=np.array([(q[0],q[1]) for q in out]) if out else np.zeros((0,2))
    print(f,"линий",len(out),"| угол листа по длинным:",*["%.1f°(%d;%d,%d)"%q for q in out[:14]])
    if len(w): 
        s=w[np.abs(w[:,0]-np.median(np.repeat(w[:,0],w[:,1].astype(int))))<2.5]; print("     взвеш. среднее %.2f°, разброс %.2f"%(np.average(s[:,0],weights=s[:,1]),np.sqrt(np.average((s[:,0]-np.average(s[:,0],weights=s[:,1]))**2,weights=s[:,1]))))
