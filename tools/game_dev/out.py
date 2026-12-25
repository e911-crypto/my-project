# out.py <кадр png> <имя> — файл 2560×1440 для отправки и уменьшенный вид для просмотра
import sys; sys.path.insert(0,'@S@/cv_site')
import cv2
S='@S@/'; a=cv2.imread(sys.argv[1]); assert a.shape[:2]==(1440,2560),a.shape
cv2.imwrite(S+'show/mesta/'+sys.argv[2]+'.jpg',a,[1,95]); cv2.imwrite(S+'m48/v/'+sys.argv[2]+'_s.jpg',cv2.resize(a,(1600,900),interpolation=cv2.INTER_AREA),[1,92]); print('ok',a.mean().round(1))
