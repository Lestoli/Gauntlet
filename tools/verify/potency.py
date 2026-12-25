"""What every skill hit for in 84 top 7.5 kills (four a job, ref/logs.json.gz), taken back to potency (no buffs, no critical, no direct hit), next
to the potency the plugin gives it.

    Gauntlet.Harness --fight none --pulls 1 --seconds 5 --kit <job:id list> --out kit.json      (writes kit.json.kit)
    potency.py kit.json.kit [Job ...]

<<< marks more than 5% apart. What is marked and right: hits a gauge or stacks made bigger (Apex Arrow, the Queen's by Battery, Plentiful Harvest),
missed positionals, sure critical hits (party buffs to the critical rate make those bigger in a log), pets (their own table in TrainingBoss)."""
import json,sys,statistics as st,re,collections,gzip,os
d=json.load(gzip.open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'ref','logs.json.gz'))); N={int(k):v for k,v in d['N'].items()}
KIT={(k['job'],k['id']):k for k in json.load(open(sys.argv.pop(1)))}
J=dict(Paladin=19,Warrior=21,DarkKnight=32,Gunbreaker=37,Monk=20,Dragoon=22,Ninja=30,Samurai=34,Reaper=39,Viper=41,Bard=23,Machinist=31,Dancer=38,BlackMage=25,Summoner=27,RedMage=35,Pictomancer=42,WhiteMage=24,Scholar=28,Astrologian=33,Sage=40)
def rows(name,i):
    v=d['L'].get(f'{name}{i}'); B=v['B'].split('|')
    for r in v['d'].split(';'):
        t,k,g,a,m,h,bp,b,src,tg=r.split(','); yield float(t)/1000,int(k),int(g),float(a),float(m),int(h),int(bp),B[int(b)],int(src),int(tg)
def med(x): return st.median(x) if x else 0
def run(name,show=True):
    job=J[name]; out=[]; per=[]
    for i in range(4):
        if f'{name}{i}' not in d['L']: continue
        R=[r for r in rows(name,i) if r[3]>0 and r[4]>0]
        # crit size: same action, bonus and direct flag, crit against not
        G=collections.defaultdict(list)
        for t,k,g,a,m,h,bp,b,s,tg in R: G[(k,g,bp,h)].append(a/m)
        cr=[]
        for (k,g,bp,h),x in G.items():
            if h&1 and len(x)>=3 and len(G.get((k,g,bp,h&~1),[]))>=3: cr.append(med(x)/med(G[(k,g,bp,h&~1)]))
        C=med(cr) or 1.6
        W=collections.defaultdict(list)
        for t,k,g,a,m,h,bp,b,s,tg in R: W[(k,g,bp)].append((a/m/(C if h&1 else 1)/(1.25 if h&2 else 1),h))
        # damage per potency: the action whose potency the kit knows, most used
        rat=[]
        for (k,g,bp),x in W.items():
            q=KIT.get((job,g))
            if k==0 and q and q['bot']>0 and g not in(7,8) and len(x)>=3: rat+= [med([y for y,_ in x])/q['bot']]*min(len(x),15)
        K=med(rat); per.append((i,W,K,C))
    keys=collections.Counter()
    for i,W,K,C in per:
        for q,x in W.items(): keys[q]+=len(x)
    print(f"\n== {name} ({job})  per potency {[round(K,1) for _,_,K,_ in per]} crit x{[round(C,2) for *_,C in per]}")
    for (k,g,bp),n in sorted(keys.items(),key=lambda q:(q[0][0],q[0][1])):
        vals=[med([y for y,_ in W[(k,g,bp)]])/K for _,W,K,_ in per if (k,g,bp) in W]
        fl=[h for _,W,_,_ in per for _,h in W.get((k,g,bp),[])]
        q=KIT.get((job,g)); bot=q['bot'] if q else 0; v=med(vals)
        bad='' if bot and abs(v/bot-1)<.045 else ' <<<'
        if show: print(f"{'tick' if k else ''}{g:>8} {N.get(g,'?')[:26]:26} n{n:<4} bonus{bp:<3} real {v:6.0f} ({min(vals):.0f}-{max(vals):.0f}) bot {bot:<5} crit {sum(h&1 for h in fl)/n:.2f} dh {sum(h>>1 for h in fl)/n:.2f}{bad}  {q['said'][:60] if q and bad else ''}")
if __name__=='__main__':
    for n in (sys.argv[1:] or J): run(n)
