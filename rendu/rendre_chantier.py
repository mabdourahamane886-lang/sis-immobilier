"""python rendre_chantier.py <dossier> <paysage|portrait> <nb images> <échantillons> <largeur> [i,j,…]"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from villa import *

out, fmt, N, spp, W = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
idx = [int(i) for i in sys.argv[6].split(',')] if len(sys.argv) > 6 else range(N)
por = fmt == 'portrait'
s = reset(W, round(W * 16 / 9) if por else round(W * 9 / 16), spp)
v = Villa()
os.makedirs(out, exist_ok=True)
for i in idx:
    f = '%s/%03d.png' % (out, i)
    if os.path.exists(f):
        continue
    t = time.time()
    p = i / (N - 1)
    v.etat(p)
    vue(p, por)
    s.render.filepath = f
    bpy.ops.render.render(write_still=True)
    print('IMG', i, round(time.time() - t, 1), flush=True)
