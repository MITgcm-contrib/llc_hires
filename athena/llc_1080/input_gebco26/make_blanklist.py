"""Blank-tile list for llc1080 (5 facets) from the bathymetry and ice-draft files,
without a 1-step model run (gives the same list as the "Empty tile" method of
readme_blanktiles.txt: checked on GEBCO2025_on_LLC1080_v13b.bin, 891 tiles).

  python3 make_blanklist.py DEPTH.bin [DRAFT.bin] [sNx sNy]

Writes data.exch2_<sNx>x<sNy>x<nPx> (topology as data.exch2_90x54x2229) and
prints nPx. A tile is blank when it has no cell with depth < 0 and
draft - depth > 0. Tiles are numbered facet by facet, x fastest (exch2).
Files: big-endian real*4, llc compact format, 1080x14040.
"""
import sys
import numpy as np

N = 1080
SHAPES = [(3 * N, N), (3 * N, N), (N, N), (N, 3 * N), (N, 3 * N)]   # (ny, nx) of facets 1-5


def read_faces(path):
    m = np.fromfile(path, '>f4')
    assert m.size == 13 * N * N, (path, m.size)
    out, o = [], 0
    for s in SHAPES:
        out.append(m[o:o + s[0] * s[1]].reshape(s))
        o += s[0] * s[1]
    return out


def blanklist(depth, draft=None, snx=90, sny=54):
    D = read_faces(depth)
    I = read_faces(draft) if draft else [np.zeros_like(d) for d in D]
    blank, t = [], 0
    for d, i in zip(D, I):
        wet = (d < 0) & (i - d > 0)
        ny, nx = wet.shape
        for J in range(ny // sny):
            for K in range(nx // snx):
                t += 1
                if not wet[J * sny:(J + 1) * sny, K * snx:(K + 1) * snx].any():
                    blank.append(t)
    return blank, t


HEAD = """# EXCH2 Package: Wrapper-2 User Choice
# blanklist made by make_blanklist.py from %s
 &W2_EXCH2_PARM01
  W2_printMsg= 0,
  W2_mapIO   = 1,
#
#-- 5 facets llc_1080 topology (drop facet 6 and its connection):
  preDefTopol = 0,
  dimsFacets = 1080, 3240, 1080, 3240, 1080, 1080, 3240, 1080, 3240, 1080, 0, 0,
  facetEdgeLink(1,1)= 3.4, 0. , 2.4, 5.1,
  facetEdgeLink(1,2)= 3.2, 0. , 4.2, 1.3,
  facetEdgeLink(1,3)= 5.4, 2.1, 4.4, 1.1,
  facetEdgeLink(1,4)= 5.2, 2.3, 0. , 3.3,
  facetEdgeLink(1,5)= 1.4, 4.1, 0. , 3.1,
"""

if __name__ == '__main__':
    a = sys.argv[1:]
    depth = a[0]
    draft = a[1] if len(a) > 1 and not a[1].isdigit() else None
    nums = [int(x) for x in a if x.isdigit()]
    snx, sny = (nums + [90, 54])[:2] if nums else (90, 54)
    b, nt = blanklist(depth, draft, snx, sny)
    npx = nt - len(b)
    name = 'data.exch2_%dx%dx%d' % (snx, sny, npx)
    with open(name, 'w') as f:
        f.write(HEAD % depth.split('/')[-1])
        f.write('  blanklist=' + ',\n'.join(map(str, b)) + '\n &\n')
    print('%d tiles, %d blank, nPx = %d -> %s' % (nt, len(b), npx, name))
