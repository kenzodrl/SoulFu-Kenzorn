"""Edit only the bear mesh; keep UVs, bones, weights, topology and all clips."""
import bpy
def smooth(x,a,b):
    u=max(0.,min(1.,(x-a)/(b-a)))
    return u*u*(3-2*u)
m=bpy.data.objects['s0.mesh'].data
for v in m.vertices:
    x,y,z=v.co
    f=-y
    # Broad shoulders and a compact grizzly skull, not a long canine muzzle.
    head=smooth(f,1.45,2.55)*smooth(z,1.95,2.65)
    hump=smooth(f,-.4,.8)*(1-smooth(f,1.5,2.4))*smooth(z,1.15,2.5)
    paw=(1-smooth(z,.40,1.0))*smooth(abs(x),.36,.75)
    cx=1.0 if x>=0 else -1.0
    nx=x*(1+.17*head+.085*hump)
    nx+=.16*paw*(x-cx)
    nf=f-.38*max(0.,f-2.60)*head
    nz=z+.075*head*(z-2.60)+.16*hump
    # Round the silhouettes of the two low-poly ears, retaining their UVs.
    ear=smooth(abs(x),.55,.82)*smooth(z,3.62,3.98)*smooth(f,1.68,1.88)*(1-smooth(f,2.16,2.41))
    nx+=ear*.065*(1 if x>=0 else -1)
    nz-=ear*(.09+.25*max(0.,z-3.85))
    v.co=(nx,-nf,nz)
m.update()
print('edited', len(m.vertices),'bear vertices')
