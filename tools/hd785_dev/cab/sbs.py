import os as _os, sys as _sys
_H = _os.path.dirname(_os.path.abspath(__file__)); _R = _os.path.normpath(_os.path.join(_H, "..", "..", "..")); _sys.path[:0] = [_os.path.join(_R, "tools", "blender"), _H]      # корень проекта — от места файла
import sys; from PIL import Image
o,*P=sys.argv[1:]; I=[Image.open(p).convert("RGB") for p in P]; h=min(max(i.height for i in I),760); I=[i.resize((round(i.width*h/i.height),h),Image.LANCZOS) for i in I]
S=Image.new("RGB",(sum(i.width for i in I)+10*(len(I)-1),h),"white"); x=0
for i in I: S.paste(i,(x,0)); x+=i.width+10
S.save(o); print(S.size)
