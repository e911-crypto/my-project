# Тон Godot 4.8 (AgX, кривая _curve, насыщенность) расчётом по линейному кадру (.exr ×0,02). Проверка: сравнение с кадром игры при её же настройках
import sys,os; os.environ['OPENCV_IO_ENABLE_OPENEXR']='1'; sys.path.insert(0,'@S@/cv_site')
import cv2,numpy as np
IN=np.array([[0.856627153315983,0.0951212405381588,0.0482516061458583],[0.137318972929847,0.761241990602591,0.101439036467562],[0.11189821299995,0.0767994186031903,0.811302368396859]])
S2R=np.array([[0.6274,0.3293,0.0433],[0.0691,0.9195,0.0113],[0.0164,0.0880,0.8956]]); R2S=np.linalg.inv(S2R)
OUT=np.linalg.inv(np.array([[0.899796955911611,0.0871996192028351,0.013003424885555],[0.11142098895748,0.875575586156966,0.0130034248855548],[0.11142098895748,0.0871996192028349,0.801379391839686]]))
def s2l(x): return np.where(x<=0.04045,x/12.92,((x+0.055)/1.055)**2.4)
def l2s(x): x=np.clip(x,0,1); return np.where(x<=0.0031308,x*12.92,1.055*x**(1/2.4)-0.055)
def curve(x,contrast,white):
    # кривая Тимоти Лоттеса с белым и контрастом: середина 0,18 остаётся на месте
    m=0.18; a=contrast; t=1.0; xw=white
    return np.clip(x,0,None)
def agx(lin,ex,contrast=1.25,white=16.29):
    c=lin*ex; c=c@S2R.T@IN.T; c=np.maximum(c,1e-10); lo,hi=-12.47393,4.026069; x=np.clip((np.log2(c)-lo)/(hi-lo),0,1)
    x2=x*x; x4=x2*x2; y=15.5*x4*x2-40.14*x4*x+31.96*x4-6.868*x2*x+0.4298*x2+0.1191*x-0.00232
    if contrast!=1.25: y=np.clip(y,0,1); y=0.46*(y/0.46)**(contrast/1.25) if False else y+(contrast/1.25-1)*(y-0.46)*4*y*(1-y)
    y=np.clip(y,0,1)**2.2; y=y@OUT.T@R2S.T; return np.clip(y,0,1)
def tone(lin,ex,k,sat,contrast=1.25,white=16.29):
    y=l2s(agx(lin,ex,contrast,white)); 
    g=y.mean(-1,keepdims=True); y=np.clip(g+(y-g)*sat,0,1)
    return y+(y*y*(3-2*y)-y)*k
def load(f): return np.load(f.replace(".exr",".npy")).astype(np.float64)/0.02
def lab(y): return cv2.cvtColor(y.astype(np.float32),cv2.COLOR_RGB2LAB)
