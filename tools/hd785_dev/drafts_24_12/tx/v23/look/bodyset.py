import bpy,os,collections,re,numpy as np
from mathutils import Vector
R=os.environ['R']
with bpy.data.libraries.load(R+'/show/show_v22.blend') as (s,d): d.collections=['body']; al=list(s.objects)
B=d.collections[0]; bn={o.name for o in B.all_objects}; print('в body',len(bn)); c=collections.Counter(re.sub(r'\.\d+$','',n).split('@')[2] if n.count('@')>=2 else n for n in bn); print(c.most_common(40))
out=[n for n in al if ('T31' in n) and n not in bn]; print('T31 не в body',collections.Counter(re.sub(r'\.\d+$','',n) for n in out).most_common(80))
