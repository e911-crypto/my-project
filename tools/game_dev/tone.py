import sys; sys.path.insert(0,'@S@/cv_site')
import cv2,numpy as np,glob
B='@S@/m48/pic/ton/'
P={'mashiny':{'асфальт':(1500,1750,2300,2050),'небо':(1200,20,1350,80),'белая крыша':(1250,1010,1400,1050),'газон':(1650,985,1780,1010),'степь':(1500,680,1700,740)},'abk':{'стена':(1200,1000,1240,1100),'асфальт':(3000,1900,3200,2000),'небо':(1300,30,1500,120),'газон':(2150,1500,2250,1530)}}
for s in P:
    for f in sorted(glob.glob(B+s+'*.png')):
        a=cv2.imread(f).astype(np.float32)/255; L=cv2.cvtColor(a,cv2.COLOR_BGR2LAB); k=a.shape[1]/3840; q=L.reshape(-1,3); C=np.hypot(q[:,1],q[:,2]); m=(a>0.985).any(2).mean()*100
        print('%-12s L ср %.0f  5/50/95 %s  цветность ср %.0f 95%% %.0f  пересвет %.1f%% чёрное %.1f%%'%(f.split('/')[-1][:-4],q[:,0].mean(),np.percentile(q[:,0],[5,50,95]).round(0).astype(int),C.mean(),np.percentile(C,95),m,(q[:,0]<4).mean()*100),' '.join('%s %s'%(n,np.median(L[int(y0*k):int(y1*k)+1,int(x0*k):int(x1*k)+1].reshape(-1,3),axis=0).round(0).astype(int).tolist()) for n,(x0,y0,x1,y1) in P[s].items()))
