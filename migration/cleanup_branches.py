#!/usr/bin/env python3
"""One-time, allowlisted archive-first cleanup. Never changes active branches."""
import json, os, subprocess, urllib.request
from datetime import datetime, timezone
from pathlib import Path
root=Path(__file__).resolve().parent
groups=json.loads((root/'obsolete-branches.json').read_text())
assert sorted(groups)==['archEq','cityReach','diverged','mainReach']
assert len(set(sum(groups.values(),[])))==145
repo=os.environ['GITHUB_REPOSITORY']
assert repo=='kenzodrl/SoulFu-Kenzorn'
assert os.environ['GITHUB_REF_NAME']=='migration/consolidated-v0.38.5'
protected={'main','develop','migration/consolidated-v0.38.5','lote-75-town-linear-layout','lote-74-town-masterplan','integration/v0.38.5-town-preview','remove-niceware','lote-54-optional-split-screen','lote-62-kenzorn-studio-visuals'}
def git(*args,check=True):
    r=subprocess.run(['git',*args],text=True,capture_output=True)
    if check and r.returncode: raise RuntimeError(f'git {args[0]} failed: {r.stderr.strip()}')
    return r
def remote(prefix):
    result={}
    for line in git('ls-remote',prefix,'origin').stdout.splitlines():
        sha,ref=line.split()
        result[ref]=sha
    return result
def open_prs():
    guarded=set(protected)
    url=f'https://api.github.com/repos/{repo}/pulls?state=open&per_page=100'
    while url:
        req=urllib.request.Request(url,headers={'Authorization':f'Bearer {os.environ["GH_TOKEN"]}','Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28'})
        with urllib.request.urlopen(req) as response:
            prs=json.load(response)
            links=response.headers.get('Link','')
        for pr in prs:
            for name in ['head','base']:
                side=pr[name]
                if side.get('repo') and side['repo']['full_name']==repo:
                    guarded.add(side['ref'])
        url=next((s.strip().split(';')[0].strip('<>') for s in links.split(',') if 'rel="next"' in s),None)
    return guarded
heads=remote('--heads')
tags=remote('--tags')
main=heads['refs/heads/main']
city=heads['refs/heads/lote-75-town-linear-layout']
assert main=='becca3ddf5db4ad445a6185353bc909c7ac13952','Stable main changed; reassess cleanup.'
guarded=open_prs()
def ancestor(sha,tip):
    return git('merge-base','--is-ancestor',sha,tip,check=False).returncode==0
archives={v for k,v in heads.items() if k.startswith('refs/heads/archive/')}
manifest=[]
newtags=[]
cutoff=datetime.fromisoformat('2026-12-23T23:25:29+00:00')
for category,names in groups.items():
    for name in names:
        ref='refs/heads/'+name
        sha=heads.get(ref)
        row={'branch':name,'sha':sha,'category':category,'result':'pending','preserved_by':None}
        manifest.append(row)
        if name in guarded or name.startswith(('archive/','migration/')):
            row['result']='protected'; continue
        if not sha:
            row['result']='already absent'; continue
        if git('cat-file','-t',sha).stdout.strip()!='commit':
            row['result']='not a commit'; continue
        if datetime.fromisoformat(git('show','-s','--format=%cI',sha).stdout.strip())>cutoff:
            row['result']='changed since request; preserved'; continue
        if category=='mainReach' and ancestor(sha,main):
            row['preserved_by']='main@'+main
        elif category=='cityReach' and ancestor(sha,city):
            row['preserved_by']='lote-75-town-linear-layout@'+city
        elif category=='archEq' and sha in archives:
            row['preserved_by']='existing archive branch@'+sha
        else:
            tag='refs/tags/archive/2026-12-23/'+name
            if tag in tags and tags[tag]!=sha:
                row['result']='archive tag collision; preserved'; continue
            row['preserved_by']=tag
            if tag not in tags:
                newtags.append(f'{sha}:{tag}')
# Archive before any deletion. Exact tags must be confirmed from remote.
if newtags:
    git('push','--atomic','origin',*newtags)
tags=remote('--tags')
for row in manifest:
    if row['result']!='pending': continue
    keep=row['preserved_by']
    assert keep
    if keep.startswith('refs/tags/'):
        assert tags.get(keep)==row['sha'],f'archive not verified: {keep}'
# Recheck live PRs and preserved branch tips immediately before moving any ref.
guarded=open_prs()
heads2=remote('--heads')
assert heads2['refs/heads/main']==main
assert heads2['refs/heads/lote-75-town-linear-layout']==city
for row in manifest:
    if row['result']!='pending': continue
    name,sha,keep=row['branch'],row['sha'],row['preserved_by']
    ref='refs/heads/'+name
    if name in guarded or heads2.get(ref)!=sha:
        row['result']='changed or in active PR; preserved'; continue
    if keep.startswith('existing archive branch@') and not any(k.startswith('refs/heads/archive/') and v==sha for k,v in heads2.items()):
        row['result']='archive ref changed; preserved'; continue
    # Reversible ref removal: exact SHA lease, no force on any live branch.
    r=git('push',f'--force-with-lease={ref}:{sha}','origin',f':{ref}',check=False)
    row['result']='deletion accepted' if r.returncode==0 else 'delete refused; preserved'
    if r.returncode: row['error']=r.stderr.strip()[-500:]
    Path('branch-cleanup-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
final=remote('--heads')
finaltags=remote('--tags')
for row in manifest:
    if row['result']=='deletion accepted':
        assert 'refs/heads/'+row['branch'] not in final
        row['result']='deleted and verified'
        if row['preserved_by'].startswith('refs/tags/'):
            assert finaltags.get(row['preserved_by'])==row['sha']
assert final['refs/heads/main']==main
assert final['refs/heads/lote-75-town-linear-layout']==city
assert all(final.get('refs/heads/'+name)==heads.get('refs/heads/'+name) for name in protected if 'refs/heads/'+name in heads and name!='migration/consolidated-v0.38.5')
Path('branch-cleanup-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
from collections import Counter
print('CLEANUP RESULTS',dict(Counter(r['result'] for r in manifest)))
print('REMAINING BRANCHES',len(final))
