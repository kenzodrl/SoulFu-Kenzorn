from pathlib import Path
import sys
root=Path(sys.argv[1])
def edit(file,old,new):
    p=root/(file+'.SRC')
    s=p.read_text(encoding='latin1')
    assert s.count(old)==1,(file,old)
    p.write_text(s.replace(old,new),encoding='latin1')
defs=(root/'DEFINE.TXT').read_text(encoding='latin1')
assert all(f'Byte at {n} is unused' in defs for n in [94,95])
edit('CPLAYER','  // Stats based on class...', '''  // Saved, per-character merchant request states.
  FileWriteByte(self, 94, 0)
  FileWriteByte(self, 95, 0)
  // Stats based on class...''')
for f,source,n in [('IMORPH','target',6),('IDCHANT','target',10),('STANDARD','self',4)]:
    marker=' '*n+'child.vircour = '+source+'.vircour'
    edit(f,marker,marker+''.join('\n'+' '*n+f'FileWriteByte(child, {i}, FileReadByte({source}, {i}))' for i in (94,95)))
edit('PSHOP','      shop_pet = FALSE','''      shop_pet = FALSE
      wstatus_data.stat08l = shop_type+1''')
edit('WSTATUS','// stat08w unused','#define merchant_code self.stat08l')
edit('WSTATUS','  shop_on = FALSE\n  shop_x', '  shop_on = FALSE\n  merchant_code = 0\n  shop_x')
s=Path(__file__).with_name('requests.src').read_text()
edit('WSTATUS','int RowIcon(int icon_index,',s+'int RowIcon(int icon_index,')
edit('WSTATUS','          highy = 9','''          highy = 9
          if(merchant_code == 1 || merchant_code == 2)
            highy = 10''')
edit('WSTATUS','        button1 = ButtonImage(button1, 0.0, 5.2,',"""        KZRequest(binding, merchant_code, (joy_mode && joy_y == 10 && joy_hit < 4))
        button1 = ButtonImage(button1, 0.0, 5.2,""")
edit('WSTATUS','        shop_on = FALSE\n        gem0','        shop_on = FALSE\n        merchant_code = 0\n        gem0')
