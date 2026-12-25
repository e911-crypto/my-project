import sys,bpy,numpy as np
im=bpy.data.images.load(sys.argv[1]); w,h=im.size; a=np.empty(w*h*im.channels,np.float32); im.pixels.foreach_get(a); a=a.reshape(h,w,im.channels)[::-1,:,:3]; np.save(sys.argv[1][:-4]+'.npy',a); print(a.shape,a.mean((0,1)),a.max())
