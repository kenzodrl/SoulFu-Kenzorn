from pathlib import Path
import re,sys
root=Path(__file__).parent
version=(root/'VERSION').read_text().strip()
assert re.fullmatch(r'\d{1,2}\.\d{1,2}\.\d{1,2}',version)
submenus='WSPAWN WLEAVE WLOAD WLOADER WNETMAP WSETTING WCONTROL WCLOSER WMONEY WHISCORE'.split()
def styling(script):
    return script.replace('WindowBorder(', 'KZSKIN.Panel(').replace('TitleBar(', 'KZSKIN.Heading(').replace('ButtonImage(', 'KZSKIN.Action(').replace('ButtonImageVertical(', 'KZSKIN.Action(')
def refresh(read,save,main,canvas,tile,restore):
    save('KZSKIN',(root/'KZSKIN.SRC').read_text())
    back='''Spawn()
  int self
  self = FindSelf()
  self.x = SystemGet(SYS_SCREENPARAMS, 0, 2) / 2
  self.y = 150.0

Refresh()
  int scaling
  float u, span, l, r, t, b, a, d
  if(FindWindow(65535, "FILE:WMAIN.RUN"))
    GoPoof(POOF_SELF)
    return 0
'''+canvas(820,492)+'''  a = l * 0.5
  d = r * 0.5
'''
    xs=['l','a','0.0','d','r']
    ys=['t','0.0','b']
    for i in range(8):
        x,y=i%4,i//4
        back+=tile(xs[x],ys[y],xs[x+1],ys[y+1],'KZD'+str(i))
    save('KZBACK',back.replace('0, 0, BORDER_NONE)', '-3, -3, BORDER_NONE)')+restore)
    bg='Spawn(WINDOW, 0.0, 0.0, 0.0, "FILE:KZBACK.RUN")'
    for n in submenus:
        s=styling(read(n))
        if n=='WLOADER':
            s=s.replace('      GoPoof(POOF_ALL_OTHER_WINDOWS)\n      xadd', '      GoPoof(POOF_ALL_OTHER_WINDOWS)\n      '+bg+'\n      xadd')
            s=s.replace('      GoPoof(POOF_ALL_OTHER_WINDOWS)\n      \n', '      GoPoof(POOF_ALL_OTHER_WINDOWS)\n      '+bg+'\n')
            s=s.replace('  old_slot = slot_load','  SystemSet(SYS_TOPWINDOW,0,0,0)\n  old_slot = slot_load')
        save(n,s)
    # The original speaker owns the model slots. Never use WMAIN as the model.
    bub=read('WBUBBLE')
    bub=bub[:bub.index('Refresh()')]+'''Refresh()
  int self, size_x, size_y, y, x, scaling, sz
  float u, span, ratio, val
  self = FindSelf()
  SystemSet(SYS_TOPWINDOW,0,0,0)
  span = SystemGet(SYS_SCREENPARAMS,0,2)
  ratio = span / 300.0
  u = 300.0 / 492.0
  if(span < (820.0*u))
    u = span / 820.0
  scaling = SystemGet(SYS_WINDOWSCALE,0,0)
  self.x = (span*0.5)+(u*350.0)
  self.y = 150.0-(u*30.0)
  SystemSet(SYS_WINDOWSCALE,0,0,0)
  WindowBorder(FALSE,0.0,0.0,0,0,BORDER_NONE)
  val = u * 30.0
  Window3DStart(0.0-(val*ratio*0.5),0.0-(val*0.5),val*ratio,val,FALSE)
'''+bub[bub.index('  Window3DPosition('):bub.index('  // Draw the bubble...')]+'''  sz = (u * 7.2 * 600.0) - 3600.0
  SystemSet(SYS_WINDOWSCALE,0,0,sz)
  WindowBorder(FALSE,1.0-size_x,-12.0-size_y,0,0,BORDER_NONE)
'''+bub[bub.index('  // Black bubble...'):bub.index('  // Draw the Zucchini')]+restore
    save('WBUBBLE',bub)
    main=main.replace('  kzfocus = 0\n  kzclassic = 0','  kzfocus = 0\n  kzclassic = 0\n  Spawn(WINDOW, 0.0, 0.0, 0.0, "FILE:WBUBBLE.RUN")')
    main=main.replace('  SystemSet(SYS_TOPWINDOW, 0, 0, 0)','')
    # Draw the empty side of the arch with reversed texture coordinates.
    overlay='''  WindowMegaImage(d,t,r,t,r,0.0,d,0.0,0.999,0.001,0.001,0.999,WHITE,ALPHA_NONE,"FILE:KZM0.RGB")
  WindowMegaImage(u*317.0,0.0,r,0.0,r,u*43.0,u*317.0,u*43.0,0.453,0.001,0.001,0.175,WHITE,ALPHA_NONE,"FILE:KZM4.RGB")
  WindowMegaImage(u*128.0,u*-169.0,d,u*-169.0,d,u*-99.0,u*128.0,u*-99.0,0.375,0.313,0.001,0.598,WHITE,ALPHA_NONE,"FILE:KZM1.RGB")
  KZSKIN.Rect(u*-157.0,u*125.0,u*164.0,u*157.0,2754823)
  KZSKIN.Rect(u*-100.0,u*164.0,u*110.0,u*179.0,2754823)
  KZSKIN.Rect(u*-109.0,u*196.0,u*116.0,u*216.0,6423302)
  KZSKIN.Rect(u*-139.0,u*220.0,u*146.0,u*244.0,525072)
  KZSKIN.Caption(u,4.0,133.0,9.0,"\\127 Copyright 2007, Aaron Bishop")
  KZSKIN.Caption(u,4.0,148.0,9.0,StringLanguage(62))
  KZSKIN.Caption(u,4.0,171.0,8.4,"www.AaronBishopGames.com")
  KZSKIN.Caption(u,4.0,205.0,9.0,"SoulFu: Kenzorn vVERSION")
  KZSKIN.Caption(u,4.0,232.0,8.8,"A Community Edition of SoulFu")
'''.replace('vVERSION','v'+version)
    idx=main.index('  if(SystemGet(SYS_KEYPRESSED, 81')
    main=main[:idx]+overlay+main[idx:]
    # The background is created before all interactive windows.
    def insert(m):
        return m[0]+'\n'+m[1]+bg
    main=re.sub(r'^( +)GoPoof\(POOF_ALL_OTHER_WINDOWS\)$',insert,main,flags=re.M)
    save('WMAIN',main)
    save('WSCREEN',styling((Path(sys.argv[2])/'WSCREEN.SRC').read_text(encoding='latin1')))
