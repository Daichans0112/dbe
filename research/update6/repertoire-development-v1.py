"""Synthetic pitch development probe. Not a production or calibrated model."""
from random import Random
from statistics import mean
import json
FAMILIES={'fastball':('four_seam','two_seam','cutter'),'slider':('slider','hard_slider','sweeper','vertical_slider'),'curve':('curve','slow_curve','power_curve','knuckle_curve'),'fork':('fork','splitter'),'change':('changeup','circle_change','palm'),'run':('shoot','sinker','screwball'),'special':('knuckle','eephus')}
TYPES=[x for k,v in FAMILIES.items() for x in v if x!='four_seam']
def gen(i):
 r=Random(f'arsenal:{i}')
 n=r.choices([1,2,3,4,5,6],[2,20,40,27,9,2])[0]
 pitches={}
 for name in ['four_seam']+r.sample(TYPES,n-1):
  exceptional=r.random()<.008
  ceiling=min(120,max(45,r.gauss(78,12)+(25 if exceptional else 0)))
  pitches[name]=[ceiling,min(ceiling,max(20,r.gauss(55,10))),r.uniform(35,80)]
 return pitches
def career(i,plan):
 p=gen(i)
 for year in range(8):
  r=Random(f'arsenal-development:{i}:{year}')
  if plan=='expand' and year%2==0:
   choices=[x for x in TYPES if x not in p]
   if choices and r.random()<.65:
    name=r.choice(choices); ceiling=max(45,min(120,r.gauss(78,12)))
    p[name]=[ceiling,25.,20.]
    budget=.55
   else:budget=1.
  else:budget=1.
  target=max(p,key=lambda k:p[k][0]-p[k][1]) if plan=='expand' else max(p,key=lambda k:p[k][1])
  for k,(cap,q,m) in p.items():
   share=budget*((.65 if k==target else 0)+.35/len(p))
   p[k]=[cap,min(cap,q+(cap-q)*.45*share),min(100,m+(100-m)*.5*share)]
 return p
def probe(n=10000):
 out={}
 for plan in ('initial','focus','expand'):
  rows=[gen(i) if plan=='initial' else career(i,plan) for i in range(n)]
  out[plan]=dict(mean_count=round(mean(map(len,rows)),3),mean_best=round(mean(max(v[1] for v in p.values()) for p in rows),3),elite=sum(any(v[1]>100 for v in p.values()) for p in rows),six_plus=sum(len(p)>=6 for p in rows),mean_mastery=round(mean(mean(v[2] for v in p.values()) for p in rows),3))
 return out
def test():
 assert sum(map(len,FAMILIES.values()))==21
 for i in range(1000):
  for plan in ('focus','expand'):
   p=career(i,plan)
   assert p==career(i,plan)
   assert all(20<=q<=cap<=120 and 0<=m<=100 for cap,q,m in p.values())
   assert set(gen(i))<=set(p)
   if plan=='focus':assert len(p)==len(gen(i))
 return 'PASS'
if __name__=='__main__':print(json.dumps(dict(test=test(),n=10000,result=probe()),indent=2))
