import csv, json, math, re, sys
from collections import defaultdict, Counter
A={}
rows=csv.reader(open('/home/claude/datamine/Action.csv',encoding='utf-8-sig'))
hdr=next(rows); ix={n:i for i,n in enumerate(hdr)}
for r in rows:
    if r and r[0].isdigit(): A[int(r[0])]=r
O={}
rows=csv.reader(open('/home/claude/datamine/Omen.csv',encoding='utf-8-sig')); oh=next(rows)
for r in rows:
    if r and r[0].isdigit(): O[int(r[0])]=r[1]
R=json.load(open(sys.argv[1])); acts=R['Actions']; actors=R['Actors']
def area(e, info, main_pos):
    r=A.get(e['id']); ct=int(r[ix['CastType']]); om=O.get(int(r[ix['Omen']]),'')
    at=(e['x'],e['z']); aimed=(e['ax'],e['az']) if 'ax' in e else None; ont=main_pos or aimed or at
    k=info.get('Kind','single'); c=info.get('Centre','')
    centre = at if c=='caster' else (aimed or ont) if c=='aimed' else ont
    f=e['f']
    if info.get('AimFirst') and main_pos: f=math.degrees(math.atan2(main_pos[0]-at[0],-(main_pos[1]-at[1])))%360
    return (k,centre,f,info.get('Radius',0),info.get('Inner',0),info.get('Length',0),info.get('HalfWidth',0),info.get('HalfAngle',0),ct,om)
def inside(a,p):
    kind,at,f,rad,inner,length,hw,ha=a[:8]; dx,dz=p[0]-at[0],p[1]-at[1]; d=math.hypot(dx,dz)
    fx,fz=math.sin(math.radians(f)),-math.cos(math.radians(f))
    def rect(fx,fz):
        along=dx*fx+dz*fz; across=dx*fz-dz*fx; return 0<=along<=length and abs(across)<=hw
    if kind=='circle': return d<=rad
    if kind=='donut': return inner<=d<=rad
    if kind=='cone': return d<=length and (d<0.001 or (dx*fx+dz*fz)/d>=math.cos(math.radians(min(180,ha))))
    if kind=='rect': return rect(fx,fz)
    if kind=='rect2': return rect(fx,fz) or rect(-fx,-fz)
    if kind=='cross': return rect(fx,fz) or rect(-fx,-fz) or rect(fz,-fx) or rect(-fz,fx)
    return None
pos=defaultdict(list)
for e in R['Events']:
    if e['k']=='pos': pos[e['seat']].append((e['t'],e['x'],e['z']))
def where(seat,t,tol=0.15):
    c=[p for p in pos[seat] if abs(p[0]-t)<=tol]; return (c[0][1],c[0][2]) if c else None
stat=defaultdict(lambda: Counter()); shape={}
for e in R['Events']:
    if e['k']!='act' or e['id'] not in A: 
        if e['k']=='act': stat[e['id']]['nosheet']+=1
        continue
    info=acts[str(e['id'])]; main=e.get('on'); mp=where(main if main not in('MT','OT') else (e['hits'][0] if e['hits'] else ''),e['t']) if main and not main.startswith('4000') else None
    a=area(e,info,mp); shape[e['id']]=a
    for s in ['T1','T2','H1','H2','D1','D2','D3','D4']:
        p=where(s,e['t'])
        if p is None: continue
        hit = s in e['hits']
        ins = inside(a,p) if a[0]!='single' else (s==main or (main in('MT','OT') and hit))
        stat[e['id']][('ok' if hit==ins else 'MISS' if hit else 'EXTRA')]+=1
for aid in sorted(stat):
    a=shape.get(aid); info=acts[str(aid)]
    if a is None: print(aid, info['Name'], dict(stat[aid])); continue
    flag='  <<<' if stat[aid]['MISS'] or stat[aid]['EXTRA'] else ''
    print(f"{aid} {info['Name'][:22]:22} ct{a[8]:2} {a[0]:6} r{a[3]:5.1f} in{a[4]:4.1f} len{a[5]:5.1f} hw{a[6]:4.1f} ha{a[7]:5.1f} pct{info['Percent']:5.0f}/{info['TankPercent']:3.0f} most{info['Most']} {dict(stat[aid])} {a[9][-28:]}{flag}")
