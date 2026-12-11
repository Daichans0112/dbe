"""Controlled match-engine equal-sum specialists; not a natural career test."""
import argparse, contextlib, hashlib, json, os, random, sys, tempfile
from collections import Counter
from pathlib import Path
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--bundle',type=Path,required=True)
    p.add_argument('--role',choices=['B','P'],required=True)
    p.add_argument('--model',type=int,choices=[0,2],required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    raw=a.bundle.read_bytes()
    sha=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    assert sha=='d68d631a1cabbe9d57fae5a9e689710d0553fad1'
    with tempfile.TemporaryDirectory() as tmp:
        for name,src in json.loads(raw).items():
            assert Path(name).name==name and name.endswith('.py')
            (Path(tmp)/name).write_text(src,encoding='utf-8')
        sys.path.insert(0,tmp)
        from roster import make,POSITIONS
        from league_config import LeagueConfig
        from match import season
        from awards import batting
        profiles={'balanced':[60,60,60],'axis0':[90,45,45],'axis1':[45,90,45],'axis2':[45,45,90],
                  'extreme0':[100,40,40],'extreme1':[40,100,40],'extreme2':[40,40,100]}
        rows=[]
        for label,skill in profiles.items():
            for seed in (509,510,511):
                r=random.Random(seed)
                clubs=[{role:[make(r,1+t*26+(13 if role=='P' else 0)+i,POSITIONS[i%9] if role=='B' else 'C') for i in range(13)] for role in ('B','P')} for t in range(4)]
                for t,club in enumerate(clubs):
                    for role,players in club.items():
                        for player in players:
                            player.update(foundation_policy=1,skill=list(skill) if t==0 and role==a.role else [50]*3)
                with open(os.devnull,'w') as sink,contextlib.redirect_stdout(sink):
                    result=season(seed,config=LeagueConfig(4,143),roster=clubs,match_model=a.model)
                team=result['teams'][0]
                groups={'all':team[a.role]} if a.role=='B' else {'all':team['P'],'rotation_slots':team['P'][:6],'relief_slots':team['P'][6:]}
                for group,players in groups.items():
                    totals=Counter()
                    for player in players: totals.update(player)
                    h,ab,pa=batting(totals)
                    rows.append(dict(seed=seed,profile=label,skill=skill,group=group,totals=dict(totals),
                                     hits=h,ab=ab,pa=pa,team_wins=team['W'],team_losses=team['L']))
        a.output.write_text(json.dumps(dict(bundle_sha=sha,role=a.role,model=a.model,rows=rows),indent=2),encoding='utf-8')
if __name__=='__main__':main()
