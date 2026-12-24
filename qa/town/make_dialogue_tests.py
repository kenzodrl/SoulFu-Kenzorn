from pathlib import Path
import sys
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
actors=['CNKELDR','CNKMARK','CNKELF','CNKTRAV']
for n,source in [(1,'tools/asset-pipeline/native/play.txt'),(2,'qa/nav/_two.txt'),(4,'qa/nav/_four.txt')]:
 s=Path(source).read_text()
 if n==1:s=s.split('set hero:0+85')[0]
 s+='\nwindow 960 540\n'
 if n>1:s+='config 103 1\nwait 20\nexpect split = '+str(n)+'\n'
 for i in range(n):s+=f'meet {i} {actors[i]} 30 0\n'
 s+='wait 12\n'
 for i in range(n):
  s+=f'until talk:{i} = 1\ntap {i} RB\nwait 10\nexpect talk:{i}+14 = 1\n'
  if n>1:s+=f'expect talkview:{i} = 1\n'
 for i in range(n):s+=f'expect talk:{i}+14 = 1\n'
 s+=f'shot dialogue-{n}-all\ntap {n-1} B\nwait 15\n'
 for i in range(n-1):s+=f'expect talk:{i}+14 = 1\n'
 s+=f'expect talk:{n-1}+14 != 1\nshot dialogue-{n}-last-closed\n'
 for i in range(n-1):s+=f'tap {i} B\nwait 8\n'
 s+=f'pass {n} independently routed and closed conversations\nquit\n'
 (out/f'dialogue-{n}.txt').write_text(s)
