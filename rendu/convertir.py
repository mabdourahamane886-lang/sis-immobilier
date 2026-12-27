"""PNG Cycles -> WebP étalonnés pour le site. python convertir.py <dossier des rendus>"""
import glob, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image

src = sys.argv[1]
dst = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'public', 'rendus')


def etalonner(f, chaud=.5):
    a = np.asarray(Image.open(f).convert('RGB')).astype(np.float32) / 255
    a = a * (1 + chaud * np.array([.045, .008, -.07], np.float32))
    y = a.mean(2, keepdims=True)
    a = y + (a - y) * 1.14
    a = a + .10 * (a - .5) * (1 - np.abs(2 * a - 1).clip(0, 1))
    return Image.fromarray((a.clip(0, 1) * 255 + .5).astype(np.uint8))


def ecrire(im, nom, q):
    os.makedirs(os.path.dirname(os.path.join(dst, nom)), exist_ok=True)
    im.save(os.path.join(dst, nom), quality=q, method=6)


def sequence(t):
    f, nom, ext, q = t
    n = int(os.path.basename(f)[:-4])
    if ext == '.webp':              # version allégée : un rendu sur deux
        if n % 2:
            return
        n //= 2
    im, cible = etalonner(f), os.path.join(dst, nom, '%03d%s' % (n, ext))
    im.save(cible, quality=q, **({'speed': 5} if ext == '.avif' else {'method': 6}))


def fixe(f):
    n = os.path.basename(f)[:-4]
    ecrire(etalonner(f, 0 if n.startswith('plan') else .45), n + '.webp', 78)


if __name__ == '__main__':
    # seqL/seqP : rendus d'origine (WebP) ; fluL/fluP : séquence complétée par fluidifier.py (AVIF)
    taches = [(f, nom, ext, q) for d, nom, ext, q in (('seqL', 'paysage', '.webp', 66), ('seqP', 'portrait', '.webp', 66), ('fluL', 'paysage', '.avif', 43), ('fluP', 'portrait', '.avif', 43))
              for f in sorted(glob.glob('%s/%s/*.png' % (src, d)))]
    for nom in ('paysage', 'portrait'):
        os.makedirs(os.path.join(dst, nom), exist_ok=True)
    with ProcessPoolExecutor(3) as ex:
        list(ex.map(sequence, taches))
        list(ex.map(fixe, sorted(glob.glob('%s/fixes/*.png' % src))))
    for nom, i in dict(terrain=6, fondations=34, murs=50, charpente=94, facade=178, finale=192).items():
        f = '%s/seqL/%03d.png' % (src, i)
        if os.path.exists(f):
            ecrire(etalonner(f), 'etape-%s.webp' % nom, 80)
            if nom == 'finale':
                im = etalonner(f)
                h = round(im.width * 630 / 1200)
                t = (im.height - h) // 2
                im.crop((0, t, im.width, t + h)).resize((1200, 630)).save(os.path.join(dst, 'partage.jpg'), quality=84)
