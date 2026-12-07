"""Plain llc90 grid (tile001-006.mitgrid) by 12x12 coarsening of the llc1080 mitgrid files.
Corners exact; centres = llc1080 corner at the block middle; lengths and areas = sums of llc1080 values
(shifted windows at face edges use a mirrored half)."""
import os, numpy as np
S = os.environ.get('BOX_PUBLIC', os.path.expanduser('~/Library/CloudStorage/Box-Box/Public')) + '/grid/LLC_1080'
O = os.environ.get('LLC90_WORK', os.path.expanduser('~/llc90_test')) + '/grid'; os.makedirs(O, exist_ok=True)
NAMES = ['XC', 'YC', 'DXF', 'DYF', 'RAC', 'XG', 'YG', 'DXV', 'DYU', 'RAZ', 'DXC', 'DYC', 'RAW', 'RAS', 'DXG', 'DYG']
k, h = 12, 6
DIMS = [(1080, 3240), (1080, 3240), (1080, 1080), (3240, 1080), (3240, 1080), (1080, 1080)]   # (nx, ny)

def wsum(a, axis, shift):
    """sum over windows of k cells along axis; window I covers [k*I - shift, k*I - shift + k). a holds cells only."""
    if shift:
        pad = [(0, 0)] * a.ndim; pad[axis] = (h, h)
        a = np.pad(a, pad, mode='symmetric')
        sl = [slice(None)] * a.ndim
        n = a.shape[axis] - 2 * h
        out = []
        for I in range(n // k + 1):
            sl[axis] = slice(k * I, k * I + k); out.append(a[tuple(sl)].sum(axis=axis))
        return np.stack(out, axis=axis)
    s = list(a.shape); s[axis:axis + 1] = [s[axis] // k, k]
    return a.reshape(s).sum(axis=axis + 1)

for t, (nx, ny) in enumerate(DIMS, 1):
    f = np.fromfile(f'{S}/tile{t:03d}.mitgrid', '>f8').reshape(16, ny + 1, nx + 1)
    F = dict(zip(NAMES, f))
    nxc, nyc = nx // k, ny // k
    out = {}
    out['XG'] = F['XG'][::k, ::k]; out['YG'] = F['YG'][::k, ::k]
    for v, g in (('XC', 'XG'), ('YC', 'YG')):
        c = np.zeros((nyc + 1, nxc + 1)); c[:nyc, :nxc] = F[g][h::k, h::k][:nyc, :nxc]
        c[nyc, :] = c[nyc - 1, :]; c[:, nxc] = c[:, nxc - 1]; out[v] = c
    dxg = F['DXG'][:, :nx]; dyg = F['DYG'][:ny, :]; rac = F['RAC'][:ny, :nx]
    Z = lambda: np.zeros((nyc + 1, nxc + 1))
    o = Z(); o[:, :nxc] = wsum(dxg[::k], 1, 0); out['DXG'] = o
    o = Z(); o[:nyc, :] = wsum(dyg[:, ::k], 0, 0); out['DYG'] = o
    o = Z(); o[:nyc, :nxc] = wsum(wsum(rac, 0, 0), 1, 0); out['RAC'] = o
    o = Z(); o[:nyc, :nxc] = wsum(dxg[h::k][:nyc], 1, 0); out['DXF'] = o
    o = Z(); o[:nyc, :nxc] = wsum(dyg[:, h::k][:, :nxc], 0, 0); out['DYF'] = o
    o = Z(); o[:nyc, :] = wsum(dxg[h::k][:nyc], 1, 1); out['DXC'] = o
    o = Z(); o[:, :nxc] = wsum(dyg[:, h::k][:, :nxc], 0, 1); out['DYC'] = o
    o = Z(); o[:, :] = wsum(dxg[::k], 1, 1); out['DXV'] = o
    o = Z(); o[:, :] = wsum(dyg[:, ::k], 0, 1); out['DYU'] = o
    o = Z(); o[:nyc, :] = wsum(wsum(rac, 0, 0), 1, 1); out['RAW'] = o
    o = Z(); o[:, :nxc] = wsum(wsum(rac, 0, 1), 1, 0); out['RAS'] = o
    o = Z(); o[:, :] = wsum(wsum(rac, 0, 1), 1, 1); out['RAZ'] = o
    np.stack([out[v] for v in NAMES]).astype('>f8').tofile(f'{O}/tile{t:03d}.mitgrid')
    print(t, (nxc, nyc), 'RAC sum ratio %.12f' % (out['RAC'][:nyc, :nxc].sum() / rac.sum()),
          'min DXG/DYG/DXC/DYC km %.1f %.1f %.1f %.1f' % tuple(out[v][:nyc, :nxc].min() / 1e3 for v in ('DXG', 'DYG', 'DXC', 'DYC')))
