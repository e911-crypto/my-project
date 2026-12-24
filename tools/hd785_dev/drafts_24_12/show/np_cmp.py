import cv2,numpy as np
O='/tmp/claude-0/s/980377828174/scratchpad/w520/show/'
m=cv2.imread(O+'np_front.png'); s=1600/0.16; w,h=0.144*s,0.076*s; x0,y0=800-w/2,440-h/2
M=cv2.getPerspectiveTransform(np.float32([(x0,y0),(x0+w,y0),(x0+w,y0+h),(x0,y0+h)]),np.float32([(0,0),(1440,0),(1440,780),(0,780)])); r=cv2.warpPerspective(m,M,(1440,780)); cv2.imwrite(O+'np_model_rect.png',r)
p=cv2.imread(O+'np_1609.png'); a=cv2.cvtColor(p,cv2.COLOR_BGR2GRAY).astype(float); b=cv2.cvtColor(r,cv2.COLOR_BGR2GRAY).astype(float)
Z={'EAC':(120,40,240,160),'MODEL':(535,45,670,85),'HD785-7':(550,98,815,158),'SERIAL No.':(80,208,250,250),'серийный':(280,198,575,256),'MONTH/YEAR':(675,202,988,245),'дата':(995,188,1250,247),'ENGINE POWER':(730,275,985,315),'895':(996,262,1110,320),'kW':(1335,275,1386,314),'PIN подпись':(28,368,490,408),'PIN':(556,350,1384,404),'штрихкод':(545,408,1395,484),'MANUFACTURER':(30,493,312,530),'строка 1':(335,488,1376,534),'строка 2':(335,538,1336,582),'строка 3':(335,590,800,632),'KOMATSU':(175,695,475,768),'номер':(1070,722,1266,766)}
for k,(x0,y0,x1,y1) in Z.items():
    A=cv2.GaussianBlur(a,(0,0),1.5); Bq=cv2.GaussianBlur(b,(0,0),1.5); T=Bq[y0:y1,x0:x1].astype(np.float32); d=12
    X0,Y0=max(0,x0-d),max(0,y0-d); q=cv2.matchTemplate(A[Y0:y1+d,X0:x1+d].astype(np.float32),T,cv2.TM_CCOEFF_NORMED); _,v,_,l=cv2.minMaxLoc(q); print('%-12s совпадение %.2f сдвиг %+.1f, %+.1f мм'%(k,v,(l[0]+X0-x0)*.1,(l[1]+Y0-y0)*.0974))
