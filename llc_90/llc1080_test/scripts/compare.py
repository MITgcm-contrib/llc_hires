"""Compare llc90 test runs from their %MON records (every 6 h).
  python3 compare.py         : differences between runs in $LLC90_WORK (A' - A, B - A', ...)
  python3 compare.py --ref   : each run in $LLC90_WORK against the reference in ../results/
"""
import re, os, sys
T = os.environ.get('LLC90_WORK', os.path.expanduser('~/llc90_test'))
REF = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'results')
RUNS = ['A', 'Ap6', 'Ap', 'B', 'C', 'B6', 'C6', 'B6s', 'C6s']
KEYS = ['dynstat_eta_max', 'dynstat_eta_min', 'dynstat_eta_sd', 'dynstat_uvel_max', 'dynstat_vvel_max',
        'dynstat_theta_mean', 'dynstat_salt_mean', 'seaice_area_mean', 'seaice_heff_mean']
def mon(run, ref=False):
    f = f'{REF}/{run}.mon' if ref else f'{T}/run_{run}/STDOUT.0000'
    if not os.path.exists(f): return {}
    recs, cur = {}, None
    for line in open(f):
        m = re.search(r'%MON (\w+)\s*=\s*(\S+)', line)
        if not m: continue
        k, v = m.group(1), m.group(2)
        if k == 'time_tsnumber': cur = int(v); recs[cur] = {}
        elif cur is not None:
            try: recs[cur][k] = float(v.replace('D', 'E'))
            except ValueError: pass
    return recs
M = {r: mon(r) for r in RUNS}
if '--ref' in sys.argv:
    print('max |run - reference| over the common monitor records (0 = identical)')
    for r in RUNS:
        R = mon(r, ref=True)
        if not (M[r] and R): continue
        s = sorted(set(M[r]) & set(R))
        print(f'{r:4s} steps {s[0]}-{s[-1]}: ' + ', '.join(
            f"{k.replace('dynstat_', '')} {max(abs(M[r][i].get(k, 0) - R[i].get(k, 0)) for i in s):.1e}" for k in KEYS))
    sys.exit()
for r in RUNS:
    if M[r]:
        last = max(M[r]); print(f'{r:4s} last step {last} ({last*300/86400:.2f} d)')
print()
pairs = [('Ap6', 'A', 'code 69f->69t'), ('Ap', 'Ap6', 'implicDiv2DFlow 0.6->1'), ('B', 'Ap', 'wetdry on (v13-style bathy)'),
         ('C', 'B', 'new bathy, no digging'), ('B6', 'Ap6', 'wetdry on, 0.6 (new pkg)'), ('C6', 'B6', 'new bathy, 0.6'), ('C6', 'C', 'C: 1.0->0.6'),
         ('B6s', 'B6', 'wdShearDepth 0->2 m'), ('C6s', 'C6', 'wdShearDepth 0->2 m')]
for k in KEYS:
    print(k)
    for a, b, lab in pairs:
        if not (M[a] and M[b]): continue
        s = sorted(set(M[a]) & set(M[b]))
        if not s: continue
        n = s[-1]; va, vb = M[a][n].get(k), M[b][n].get(k)
        if va is None or vb is None: continue
        dmax = max(abs(M[a][i].get(k, 0) - M[b][i].get(k, 0)) for i in s)
        print(f'   {a:>3s} - {b:<3s} ({lab:28s}) at step {n}: {va:.6e} vs {vb:.6e}  max|diff| over time {dmax:.3e}')
for r in ('B', 'C', 'B6', 'C6', 'B6s', 'C6s'):
    f = f'{T}/run_{r}/STDOUT.0000'
    if os.path.exists(f):
        w = [l.strip() for l in open(f) if 'WETDRY_MON' in l or '%MON wd' in l]
        print(f'\n{r} wetdry monitor (last 12 lines):'); print('\n'.join(w[-12:]) or '   none')
