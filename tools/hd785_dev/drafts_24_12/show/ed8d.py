exec(open('/tmp/claude-0/s/980377828174/scratchpad/w520/show/ed8.py').read().split("ed('hd785_frame_dims.py'")[0])
ed('hd785_frame_v3.py',[
 ('o + u * (W - 0.018) + n * 0.017 - v * 0.014, u, n, v, [(-0.015, -0.0175), (0.015, -0.0175), (0.015, 0.008), (0.008, 0.015), (-0.008, 0.015), (-0.015, 0.008)], 0.028,',
  'o + u * (W - 0.008) + n * 0.0135 - v * 0.012, u, n, v, [(-0.015, -0.0140), (0.015, -0.0140), (0.015, 0.006), (0.008, 0.013), (-0.008, 0.013), (-0.015, 0.006)], 0.024,')])
s=open(T+'hd785_mounts.py',encoding='utf-8').read()
s=s.replace('H_UP, H_LO, R_UP, R_LO = 0.0293, 0.0230, 0.0490, 0.0385 ','H_UP, H_LO, R_LO = 0.0293, 0.0230, 0.0385 '); 
assert s.count('def _cushion(bm, c):')==1; s=s.replace('def _cushion(bm, c):','def _cushion(bm, c, R_UP):').replace('_cushion(bm, Vector((x, yt - H_LO - 0.0002, s * z)))','_cushion(bm, Vector((x, yt - H_LO - 0.0002, s * z)), S["r"])')
s=s.replace('pn="569-01-81130", tag=','r=0.0490, pn="569-01-81130", tag=').replace('pn="287-01-18340", tag=','r=0.0470, pn="287-01-18340", tag=')
open(T+'hd785_mounts.py','w',encoding='utf-8').write(s)
