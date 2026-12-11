"""Growth factorial: current vs G/H under balanced/focus. Current focus is a budget-neutral synthetic redistribution, not a product training implementation.
Uses pinned real annual growth as baseline. No match/survival simulation."""
import sys,random,json,tempfile,copy,statistics as st,math
from pathlib import Path
from types import SimpleNamespace
def allocate(budget,weights,rooms):
    # Reallocate unused focus allocation to available axes; never create points.
    out=[0.]*3
    for _ in range(3):
        active=[j for j in range(3) if rooms[j]-out[j]>1e-9]
        remaining=budget-sum(out)
        if not active or remaining<=1e-9:break
        w=sum(weights[j] for j in active)
        for j in active:out[j]+=min(rooms[j]-out[j],remaining*weights[j]/w)
    assert sum(out)<=budget+1e-8
    return out
def run():
 with tempfile.TemporaryDirectory() as tmp:
    for k,v in json.loads(Path('pinned/engine_bundle.json').read_text()).items():
        assert Path(k).name==k and k.endswith('.py')
        (Path(tmp)/k).write_text(v)
    sys.path.insert(0,tmp)
    import traits,awakening
    from roster import make
    traits.EVENTS={};awakening.awaken=lambda *a,**k:None
    n=4000;starts=[]
    for i in range(n):
        r=random.Random(72000+i)
        a=make(r,i+1,'C');a.update(age=r.choice([18,18,19,22,22,25]),foundation_policy=1,match_model=2)
        traits.initialize_traits(a,r);starts.append(a)
    results={}
    for model,plan in [(m,p) for m in ('current','G','H') for p in ('balanced','focus')]:
        initial=[];peak=[];axispeak=[];gifted_peak=[];ordinary_peak=[];gifted_early=[];any85=0;ss=0;gains=[];totals=[];early=[];disc=0;capgain=[];yearly=[[] for _ in range(12)]
        for i,start in enumerate(starts):
            a=copy.deepcopy(start);p=SimpleNamespace(id=a['id'],role='P',league='first',ability=a,fatigue=0.,injured_until=0,rest_until=0,form=0)
            initial.append(st.mean(a['skill']));best=initial[-1];bestaxis=a['skill'][0];bestany=max(a['skill']);cap0=sum(a['talent'])
            latent=random.Random(770000+i);eff=math.exp(latent.gauss(-.08,.40));hidden=[max(0,latent.gauss(3,5)) for _ in range(3)]
            # Rare reserve, drawn once, cannot be rerolled by changing focus.
            if latent.random()<.06:hidden[latent.randrange(3)]+=latent.uniform(12,25)
            discovered=False
            if model in ('E','F','G','H'):
                common=latent.gauss(0,9 if model=='E' else 15)
                mix=.65 if model=='E' else .35
                if model in ('G','H'):mix=.75 if start['traits']['potential'] in ('genius','exceptional') else .50
                a['talent']=[max(a['skill'][j],min(max(100,start['talent'][j]),mix*c+(1-mix)*50+common+latent.gauss(0,8))) for j,c in enumerate(start['talent'])]
                if model in ('G','H') and start['traits']['potential'] in ('genius','exceptional'):
                    a['talent']=[max(c,.90*old) for c,old in zip(a['talent'],start['talent'])]
                eff=math.exp(latent.gauss(-.10,.48))
                hidden=[max(0,latent.gauss(7,8)) for _ in range(3)]
                if latent.random()<.06:hidden[latent.randrange(3)]+=latent.uniform(15,30)
            cap0=sum(a['talent'])
            for y in range(12):
                before=a['skill'][:];age=a['age'];r=random.Random(900000+i*20+y)
                traits.develop(p,r,2027+y)
                if (model!='current' or plan=='focus') and age<start['peak']:
                    natural=[max(0,v-u) for u,v in zip(before,a['skill'])]
                    loss=[min(0,v-u) for u,v in zip(before,a['skill'])]
                    rng=random.Random(1800000+i*20+y)
                    weights=[1/3]*3 if plan=='balanced' else [.72,.14,.14]
                    # Distinct discovery from ordinary growth; at most once in this probe.
                    if model in ('D','E','F','G','H') and not discovered and rng.random()<(.10 if model=='D' else .14)*min(1.5,eff):
                        j=0 if plan=='focus' else rng.randrange(3)
                        amount=min(hidden[j],max(100,a['talent'][j],120 if model in ('E','F','G','H') and hidden[j]>=20 else 100)-a['talent'][j])
                        a['talent'][j]+=amount;disc+=amount>0;discovered=True
                    passive=0.5
                    budget=sum(natural)*(1-passive) if model=='current' else sum(natural)*(1-passive)*eff*math.exp(rng.gauss(-.045,.30))
                    if model=='D' and rng.random()<.035:budget+=min(9.,sum(max(0,c-v) for c,v in zip(a['talent'],before))*.15)
                    if model in ('E','F','G','H'):
                        room=sum(max(0,c-v) for c,v in zip(a['talent'],before))
                        budget=min(room, (3.8 if model=='E' else 8.0 if model=='H' else 6.5 if model=='G' else 5.5)*eff*math.exp(rng.gauss(-.045,.30)))
                        if rng.random()<.065:budget+=min(14.,room*.30)*eff
                    base=[before[j]+loss[j]+passive*natural[j] for j in range(3)]
                    # Permit existing above-talent readiness to remain; no artificial drop.
                    rooms=[max(0,max(before[j],a['talent'][j])-base[j]) for j in range(3)]
                    alloc=allocate(budget,weights,rooms)
                    a['skill']=[max(0,base[j]+alloc[j]) for j in range(3)]
                delta=[v-u for u,v in zip(before,a['skill'])]
                if age<start['peak']:gains.extend(delta);totals.append(sum(delta))
                yearly[y].append(st.mean(a['skill']))
                best=max(best,st.mean(a['skill']));bestaxis=max(bestaxis,a['skill'][0]);bestany=max(bestany,max(a['skill']))
                if y==2:early.append(a['skill'][0]-start['skill'][0])
            peak.append(best);axispeak.append(bestaxis);
            if start['traits']['potential'] in ('genius','exceptional'):gifted_peak.append(best);gifted_early.append(early[-1])
            else:ordinary_peak.append(best)
            any85+=bestany>=85;ss+=bestany>100;capgain.append(sum(a['talent'])-cap0)
        bottom=sorted(range(n),key=lambda i:(initial[i],i))[:n//4]
        top=set(sorted(range(n),key=lambda i:(peak[i],i))[-n//4:])
        axistop=set(sorted(range(n),key=lambda i:(axispeak[i],i))[-n//4:])
        results[model+'_'+plan]=dict(gifted_n=len(gifted_peak),gifted_peak=st.mean(gifted_peak),ordinary_peak=st.mean(ordinary_peak),gifted_early=st.mean(gifted_early),peak=st.mean(peak),axispeak=st.mean(axispeak),corr=st.correlation(initial,peak),mobility=sum(i in top for i in bottom)/len(bottom),axis_mobility=sum(i in axistop for i in bottom)/len(bottom),any85=any85/n,ss=ss/n,early=st.mean(early),gain5=sum(x>=5 for x in gains)/len(gains),gain10=sum(x>=10 for x in gains)/len(gains),gain15=sum(x>=15 for x in gains)/len(gains),annual_total=st.mean(totals),annual_n=len(totals),axis_n=len(gains),discovery=disc/n,capgain=st.mean(capgain),trajectory=[round(st.mean(x),3) for x in yearly])
    assert allocate(10,[.72,.14,.14],[0,20,20])==[0.,5.,5.]
    print(json.dumps(dict(test='PASS',n=n,results=results),indent=2))
if __name__=='__main__':run()
