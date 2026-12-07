"""v13-style connectivity for the dug llc90 file: every pair of adjacent wet cells (incl. across face
edges) must share >= 25 m of water column: overlap = min(top_i, top_j) - max(bed_i, bed_j), top = draft
(0 if no ice). If 0 < overlap... or overlap < 25 m: deepen the higher bed to min(top) - 25 m. Iterate."""
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import llc
O = os.environ.get('LLC90_WORK', os.path.expanduser('~/llc90_test')) + '/inputs'; n = 90; NEED = 25.0
D = llc.read_faces(f'{O}/depth_llc90_dug.bin', n); I = llc.read_faces(f'{O}/draft_llc90_dug.bin', n)
Bd, d3 = llc.to_band(D); Bi, i3 = llc.to_band(I)
Bd, d3 = Bd.astype(np.float64), d3.astype(np.float64)
pairs_x = (np.arange(4 * n), (np.arange(4 * n) + 1) % (4 * n))
def fix(da, ta, db, tb):
    """vectorised over arrays of pairs; returns new beds (da, db)"""
    wet = (da < 0) & (db < 0)
    top = np.minimum(ta, tb); ov = top - np.maximum(da, db)
    bad = wet & (ov < NEED - 0.001)
    newbed = top - NEED - 0.01
    da = np.where(bad & (da > db), np.minimum(da, newbed), da)
    db = np.where(bad & (db >= da), np.minimum(db, newbed), db)
    return da, db, int(bad.sum())
for it in range(50):
    nb = 0
    a, b, c = fix(Bd, Bi, np.roll(Bd, -1, 0), np.roll(Bi, -1, 0)); Bd = a; Bd = np.minimum(Bd, np.roll(b, 1, 0)); nb += c
    a, b, c = fix(Bd[:, :-1], Bi[:, :-1], Bd[:, 1:], Bi[:, 1:]); Bd[:, :-1] = a; Bd[:, 1:] = np.minimum(Bd[:, 1:], b); nb += c
    a, b, c = fix(d3[:-1], i3[:-1], d3[1:], i3[1:]); d3[:-1] = a; d3[1:] = np.minimum(d3[1:], b); nb += c
    a, b, c = fix(d3[:, :-1], i3[:, :-1], d3[:, 1:], i3[:, 1:]); d3[:, :-1] = a; d3[:, 1:] = np.minimum(d3[:, 1:], b); nb += c
    for (bx, by), (cj, ci) in llc.cap_pairs(n):
        a, b, c = fix(Bd[bx, by], Bi[bx, by], d3[cj, ci], i3[cj, ci]); Bd[bx, by] = a; d3[cj, ci] = np.minimum(d3[cj, ci], b); nb += c
    print('iteration', it, 'thin pairs fixed', nb)
    if nb == 0: break
D2 = llc.from_band(Bd.astype(np.float32), d3.astype(np.float32))
rac = [llc.block_sum(r.astype(np.float64), 12) for r in llc.read_faces(os.environ.get('BOX_PUBLIC', os.path.expanduser('~/Library/CloudStorage/Box-Box/Public')) + '/grid/LLC_1080/RAC.data', 1080)]
print('cells deepened', sum(int((a < b).sum()) for a, b in zip(D2, D)), 'volume added %.2e m3' % sum(float(((b - a) * r).sum()) for a, b, r in zip(D2, D, rac)))
llc.write_faces(f'{O}/depth_llc90_dug.bin', D2)
