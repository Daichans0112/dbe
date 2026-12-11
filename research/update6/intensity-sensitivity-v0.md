# Intensity sensitivity v0 — 2026-12-12
Status: executed isolated analytical proxy, NOT full engine CI, NOT candidate approval. Source pinned 14b8b94 training.py and health.py, combined hazard from health-exposure-v2. 200 deterministic templates x 143 days x 2 roles x 2 health models x 5 intensity levels = 572000 player-days. Identical templates and pseudo-random draws across arms. Hypothetical B match load 1.3 on 5/6 days, P load 5 on 1/6 days; fixed 7-day injury interruption, no lineup or annual settlement, no skill gain measured. Durability standardized -1.9..1.9, recovery -1.5..1.5, daily recovery uses existing health formula plus candidate B .18. Training effort and .08 fatigue scaled together, exposure discounted by pre-training load; no fatigue reset. Results are sensitivity only; expected conditional hazard sum not injury count. Standardized durability and simplified schedules are not actual world population.
```json
[
  {
    "role": "B",
    "model": "current",
    "intensity": 0,
    "exposure": 0,
    "meanFatigue": 23.83,
    "high": 1443,
    "hazard": 0.845,
    "sessions": 0
  },
  {
    "role": "B",
    "model": "current",
    "intensity": 1,
    "exposure": 0.752,
    "meanFatigue": 31.63,
    "high": 2181,
    "hazard": 1.3,
    "sessions": 135.495
  },
  {
    "role": "B",
    "model": "current",
    "intensity": 2,
    "exposure": 1.367,
    "meanFatigue": 39.65,
    "high": 3124,
    "hazard": 1.875,
    "sessions": 132.045
  },
  {
    "role": "B",
    "model": "current",
    "intensity": 4,
    "exposure": 2.179,
    "meanFatigue": 55.76,
    "high": 4993,
    "hazard": 3.377,
    "sessions": 123.165
  },
  {
    "role": "B",
    "model": "current",
    "intensity": 8,
    "exposure": 2.976,
    "meanFatigue": 73.74,
    "high": 7498,
    "hazard": 6.863,
    "sessions": 103.255
  },
  {
    "role": "B",
    "model": "combined",
    "intensity": 0,
    "exposure": 0,
    "meanFatigue": 10.88,
    "high": 89,
    "hazard": 0.343,
    "sessions": 0
  },
  {
    "role": "B",
    "model": "combined",
    "intensity": 1,
    "exposure": 0.897,
    "meanFatigue": 15.37,
    "high": 530,
    "hazard": 0.427,
    "sessions": 140.38
  },
  {
    "role": "B",
    "model": "combined",
    "intensity": 2,
    "exposure": 1.7,
    "meanFatigue": 21.37,
    "high": 1163,
    "hazard": 0.565,
    "sessions": 139.395
  },
  {
    "role": "B",
    "model": "combined",
    "intensity": 4,
    "exposure": 2.903,
    "meanFatigue": 38.31,
    "high": 3472,
    "hazard": 1.049,
    "sessions": 135.905
  },
  {
    "role": "B",
    "model": "combined",
    "intensity": 8,
    "exposure": 3.633,
    "meanFatigue": 80.01,
    "high": 9984,
    "hazard": 2.769,
    "sessions": 121.335
  },
  {
    "role": "P",
    "model": "current",
    "intensity": 0,
    "exposure": 0,
    "meanFatigue": 7.56,
    "high": 0,
    "hazard": 0.113,
    "sessions": 0
  },
  {
    "role": "P",
    "model": "current",
    "intensity": 1,
    "exposure": 0.907,
    "meanFatigue": 8.22,
    "high": 0,
    "hazard": 0.114,
    "sessions": 142.43
  },
  {
    "role": "P",
    "model": "current",
    "intensity": 2,
    "exposure": 1.8,
    "meanFatigue": 8.92,
    "high": 0,
    "hazard": 0.115,
    "sessions": 142.43
  },
  {
    "role": "P",
    "model": "current",
    "intensity": 4,
    "exposure": 3.53,
    "meanFatigue": 10.47,
    "high": 0,
    "hazard": 0.116,
    "sessions": 142.43
  },
  {
    "role": "P",
    "model": "current",
    "intensity": 8,
    "exposure": 6.662,
    "meanFatigue": 14.45,
    "high": 0,
    "hazard": 0.119,
    "sessions": 142.43
  },
  {
    "role": "P",
    "model": "combined",
    "intensity": 0,
    "exposure": 0,
    "meanFatigue": 7.55,
    "high": 0,
    "hazard": 0.151,
    "sessions": 0
  },
  {
    "role": "P",
    "model": "combined",
    "intensity": 1,
    "exposure": 0.906,
    "meanFatigue": 8.2,
    "high": 0,
    "hazard": 0.152,
    "sessions": 142.2
  },
  {
    "role": "P",
    "model": "combined",
    "intensity": 2,
    "exposure": 1.797,
    "meanFatigue": 8.91,
    "high": 0,
    "hazard": 0.153,
    "sessions": 142.2
  },
  {
    "role": "P",
    "model": "combined",
    "intensity": 4,
    "exposure": 3.524,
    "meanFatigue": 10.45,
    "high": 0,
    "hazard": 0.155,
    "sessions": 142.17
  },
  {
    "role": "P",
    "model": "combined",
    "intensity": 8,
    "exposure": 6.65,
    "meanFatigue": 14.41,
    "high": 0,
    "hazard": 0.159,
    "sessions": 142.12
  }
]
```
Next full-engine acceptance: instrument actual integrated.daily_training, use original training routine once per session with intensity scaling of exposure/direct gain and fatigue, preserve talent headroom, compare annual budget and mature gains, do not multiply post-settlement gains, record real injury deadlines, missed games, selection, ERA/OPS, training days. Include ordinary/no training, adaptive rest and high intensity; verify checkpoint determinism. No paid boost proposal until baseline validated. No LAB or product modifications.