"""llc90 test inputs from llc1080 files (llc90 nests in llc1080: 12x12 blocks).
  depth_llc90_new.bin / draft_llc90_new.bin : GEBCO26onLLC llc1080 -> RAC-weighted 12x12 mean (run C)
  depth_llc90_dug.bin / draft_llc90_dug.bin : same, then v13-style digging (runs A, A', B):
       open ocean water column >= 15 m, cavity water column >= 50 m (bed deepened)
  THETA/SALT/SI*_llc90.bin : ECCO v4r5 1 Jan 2023 (on llc1080) -> wet-weighted 12x12 mean, gaps filled
"""
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import llc
B = os.environ.get('BOX_PUBLIC', os.path.expanduser('~/Library/CloudStorage/Box-Box/Public'))
G90, G1080 = f'{B}/grid/ECCO_V4r4', f'{B}/grid/LLC_1080'
NEW = f'{B}/trillium/GEBCO/GEBCO26onLLC'
IC = f'{B}/trillium/ECCOv4r5'
O = os.environ.get('LLC90_WORK', os.path.expanduser('~/llc90_test')) + '/inputs'; os.makedirs(O, exist_ok=True)
n, k, Nr = 90, 12, 173

# nesting check
for v in ('XG', 'YG'):
    a, b = llc.read_faces(f'{G90}/{v}.data', 90), llc.read_faces(f'{G1080}/{v}.data', 1080)
    print(v, 'max |llc90 - llc1080[::12]|', max(float(np.abs(x - y[::k, ::k]).max()) for x, y in zip(a, b)))
rac = llc.read_faces(f'{G1080}/RAC.data', 1080)
rac90 = [llc.block_sum(r.astype(np.float64), k) for r in rac]

D = llc.read_faces(f'{NEW}/depth_llc1080_GEBCO2026FI_BMA4.1_BMG7.bin', 1080)
I = llc.read_faces(f'{NEW}/draft_llc1080_GEBCO2026FI_BMA4.1_BMG7.bin', 1080)
D9 = [llc.block_mean(d, k, w) for d, w in zip(D, rac)]
I9 = [llc.block_mean(i, k, w) for i, w in zip(I, rac)]
keep, nmain, removed = llc.keep_main_ocean([d < 0 for d in D9])
for f in range(5):
    lake = (D9[f] < 0) & ~keep[f]; D9[f][lake] = 0; I9[f][lake] = 0
    I9[f][D9[f] == 0] = 0
print('llc90 new: wet', sum((d < 0).sum() for d in D9), 'cavity', sum((i < 0).sum() for i in I9),
      'lake cells removed', int(removed.sum()), 'wct<1m', sum(((d < 0) & (i - d < 1)).sum() for d, i in zip(D9, I9)))
llc.write_faces(f'{O}/depth_llc90_new.bin', D9); llc.write_faces(f'{O}/draft_llc90_new.bin', I9)

Dd = []
for d, i in zip(D9, I9):
    d = d.copy(); wet = d < 0
    need = np.where(i < 0, 50.0, 15.0)
    d[wet] = np.minimum(d[wet], i[wet] - need[wet])
    Dd.append(d)
print('llc90 dug: cells deepened', sum(((a < b)).sum() for a, b in zip(Dd, D9)),
      'volume added %.2e m3' % sum(float(((b - a) * r).sum()) for a, b, r in zip(Dd, D9, rac90)))
llc.write_faces(f'{O}/depth_llc90_dug.bin', Dd); llc.write_faces(f'{O}/draft_llc90_dug.bin', I9)

def coarsen_ic(path, nz):
    m = np.fromfile(path, '>f4').reshape(nz, -1)
    out = []
    for z in range(nz):
        fz = llc.read_faces_from_array(m[z], 1080) if hasattr(llc, 'read_faces_from_array') else None
        out.append(fz)
    return out
def faces_of(vec, nn):
    res, o = [], 0
    for s in llc.SHAPES(nn):
        c = s[0] * s[1]; res.append(vec[o:o + c].reshape(s)); o += c
    return res
for name, nz in (('THETA', Nr), ('SALT', Nr), ('SIarea', 1), ('SIheff', 1), ('SIhsnow', 1)):
    m = np.fromfile(f'{IC}/{name}_1jan23_v4r5_on_LLC1080.bin', '>f4').reshape(nz, -1)
    S = np.fromfile(f'{IC}/SALT_1jan23_v4r5_on_LLC1080.bin', '>f4', count=13 * 1080 * 1080 * (nz if nz > 1 else 1)).reshape(nz if nz > 1 else 1, -1)
    out = np.zeros((nz, 13 * n * n), '>f4')
    for z in range(nz):
        v, w = faces_of(m[z], 1080), faces_of((S[z] > 0).astype(np.float64), 1080)
        cv = [llc.block_sum(a.astype(np.float64) * b * r, k) for a, b, r in zip(v, w, rac)]
        cw = [llc.block_sum(b * r, k) for b, r in zip(w, rac)]
        vec = np.concatenate([(a / np.where(b > 0, b, 1)).ravel() for a, b in zip(cv, cw)])
        ok = np.concatenate([(b > 0).ravel() for b in cw])
        if nz > 1:                                        # fill gaps: level mean of wet cells, else level above
            vec[~ok] = vec[ok].mean() if ok.any() else (out[z - 1][~ok] if z else 0)
        out[z] = vec
    out.tofile(f'{O}/{name}_llc90.bin')
    print(name, 'level0 min/max %.2f/%.2f' % (out[0].min(), out[0].max()))
