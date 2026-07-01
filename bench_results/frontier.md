# sortfrontier: how long a list can a model sort, and how does it fail?

Random integer lists (deterministic per length, identical across models and
conditions). Ground truth is Python's sorted(). Frontier = longest list sorted at
>=0.5, contiguous. Errors split into order errors (right numbers, wrong order) and
set errors (numbers dropped or altered - a tracking failure). direct vs CoT.

## 1.5B

  cond     L=3   L=5   L=8   L=12  L=16   frontier
  direct   0.80  0.68  0.60  0.40  0.12    8
  cot      0.97  0.82  0.65  0.35  0.10    8

- CoT extends the sort frontier by 0 (from 8 to 8)
- CoT vs direct (paired): rescue 31 vs sabotage 19, McNemar p=0.1189
  direct errors that are SET errors (dropped/altered numbers) by length:
    L3:0.00  L5:0.08  L8:0.25  L12:0.67  L16:0.97

## 0.5B

  cond     L=3   L=5   L=8   L=12  L=16   frontier
  direct   0.78  0.70  0.30  0.00  0.03    5
  cot      0.53  0.47  0.28  0.05  0.00    3

- CoT extends the sort frontier by -2 (from 5 to 3)
- CoT vs direct (paired): rescue 8 vs sabotage 27, McNemar p=0.001878
  direct errors that are SET errors (dropped/altered numbers) by length:
    L3:0.00  L5:0.00  L8:0.43  L12:0.70  L16:0.97

