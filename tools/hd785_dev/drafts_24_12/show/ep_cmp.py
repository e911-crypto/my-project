# сверка модели с выпрямленным фото: сдвиг каждого элемента (matchTemplate, зона ±14 пкс)
import cv2,numpy as np,sys
O='/tmp/claude-0/s/980377828174/scratchpad/w520/show/'
def hp(i): g=cv2.cvtColor(i,cv2.COLOR_BGR2GRAY).astype(np.float32); return cv2.GaussianBlur(g,(0,0),1.6)-cv2.GaussianBlur(g,(0,0),14)
def run(ph,md,box,k):
    a,b=hp(cv2.imread(O+ph)),hp(cv2.imread(O+md)); 
    for n,(x0,y0,x1,y1) in box.items():
        T=b[y0:y1,x0:x1]; m=14; X0,Y0=max(0,x0-m),max(0,y0-m); A=a[Y0:y1+m,X0:x1+m]; r=cv2.matchTemplate(A,T,cv2.TM_CCOEFF_NORMED); _,v,_,p=cv2.minMaxLoc(r)
        print('%-26s совп. %.2f  сдвиг %+.2f %+.2f мм'%(n,v,(X0+p[0]-x0)*k,(Y0+p[1]-y0)*k))
N={'Engine Model':(362,185,745,245),'SAA12V140E-3':(995,185,1370,245),'Engine Serial No.':(362,278,865,335),'519382':(995,278,1190,335),'Firing Order':(362,478,740,538),'R1-L1…L4':(738,478,1520,535),'Valve lash…mm':(362,572,1155,630),'EX:':(1205,572,1300,630),'0.57 mm':(1312,572,1515,630),'Timing-TDC':(362,678,680,738),'---':(878,690,972,715),'deg.BTDC':(1148,678,1398,738),'PT:K':(1395,775,1492,815),'KOMATSU':(62,284,332,340),'Komatsu Ltd.':(78,350,292,382),'Made in Japan':(78,668,326,702)}
L={'строка %d слева'%(k+1):(126,int(84+53.1*k),534 if k<7 else 414,int(129+53.1*k)) for k in range(8)}
L.update({'строка %d справа'%(k+1):(545 if k<7 else 424,int(84+53.1*k),1045,int(129+53.1*k)) for k in range(8)}); L.update({'KOMATSU':(148,510,418,564),'Made in Japan':(452,522,730,562),'ESN':(772,522,1010,562)})
print('ШИЛЬДИК × IMG_1781'); run('rt_1781.png','eo_name.png',N,.1015); print('НАКЛЕЙКА × IMG_1780'); run('rt_1780.png','eo_label.png',L,.098)
