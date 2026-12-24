"""Review file for English literals outside ENGLISH.LAN. No locale switching."""
from pathlib import Path
import json,re,sys
root=Path(sys.argv[1])
out=Path(sys.argv[2])
catalog=[]
for name in ('WMAIN','WSETTING','WCONTROL','WSPAWN','WSAVE','WLOAD','WLOADER','WSTATUS','KZSKIN'):
    source=(root/(name+'.SRC')).read_text(encoding='latin1')
    assert (root/(name+'.RUN')).stat().st_size
    if name=='WCONTROL':
        assert '11, joystick_count+2, device, StringLanguage(40)' in source
        assert all(f'"{v}"' in source for v in ['R-Stick','RJoyL','RJoyU','RJoyR','RJoyD'])
    if name=='WSTATUS':
        block=source.split('int KZRequest(',1)[1].split('int RowIcon(',1)[0]
        labels=re.findall(r'label = "([^"]+)"',block)
        assert len(labels)==6 and max(map(len,labels))<=11
        assert '4.5, 0.8, 12.5, 1.3, label' in block
        assert 'Fish>3 keys' in labels and 'Sword > $40' in labels
    for line,code in enumerate(source.splitlines(),1):
        for phrase in re.findall(r'"([^"]+)"',code.split('//',1)[0]):
            if phrase.startswith('FILE:') or not re.search('[a-zA-Z]',phrase):
                continue
            catalog.append(dict(script=name,line=line,en=phrase,pt_BR=''))
assert all(any(e['en']==v for e in catalog) for v in ['R-Stick','Talk: Mira','Talk: Bram'])
out.write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('English UI review catalog:',len(catalog),'literal occurrences in nine scripts')
