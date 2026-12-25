import json,struct,numpy as np
CT={5123:'<u2',5125:'<u4',5126:'<f4',5121:'u1',5120:'i1',5122:'<i2'}; NC={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}
class G:
    def __init__(s,f):
        b=open(f,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; s.J=json.loads(b[20:20+n]); s.B=b[28+n:]
    def acc(s,i):
        a=s.J['accessors'][i]; v=s.J['bufferViews'][a['bufferView']]; o=v.get('byteOffset',0)+a.get('byteOffset',0); t=CT[a['componentType']]; c=NC[a['type']]; w=np.dtype(t).itemsize*c; st=v.get('byteStride',0) or w
        return np.ndarray((a['count'],c),t,s.B,o,(st,np.dtype(t).itemsize)).copy()
