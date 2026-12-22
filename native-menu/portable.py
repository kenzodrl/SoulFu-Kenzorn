"""Build the Windows portable from the approved ZIP and the validated SDF."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import hashlib,sys
from refresh import version
zip_in,game=map(Path,sys.argv[1:])
assert hashlib.sha256(zip_in.read_bytes()).hexdigest()=='42ec053a2a583cd03c76198ace5e376c21971423360c67d821679a87ad6c4207'
target=Path('SoulFu-Kenzorn-v'+version+'-Windows-x64-PORTABLE.zip')
info=f"""SoulFu Kenzorn v{version} | Windows 64 bits

Extraia o ZIP inteiro para uma pasta nova e abra soulfu.exe.
Preserve a pasta da versão anterior e os seus jogos salvos.

Nesta versão
- O menu em inglês volta a sortear um personagem 3D e uma fala ao abrir.
- O rodapé é escrito pelo jogo. A versão acompanha a compilação da interface.
- Os submenus principais usam um cenário comum, painéis escuros e detalhes dourados.
- A bandeira indica o idioma inglês. F1 e a bandeira não abrem o menu antigo.
- O personagem tem uma plataforma de pedra e uma sombra de contato.

Para testar, abra It's Free! e confira as teclas, depois volte ao menu e confira o rodapé.
O carregamento inicial e a interface durante a partida seguem o Lote 5.
"""
with ZipFile(zip_in) as src:
    entries={n:src.read(n) for n in src.namelist()}
entries['datafile.sdf']=game.read_bytes()
entries['KENZORN.txt']=info.encode('utf-8-sig')
with ZipFile(target,'x',ZIP_DEFLATED,compresslevel=9) as dst:
    for name,data in entries.items():
        dst.writestr(name,data)
with ZipFile(target) as z:
    assert z.testzip() is None
    assert all(z.read(k)==v for k,v in entries.items())
print(target, target.stat().st_size,hashlib.sha256(target.read_bytes()).hexdigest())
