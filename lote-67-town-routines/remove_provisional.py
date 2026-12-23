"""Retire only the eight provisional placement records, not their assets/scripts."""
from pathlib import Path
import sys
from sfpipe import staging,srf
stage=staging.Stage(sys.argv[1]);source=stage.source();name='TOWN000.SRF'
old=srf.decode(source.read(name),name)
n=0
for group in old.groups:
    keep=[thing for thing in group if thing.name!='CVILLAGE.RUN']
    n+=len(group)-len(keep);group[:]=keep
assert n==8
assert sorted(t.detail&15 for g in old.groups for t in g if t.name=='PSHOP.RUN')==[0,1,2,3]
stage.apply(name,srf.encode(old),note='Replace eight provisional residents with eight authored NPC positions',replace=True)
print('Removed exactly eight provisional CVILLAGE records; original assets, shops, all other objects retained')
