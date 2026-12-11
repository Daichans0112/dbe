"""Run three weekly headless replays from each provided real save checkpoint."""
import hashlib,json,sys,time
from pathlib import Path
from browser_bridge import Bridge
for path in map(Path,sys.argv[1:]):
 raw=path.read_text()
 for sample in range(3):
  b=Bridge()
  b.restore({'auto':raw},present=False)
  tick=time.perf_counter()
  b.step(dict(op='advance',days=7))
  elapsed=time.perf_counter()-tick
  print(path.stem,round(elapsed,6),hashlib.sha256(json.dumps(b.state,sort_keys=True).encode()).hexdigest(),flush=True)
