"""Audit-only hooks; compare matched careers without changing production saves."""
import argparse
import json
from collections import Counter
from unittest.mock import patch
import awakening
import integrated
import career_exposure_audit as audit
from awakening_policy_probe import probability

def run(seed, role, policy, years, teams, games, plan):
    practice = Counter()
    misses = Counter()
    draws = []
    original_training = integrated.daily_training
    original_awaken = awakening.awaken
    def train(p, method, day, season_days):
        result = original_training(p, method, day, season_days)
        if result:
            practice[p.id, day//365] += 1
        return result
    def awaken(p, year, age, peak, *, world_seed=None):
        a = p.ability
        if a.get('secret_awakenings'):
            return None
        options = awakening.candidates(a, age, peak)
        if not options:
            return None
        days = practice[p.id, year-2027]
        chance = probability(policy, days, max(games), misses[p.id])
        rng = awakening.random.Random(awakening.awakening_key(p,year,age,world_seed))
        success = rng.random() < chance
        draws.append(dict(id=p.id,year=year,practice=days,misses=misses[p.id],chance=chance,success=success))
        if not success:
            misses[p.id] += 1
            return None
        special = [o for o in options if o[1] is None]
        basic = [o for o in options if o[1] is not None]
        pool = special if special and (not basic or rng.random()<.35) else basic
        kind,index = rng.choice(pool)
        record = awakening.commit(a,year,kind,index,rng)
        a.setdefault('secret_awakenings',[]).append(record)
        return dict(year=year,id=p.id,event='awakening',secret=record,success=True,
                    outcome='secret',declined=False,before={},after={})
    with patch.object(integrated,'daily_training',train), patch.object(audit,'awaken',awaken):
        rows = audit.audit_world(seed,years,teams,games,role,plan)
    focus = next(r for r in rows if r['focus'])
    return dict(policy=policy,focus=focus,focus_draws=[d for d in draws if d['id']==focus['player_id']],
                cohorts=audit.summary(rows,years))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--seed',type=int,default=42)
    p.add_argument('--role',choices=['B','P'],default='B')
    p.add_argument('--years',type=int,default=20)
    p.add_argument('--teams',type=int,default=12)
    p.add_argument('--games',type=int,nargs=2,default=[143,120])
    p.add_argument('--plan',choices=['balanced','analysis'],default='analysis')
    p.add_argument('--policy',choices=['base','C','D','CD'],default='base')
    a=p.parse_args()
    print(json.dumps(run(a.seed,a.role,a.policy,a.years,a.teams,tuple(a.games),a.plan),ensure_ascii=False))
