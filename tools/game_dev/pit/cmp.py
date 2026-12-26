# cmp.py <эталон> <проба> [карта.png] — отличие двух кадров
import sys; sys.path.insert(0,'/tmp/claude-0/s/718508550657/scratchpad/cv_site')
import cv2, numpy as np
a=cv2.imread(sys.argv[1]).astype(np.float32); b=cv2.imread(sys.argv[2]).astype(np.float32); d=np.abs(a-b).max(2)
mse=((a-b)**2).mean(); print('PSNR %.1f дБ, среднее отличие %.2f/255, точек с отличием >8: %.2f %%, >24: %.2f %%, наибольшее %d; резкость %.1f → %.1f'%(10*np.log10(65025/max(mse,1e-9)),d.mean(),(d>8).mean()*100,(d>24).mean()*100,d.max(),cv2.Laplacian(cv2.cvtColor(a.astype(np.uint8),6),cv2.CV_32F).std(),cv2.Laplacian(cv2.cvtColor(b.astype(np.uint8),6),cv2.CV_32F).std()))
if len(sys.argv)>3: cv2.imwrite(sys.argv[3],cv2.resize(np.clip(d*6,0,255).astype(np.uint8),(1280,720),interpolation=cv2.INTER_AREA))
