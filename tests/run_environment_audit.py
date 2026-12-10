"""Validate a run-to-win conversion candidate against official NPB team results."""
import argparse
import json
from pathlib import Path
from statistics import mean


def compare(teams):
    # Credit a half win for ties so both teams share one game of win value.
    points=[((r['runs']-r['runs_allowed'])/r['games'],
             (r['wins']+.5*r['ties'])/r['games']-.5) for r in teams]
    def slope(rows):
        return sum(x*y for x,y in rows)/sum(x*x for x,_ in rows)
    estimates=[slope(points[:i]+points[i+1:]) for i in range(len(points))]
    return dict(
        run_to_win=1/slope(points),
        held_out_mae_current_runs_per_win_10=mean(abs(x/10-y) for x,y in points),
        held_out_mae_fitted=mean(abs(a*x-y) for a,(x,y) in zip(estimates,points)),
        runs_per_game=sum(r['runs'] for r in teams)/sum(r['games'] for r in teams),
        average=sum(r['hits'] for r in teams)/sum(r['ab'] for r in teams))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('audit',type=Path)
    args=parser.parse_args()
    print(json.dumps(compare(json.loads(args.audit.read_text())['npb2025']),indent=2))
