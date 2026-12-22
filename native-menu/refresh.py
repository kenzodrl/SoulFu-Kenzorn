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
        if n=='WNETMAP':
            lines = {
                "The network code is": "Network play is",
                "written, but somebody": "off in this build.",
                '    WindowString(WHITE, 0.0, 2.0, "else is going to have")\n': "",
                '    WindowString(WHITE, 0.0, 3.0, "to clean it up...")\n': "",
                '    WindowString(WHITE, 15.0, 5.5, "-Aaron")\n': "",
                "www.aaronbishop.com": "Check your build.",
                '      StringAppend(String(0), " at", 256)\n': "",
            }
            for old, new in lines.items():
                assert s.count(old)==1, (n, old)
                s=s.replace(old,new,1)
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
  self.x = (span*0.5)+(u*333.0)
  self.y = 150.0-(u*28.0)
  SystemSet(SYS_WINDOWSCALE,0,0,0)
  WindowBorder(FALSE,0.0,0.0,0,0,BORDER_NONE)
  // Contact shadow centered on the stone shelf at art coordinate (743,275).
  val = u / 6.0
  WindowMegaImage(-34.0*val,57.0*val,-23.0*val,51.0*val,23.0*val,51.0*val,34.0*val,57.0*val,0.0,0.0,1.0,1.0,BLACK,ALPHA_TRANS+96,NULL)
  WindowMegaImage(-34.0*val,57.0*val,34.0*val,57.0*val,23.0*val,61.0*val,-23.0*val,61.0*val,0.0,0.0,1.0,1.0,BLACK,ALPHA_TRANS+96,NULL)
  val = u * 30.0
  Window3DStart(0.0-(val*ratio*0.5),0.0-(val*0.5),val*ratio,val,FALSE)
'''+bub[bub.index('  Window3DPosition('):bub.index('  // Draw the bubble...')]+'''  sz = (u * 7.2 * 600.0) - 3600.0
  SystemSet(SYS_WINDOWSCALE,0,0,sz)
  WindowBorder(FALSE,1.0-size_x,-12.0-size_y,0,0,BORDER_NONE)
'''+bub[bub.index('  // Black bubble...'):bub.index('  // Draw the Zucchini')]+restore
    save('WBUBBLE',bub)
    main=main.replace('  SystemSet(SYS_TOPWINDOW, 0, 0, 0)','')
    # Flat areas on the texture are intentionally blank. Draw only live text.
    overlay='''  KZSKIN.Caption(u,4.0,133.0,10.0,"Kenzorn Lead: Kenzo Luckmann")
  KZSKIN.Caption(u,4.0,148.0,10.0,"Original SoulFu: Aaron Bishop")
  KZSKIN.Caption(u,4.0,172.0,9.4,"Original Game Copyright 2007")
  KZSKIN.Caption(u,4.0,205.0,10.3,"SoulFu: Kenzorn vVERSION")
  KZSKIN.Caption(u,4.0,233.0,9.4,"A Community Edition of SoulFu")
'''.replace('vVERSION','v'+version)
    idx=main.index('  if(SystemGet(SYS_UINAV, UI_TAKE, ACT_DOWN')
    main=main[:idx]+overlay+main[idx:]
    # The background is created before all interactive windows.
    def insert(m):
        return m[0]+'\n'+m[1]+bg
    main=re.sub(r'^( +)GoPoof\(POOF_ALL_OTHER_WINDOWS\)$',insert,main,flags=re.M)
    save('WMAIN',main)
    save('WSCREEN',styling((Path(sys.argv[2])/'WSCREEN.SRC').read_text(encoding='latin1')))
