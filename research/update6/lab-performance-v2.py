"""Matched host-side performance probe, old LAB vs deployed LAB. Not mobile browser."""
import json,tempfile,sys,time,statistics as st,subprocess,os
from pathlib import Path
def child():
 from browser_bridge import Bridge
 from contextlib import redirect_stdout
 from io import StringIO
 rows=[]
 for role in ('B','P'):
  for days in (1,7,30):
   for i in range(5):
    with redirect_stdout(StringIO()):
     b=Bridge();b.step(dict(op='new',seed=981+i,role=role,**({'update6_model':1} if os.getenv('MODEL')=='1' else {})))
     t=time.perf_counter();b.act(dict(op='advance',days=days,stop_on_status=False));engine=time.perf_counter()-t
     t=time.perf_counter();raw=json.dumps(b.slots);serialized=time.perf_counter()-t
     rows.append(dict(role=role,days=days,seed=981+i,engine=engine,serialization=serialized,bytes=len(raw.encode())))
 print(json.dumps(rows))
if __name__=='__main__':
 if len(sys.argv)>1:child()
 else:
  results={}
  for label,path in [('old','old/engine_bundle.json'),('new','pinned/engine_bundle.json'),('G','pinned/engine_bundle.json')]:
   with tempfile.TemporaryDirectory() as tmp:
    for k,v in json.loads(Path(path).read_text()).items():(Path(tmp)/k).write_text(v)
    out=subprocess.check_output([sys.executable,__file__,'child'],env=dict(os.environ,PYTHONPATH=tmp,MODEL='1' if label=='G' else '0'),text=True)
    results[label]=json.loads(out)
  print(json.dumps(dict(test='PASS',results=results),indent=2))
