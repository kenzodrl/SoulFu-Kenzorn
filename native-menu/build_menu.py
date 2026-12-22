"""Generate native scripts from an unpacked, approved Lote 5."""
from pathlib import Path
import sys
base,out=map(Path,sys.argv[1:])
def read(name):
    return (base/(name+'.SRC')).read_text(encoding='latin1')
def save(name,s):
    assert max(map(len,s.splitlines())) < 250
    (out/(name+'.SRC')).write_text(s,encoding='latin1')
def tile(x,y,r,b,asset):
    return f'  WindowMegaImage({x},{y},{r},{y},{r},{b},{x},{b},0.001,0.001,0.999,0.999,WHITE,ALPHA_NONE,"FILE:{asset}.RGB")\n'
def canvas(w,h):
    return f'''  scaling = SystemGet(SYS_WINDOWSCALE, 0, 0)
  SystemSet(SYS_WINDOWSCALE, 0, 0, 0)
  WindowBorder(FALSE, 0.0, 0.0, 0, 0, BORDER_NONE)
  WindowMegaImage(-160.0,-30.0,160.0,-30.0,160.0,30.0,-160.0,30.0,0.0,0.0,1.0,1.0,BLACK,ALPHA_NONE,NULL)
  u = 50.0 / {h}.0
  span = SystemGet(SYS_SCREENPARAMS, 0, 2)
  if(span < (u * {w*6}.0))
    u = span / {w*6}.0
  r = u * {w/2}
  b = u * {h/2}
  l = 0.0 - r
  t = 0.0 - b
'''
restore='  SystemSet(SYS_WINDOWSCALE, 0, 0, scaling)\n'
screen=read('WSCREEN')
pair='      Spawn(WINDOW, midx, 150.0, 1.0, "FILE:WMAIN.RUN")\n      Spawn(WINDOW, midx, 150.0, 1.0, "FILE:WSPLASH.RUN")'
assert screen.count(pair)==1
save('WSCREEN',screen.replace(pair,'      Spawn(WINDOW, midx, 150.0, 1.0, "FILE:KZINTRO.RUN")'))
intro=read('WSPLASH').split('Refresh()')[0]+'''Refresh()
  int self, i, scaling
  float u, span, l, r, t, b
  self = FindSelf()
  timer = timer + SystemGet(SYS_MAINFRAMESKIP, 0, 0)
  i = 0
  while(i < 256)
    if(SystemGet(SYS_KEYPRESSED, i, 0))
      StopMusic()
      timer = 260
    i++
  if(SystemGet(SYS_UINAV, UI_ANYKEY, 0))
    // Controller button or click...
    StopMusic()
    timer = 260
  if(timer >= 260)
    SystemSet(SYS_CURSORDRAW, 0, 0, TRUE)
    Spawn(WINDOW, self.x, 150.0, 1.0, "FILE:WMAIN.RUN")
    GoPoof(POOF_SELF)
    return 0
'''+canvas(831,454)
for j,c in enumerate('AB'):
    intro+=('  if(timer < 130)\n' if j==0 else '  else\n')
    intro+='  '+tile('l','t','0.0','b','KZ'+c+'0')+'  '+tile('0.0','t','r','b','KZ'+c+'1')
save('KZINTRO',intro+restore)
main=read('WMAIN')
helpers='''#define kzfocus self.stat18h


int KZButton(int state, float u, float y, int focus)
  float x, w, h, r, b
  int hover, self
  self = FindSelf()
  // The highlight follows the device used last
  if(SystemGet(SYS_UINAV, UI_DEVICE, 0) == 0)
    focus = FALSE
  x = u * -91.0
  w = u * 189.0
  h = u * 22.0
  r = x + w
  b = y + h
  hover = WindowImage(x, y, w, h, NULL, NULL, 0)
  if(state >= 250)
    state--
  else
    state = hover
    if(hover)
      kzfocus = (((y/u)+94.5)/25.0) + 1.0
    if(focus)
      if(SystemGet(SYS_UINAV, UI_TAKE, ACT_CONFIRM))
        state = 255
  if(hover || focus || state >= 250)
    WindowMegaImage(x,y,r,y,r,b,x,b,0.0,0.0,1.0,1.0,16744200,ALPHA_LIGHT+95,NULL)
    WindowMegaImage(x,y,r,y,r,y+u*2.0,x,y+u*2.0,0.0,0.0,1.0,1.0,YELLOW,ALPHA_LIGHT+210,NULL)
    WindowMegaImage(x,b-u*2.0,r,b-u*2.0,r,b,x,b,0.0,0.0,1.0,1.0,YELLOW,ALPHA_LIGHT+210,NULL)
  return state

KZMenu()
  int self, scaling
  float u, span, l, r, t, b, a, d
  self = FindSelf()
  // This screen draws its own focus...
  SystemSet(SYS_UINAV, UI_MANUAL, 0, 0)
  if(SystemGet(SYS_UINAV, UI_UNUSEDPAD, 0))
    SystemSet(SYS_UINAV, UI_PROMPT, 0, 3)
'''+canvas(820,492)+'''  a = l * 0.5
  d = r * 0.5
'''
xs=['l','a','0.0','d','r']
ys=['t','0.0','b']
for i in range(8):
    x,y=i%4,i//4
    helpers+=tile(xs[x],ys[y],xs[x+1],ys[y+1],'KZM'+str(i))
helpers+='''  if(SystemGet(SYS_UINAV, UI_TAKE, ACT_DOWN))
    kzfocus++
    if(kzfocus > 8)
      kzfocus = 1
  if(SystemGet(SYS_UINAV, UI_TAKE, ACT_UP))
    if(kzfocus < 2)
      kzfocus = 9
    kzfocus--
'''
for i,n in enumerate([1,8,2,3,4,5,6,7]):
    helpers+=f'  button{n} = KZButton(button{n}, u, u * {i*25-94}.0, kzfocus == {i+1})\n'
helpers+='  SystemSet(SYS_UINAV, UI_MEMORY, 0, kzfocus)\n'+restore+'\n'
main=main.replace('Spawn()\n  int self',helpers+'Spawn()\n  int self',1)
main=main.replace('  // Message of the day...', '''  // Come back to the option that was used...
  kzfocus = SystemGet(SYS_UINAV, UI_REMEMBER, 0)
  if(kzfocus < 1 || kzfocus > 8)
    kzfocus = 1
  if(picked_flag != 1)
    FileWriteByte("FILE:CONFIG.DAT", 67, 0)
    SystemSet(SYS_USERLANGUAGE, 0, 0, 0)
  // Message of the day...''')
anchor='  // Title bar (no drag)'
assert main.count(anchor)==1
main=main.split(anchor)[0]+'''  if(no_players)
    kzfocus = 5
    no_players = FALSE
  KZMenu()
  return 0
'''
from refresh import refresh
refresh(read,save,main,canvas,tile,restore)
