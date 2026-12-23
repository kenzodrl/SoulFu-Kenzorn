"""Seamless stylized countryside cubemap at native 128px size.
The six face images share one continuous direction-space landscape function.
"""
from pathlib import Path
import numpy as np
from PIL import Image
P=Path(__file__).parent/'art';P.mkdir(exist_ok=True)
n=128
x,y,z=(-200,200),(-200,200),(-100,100)
v=np.array([(x[i>>2],y[(i>>1)&1],z[(i&1)^((i>>1)&1)]) for i in range(8)],float)
faces=[(1,2,6,5),(5,4,0,1),(3,0,4,7),(6,7,4,5),(1,0,3,2),(2,3,7,6)]
order=[4,3,5,2,0,1]
u,w=np.meshgrid(np.linspace(0,1,n),np.linspace(0,1,n))
def blend(a,b,t):return np.array(a)*(1-t[...,None])+np.array(b)*t[...,None]
for face,slot in zip(faces,order):
 p=v[list(face)];d=p[0]*(1-u[...,None])*(1-w[...,None])+p[1]*(1-u[...,None])*w[...,None]+p[2]*u[...,None]*w[...,None]+p[3]*u[...,None]*(1-w[...,None])
 d/=np.linalg.norm(d,axis=2)[...,None];a=np.arctan2(d[:,:,1],d[:,:,0]);e=np.arcsin(d[:,:,2])
 # Soft sky gradient over gently rolling distant ridges. Periodic azimuth functions yield seamless corners.
 rgb=blend((180,211,205),(77,135,188),np.clip(e/.9,0,1))
 cloud=(np.sin(d[:,:,0]*17+d[:,:,2]*11)+np.sin(d[:,:,1]*23+d[:,:,0]*4)+.5*np.sin(d[:,:,1]*39-d[:,:,2]*28))/2.5
 ct=np.clip((cloud-.4)*1.4,0,.72)*np.clip((e-.10)*5,0,1)
 rgb=rgb*(1-ct[...,None])+np.array((239,238,220))*ct[...,None]
 # Several receding hill ridges, green and blue-gray, rather than enormous photorealistic mountains.
 for h,c1,c2 in [
  (.11+.06*np.sin(3*a+.5)+.025*np.sin(7*a), (109,148,138),(145,178,164)),
  (.055+.045*np.sin(4*a+2)+.018*np.cos(9*a), (78,118,99),(118,157,116)),
  (-.045+.035*np.sin(5*a)+.018*np.cos(13*a+2),(68,105,64),(109,148,82))]:
  alpha=np.clip((h-e)*120,0,1);col=blend(c1,c2,np.clip((h-e)*4,0,1))
  rgb=rgb*(1-alpha[...,None])+col*alpha[...,None]
 # Undulating grassy lowland smoothly meets the 3D ground at the far edge.
 t=np.clip((-e-.13)*1.7,0,1);floor=blend((107,146,67),(119,161,67),.5+.5*np.sin(7*a+5*e))
 rgb=rgb*(1-t[...,None])+floor*t[...,None]
 Image.fromarray(np.uint8(np.clip(rgb,0,255))).save(P/f'SKYBOX1{slot+1}.png')
