"""Drive real pad conversations in each optional split layout."""
from pathlib import Path
import sys
root=Path(sys.argv[1]);dst=Path(sys.argv[2]);dst.mkdir(parents=True,exist_ok=True)
actors=['CNKELDR','CNKMARK','CNKELF','CNKTRAV']
for n,source in [(2,'_two.txt'),(3,'_three.txt'),(4,'four.txt')]:
 s=(root/source).read_text()
 if n==4:s=s.split('shot four-town')[0]
 s+='\nwindow 960 540\nconfig 103 1\nwait 20\nexpect split = '+str(n)+'\n'
 for i in range(n):
  s+=f'meet {i} {actors[i]} 30 0\n'
 s+='wait 12\n'
 for i in range(n):s+=f'until talk:{i} = 1\ntap {i} RB\nwait 10\nexpect talk:{i}+14 = 1\nexpect talkview:{i} = 1\n'
 # Recheck every active conversation after all have opened.
 for i in range(n):s+=f'expect talk:{i}+14 = 1\nexpect talkview:{i} = 1\n'
 s+=f'shot dialogue-{n}-all\ntap {n-1} B\nwait 15\n'
 for i in range(n-1):s+=f'expect talk:{i}+14 = 1\nexpect talkview:{i} = 1\n'
 s+=f'expect talk:{n-1}+14 != 1\nshot dialogue-{n}-last-closed\n'
 for i in range(n-1):s+=f'tap {i} B\nwait 8\n'
 s+=f'pass {n} independently routed and closed conversations\nquit\n'
 (dst/f'dialogue-{n}.txt').write_text(s)
