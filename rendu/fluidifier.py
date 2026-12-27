"""Ajoute K-1 images calculées entre deux rendus (compensation de mouvement ffmpeg).
python fluidifier.py <dossier des rendus> <dossier de sortie> <début> <fin> [K=2]"""
import os, shutil, subprocess, sys, tempfile
import numpy as np
from PIL import Image

src, dst, a, b = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
K = int(sys.argv[5]) if len(sys.argv) > 5 else 2
os.makedirs(dst, exist_ok=True)
n = len([f for f in os.listdir(src) if f.endswith('.png')])
b = min(b, n - 1)
for d in range(a, b, 6):
    f = min(b, d + 6)
    if all(os.path.exists('%s/%03d.png' % (dst, i)) for i in range(d * K, f * K + 1)):
        continue
    with tempfile.TemporaryDirectory(dir=dst) as t:
        # deux images de marge de chaque côté : le filtre a besoin de voisins
        for j, i in enumerate(range(d - 2, f + 3)):
            os.symlink(os.path.abspath('%s/%03d.png' % (src, max(0, min(n - 1, i)))), '%s/e%02d.png' % (t, j))
        subprocess.run(['ffmpeg', '-v', 'error', '-framerate', '1', '-i', t + '/e%02d.png', '-vf',
                        'minterpolate=fps=%d:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1:scd=none' % K, t + '/s%03d.png'], check=True)
        lu = lambda p: np.asarray(Image.open(p).convert('L').resize((320, 180))).astype(float)
        ref = lu('%s/%03d.png' % (src, d + 1))
        sorties = sorted(x for x in os.listdir(t) if x[0] == 's')
        ec = [abs(lu(t + '/' + x) - ref).mean() for x in sorties[:24]]
        r0 = int(np.argmin(ec)) - K          # rang, dans la sortie, du rendu d
        assert min(ec) < 1.5, ec
        for i in range(d * K, f * K + 1):
            q = '%s/%03d.png' % (dst, i)
            if i % K == 0:
                shutil.copy('%s/%03d.png' % (src, i // K), q)
            else:
                shutil.move('%s/%s' % (t, sorties[r0 + i - d * K]), q)
    print('OK', d, f, flush=True)
