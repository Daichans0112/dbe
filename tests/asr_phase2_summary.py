"""Summarize paired ASR conditions, including interaction residuals."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from statistics import mean


def ratio(x,y):
    return x/y if y else None


def metrics(row):
    o=row['outcome']
    rec=o['first']
    v=dict(G=rec.get('G',0),war=o['first_war'],club_RA=o['club_runs_allowed'].get('first',0))
    if 'positions' in o:
        at=[p for p in o['positions'] if p['tier']=='first' and p['position']==row['context']]
        f=at[0] if at else {}
        chances=f.get('FCH',0)
        errors=f.get('FCE',0)+f.get('FTE',0)
        v.update(position_games=f.get('games',0),chances=chances,
                 out_pct=ratio(f.get('FO',0),chances),errors=errors,error_pct=ratio(errors,chances),
                 catch_errors=f.get('FCE',0),throw_errors=f.get('FTE',0),
                 defense_war=o['defense_war'],position_proxy=o['position_proxy_war'])
    else:
        games=o['games'].get('first',[])
        trace=[x for x in o['outing_trace'] if x['tier']=='first']
        entries=[x for x in trace if x['event'] in ('start','relief')]
        exits=[x for x in trace if x['event']=='exit']
        starts={x['day'] for x in trace if x['event']=='start'}
        reasons=Counter(x['reason'] for x in exits)
        ip=rec.get('O',0)/3
        v.update(GS=rec.get('GS',0),IP=ip,RA9=ratio(9*rec.get('R',0),ip),
                 ERA=ratio(9*rec.get('ER',0),ip),WAR_per_IP=ratio(v['war'],ip),
                 gap=ratio(sum(x['days_since_previous'] or 0 for x in games),
                           sum(x['days_since_previous'] is not None for x in games)),
                 entry_load=ratio(sum(x['load'] for x in entries),len(entries)),
                 avg_pre_recovery=ratio(sum(x['pre_recovery_load'] for x in games),len(games)),
                 avg_end_load=ratio(sum(x['end_load'] for x in games),len(games)),
                 exit_BF=ratio(sum(x['bf'] for x in exits),len(exits)),
                 starter_exit_BF=ratio(sum(x['bf'] for x in exits if x['day'] in starts),
                                       sum(x['day'] in starts for x in exits)),
                 exit_limit=reasons['limit'],exit_runs=reasons['runs'],exit_closer=reasons['closer'])
        bf=sum(x['batters'] for x in games)
        v.update(K_pct=ratio(rec.get('K',0),bf),BB_pct=ratio(rec.get('BB',0),bf),
                 HR_pct=ratio(rec.get('HR',0),bf),SB=rec.get('SB',0),CS=rec.get('CS',0))
    return v


def delta(target, reference):
    value={k:x-reference[k] for k,x in target.items() if x is not None and reference[k] is not None}
    if target.get('WAR_per_IP') is not None and reference.get('WAR_per_IP') is not None:
        value['war_workload_component']=value['IP']*mean((target['WAR_per_IP'],reference['WAR_per_IP']))
        value['war_rate_component']=value['WAR_per_IP']*mean((target['IP'],reference['IP']))
    return value


def summarize(data):
    cube=defaultdict(dict)
    for row in data['rows']:
        cube[row['context'],json.dumps(row['rules'],sort_keys=True),row['seed']][row['arm']]=metrics(row)
    collected=defaultdict(lambda:defaultdict(dict))
    for (context,rules,seed),arms in cube.items():
        def record(label,values):
            for k,v in values.items():
                collected[context,rules,label][k][seed]=v
        record('base', {k:v for k,v in arms['base'].items() if v is not None})
        changes={name:delta(values,arms['base']) for name,values in arms.items() if name!='base'}
        for name, values in changes.items():
            record(name,values)
        for names in (('range_fit','range','fit'),('catch_arm','catch','arm')):
            full,x,y=names
            if all(name in changes for name in names):
                record(full+'_interaction',{k:v-changes[x][k]-changes[y][k]
                           for k,v in changes[full].items() if k in changes[x] and k in changes[y]})
    return [dict(context=c,rules=json.loads(r),contrast=a,
                metrics={k:dict(n=len(s),mean=mean(s.values()),by_seed=s) for k,s in values.items()})
            for (c,r,a),values in collected.items()]


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('result',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    data=json.loads(args.result.read_text())
    summaries=summarize(data)
    args.output.write_text(json.dumps(dict(config=data['config'],summaries=summaries),ensure_ascii=False,indent=2)+'\n')
    for entry in summaries:
        short=dict(entry,metrics={k:entry['metrics'][k] for k in
          ('position_games','chances','out_pct','errors','defense_war','position_proxy','club_RA',
           'G','GS','IP','ERA','RA9','war','gap','avg_pre_recovery','avg_end_load','entry_load','exit_BF',
           'starter_exit_BF','exit_limit','exit_runs','exit_closer','K_pct','BB_pct','HR_pct','SB','CS',
           'war_workload_component','war_rate_component') if k in entry['metrics']})
        print('ASR '+json.dumps(short,ensure_ascii=False,separators=(',',':')))
