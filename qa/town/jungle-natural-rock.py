"""Original seamless, stylized weathered rainforest bedrock material for native rooms.
No architectural courses: irregular angular fracture planes and localized moss weathering.
Authoring only; the native game consumes the resulting ELRNAT.JPG.
"""
import io,math,random
import numpy as np
from PIL import Image
def rock():
    N=256
    u,v=np.meshgrid(np.arange(N)/N,np.arange(N)/N)
    x=u+.012*np.sin(2*math.pi*(v*2+u))+.009*np.sin(2*math.pi*(u*4-v*3))
    y=v+.013*np.sin(2*math.pi*(u*2-v))+.008*np.cos(2*math.pi*(u*3+v*5))
    rng=random.Random(55381);seeds=[(rng.random(),rng.random(),rng.uniform(-.13,.14))for i in range(10)]
    ds=[]
    for a,b,c in seeds:
        dx=np.abs((x-a+.5)%1-.5);dy=np.abs((y-b+.5)%1-.5)
        ds.append((dx*dx+dy*dy*.82)**.5)
    ds=np.asarray(ds);rank=np.argsort(ds,axis=0);ix=rank[0];d0=np.take_along_axis(ds,rank[0:1],axis=0)[0];d1=np.take_along_axis(ds,rank[1:2],axis=0)[0]
    val=np.asarray([p[2] for p in seeds])[ix]
    noise=.042*np.sin(2*math.pi*(u*5+v*3))+.034*np.cos(2*math.pi*(u*7-v*4))+.022*np.sin(2*math.pi*(u*17+v*13))
    strata=.023*np.sin(2*math.pi*(u*3+v*11+.12*np.sin(2*math.pi*u*3)))
    stone=np.stack((103+val*85+noise*90,105+val*87+noise*95,97+val*92+noise*88),axis=2)
    moss=np.clip((.54*np.sin(2*math.pi*(u+v*2))+.43*np.cos(2*math.pi*(u*3-v))+.18*np.sin(2*math.pi*(u*7+v*5))-.43)*1.72,0,.58)
    stone=stone*(1-moss[:,:,None])+np.array([76,94,53])[None,None,:]*moss[:,:,None]
    fracture_strength=np.clip(.36+.31*np.sin(2*math.pi*(u*2-v*3))+.18*np.cos(2*math.pi*(u*7+v*4)),.09,.77)
    crack=np.exp(-((d1-d0)/.0076)**2)*fracture_strength
    bevel=np.exp(-((d1-d0-.015)/.0056)**2)*.045
    stone=stone*(1-crack[:,:,None]+bevel[:,:,None]+strata[:,:,None])
    return Image.fromarray(np.uint8(np.clip(stone,0,255)),"RGB")
if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("output");a=p.parse_args();rock().save(a.output,"JPEG",quality=94,subsampling=0)
