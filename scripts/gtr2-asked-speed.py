"""How much of the time learner's asked speed the car drives at each corner, and what 1 % is worth at each speed level.

Purpose: plan M opportunity budget (docs/current-mission.md "Plan now"): is a corner held back by the controller, by the plan's caps, or because more
speed no longer pays? Uses the mirrored lap pairs of learner practices: each corner's sign is drawn at random, so the difference within a pair is
the effect of the asked speed there. Share 1.00: the lowest speed in the corner rose 1 % when 1 % more was asked. Levels are not randomised (the
learner chose them from earlier pairs), so read the by-level table as the slope in the events that got there. Pairs with a region time difference
over 0.5 s (an incident) are left out.

usage: scripts/.venv/Scripts/python.exe -I scripts/gtr2-asked-speed.py <practice run ids> ...
Uses numpy. Reads scripts/gtr2_ui/runs/; writes nothing."""
import csv
import json
import math
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
RUNS = ROOT / 'gtr2_ui' / 'runs'
sys.path.insert(0,str(ROOT))
if len(sys.argv) < 2:
    raise SystemExit(__doc__)
from gtr2_driving.optimum import linetrial
acc={}
names=None
for sid in sys.argv[1:]:
    day, t = sid.split('_')
    run=json.loads((RUNS/('run_%s.json'%sid)).read_text(encoding='utf-8'))
    o=run['options']
    path=np.load(RUNS/'optimum'/Path(o['optimum_path'].replace('\\','/')).name)
    at=linetrial.corners(path['s'],path['kappa'],path['v']); _,starts=linetrial.regions(at,path['v'])
    bounds=[float(path['s'][i]) for i in starts]+[float(path['s'][-1])-5.0]
    names=[int(path['s'][i]) for i in at]
    ev=(RUNS/run['files']['events']).read_text(encoding='utf-8',errors='replace')
    asked={int(q[0]):np.array([float(x) for x in q[1].split()]) for q in re.findall(r'time learner: lap (\d+) k \d+ speeds \S+ x (.+)',ev)}
    with (RUNS/run['files']['full']).open(newline='',encoding='utf-8',errors='replace') as f:
        next(f); rd=csv.reader(f); head=next(rd); c={k:i for i,k in enumerate(head)}
        rows=[r for r in rd if len(r)==len(head)]
    out=min(int(float(r[c['lap']])) for r in rows)
    laps={}
    for r in rows:
        if not r[c['opt_s']]: continue
        n=int(float(r[c['lap']]))-out
        if n in asked:
            laps.setdefault(n,[]).append((float(r[c['opt_s']]),float(r[c['t']]),math.hypot(float(r[c['vx']]),float(r[c['vz']])),float(r[c['opt_vplan']]),float(r[c['throttle']]) if 'throttle' in c else 0.0))
    ns=sorted(asked)
    for a,b in zip(ns[0::2],ns[1::2]):
        if b!=a+1 or a not in laps or b not in laps: continue
        span=asked[a]-asked[b]
        for j in range(len(names)):
            vals=[]
            for n in (a,b):
                x=np.array([v for v in laps[n] if bounds[j]<=v[0]<bounds[j+1]])
                if len(x)<20 or x[0,0]>bounds[j]+30 or x[-1,0]<bounds[j+1]-30: break
                i=int(np.argmin(x[:,2])); k=int(np.argmin(x[:,3]))
                # the plan's lowest speed (did the request arrive?), the car's lowest speed, its top speed before that, exit speed, region time
                vals.append((x[k,3], x[i,2], x[:i+1,2].max(), x[-1,2], x[-1,1]-x[0,1]))
            if len(vals)<2 or abs(span[j])<0.005: continue
            va,vb=np.array(vals[0]),np.array(vals[1])
            if abs(va[4]-vb[4])>0.5: continue
            rel=(va[:4]-vb[:4])/vb[:4]
            acc.setdefault(j,[]).append(np.r_[span[j],rel,(va[4]-vb[4]),(asked[a][j]+asked[b][j])/2])
print('corner  n   plan lowest  car lowest  entry  exit  (share of asked, se)   s per +1%   se')
for j in sorted(acc):
    m=np.array(acc[j]); s=m[:,0]
    f=lambda col:(s*m[:,col]).sum()/(s*s).sum()
    sl=f(5)/100; res=m[:,5]-f(5)*s; se=np.sqrt((res**2).sum()/(len(s)-1)/(s*s).sum())/100
    g=lambda col: np.sqrt(((m[:,col]-f(col)*s)**2).sum()/(len(s)-1)/(s*s).sum())
    print('%5d %3d   %5.2f(%.2f) %5.2f(%.2f) %5.2f(%.2f) %5.2f(%.2f)   %+.3f  %.3f'%(names[j],len(s),f(1),g(1),f(2),g(2),f(3),g(3),f(4),g(4),sl,se))

print('\nby level of the pair (below 1.005, 1.005-1.015, 1.015-1.025, above): pairs, car lowest-speed share, s per +1 %')
for j in sorted(acc):
    m=np.array(acc[j]); out='%5d'%names[j]
    for lo,hi in ((0,1.005),(1.005,1.015),(1.015,1.025),(1.025,2)):
        q=m[(m[:,6]>=lo)&(m[:,6]<hi)]
        if len(q)<4: out+='   [%.3f-%.3f) n=%d -      '%(lo,min(hi,1.05),len(q)); continue
        s_=q[:,0]; out+='   n=%2d %5.2f %+.3f'%(len(q),(s_*q[:,2]).sum()/(s_*s_).sum(),(s_*q[:,5]).sum()/(s_*s_).sum()/100)
    print(out)
