"""Pièces configurables. python interieurs.py <dossier> <salon|chambre|enfants|cuisine|bain|cour> <spp> <largeur> [variantes,…|-] [portrait]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from commun import *

out, piece, spp, W = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
only = sys.argv[5].split(',') if len(sys.argv) > 5 and sys.argv[5] != '-' else None
por = len(sys.argv) > 6 and sys.argv[6] == 'portrait'
s = reset(W, round(W * 16 / 9) if por else round(W * 9 / 16), spp, .0)
os.makedirs(out, exist_ok=True)


def rendre(nom):
    if only and nom not in only:
        return
    s.render.filepath = '%s/%s%s.png' % (out, nom, '-m' if por else '')
    bpy.ops.render.render(write_still=True)
    print('IMG', nom, flush=True)


def swap(objs, mat):
    for o in objs:
        o.data.materials.clear()
        o.data.materials.append(mat)


def arr(name, items, mat, b=.012):
    return boxes(name, items, mat, b)


def facade(y, x0, x1, z0, z1, axis='y', n=1, tir=False, pts=None):
    """Portes à cadre (shaker). Renvoie (pavés, poignées)."""
    P, H = [], []
    w = (x1 - x0) / n
    for i in range(n):
        a, b = x0 + i * w + .006, x0 + (i + 1) * w - .006
        c, d = z0 + .006, z1 - .006
        f = .065
        for (u0, u1, v0, v1, e) in ((a, b, c, d, .012), (a, a + f, c, d, .026), (b - f, b, c, d, .026), (a, b, c, c + f, .026), (a, b, d - f, d, .026)):
            P.append((u0, u1, v0, v1, e))
        if tir:
            H.append(((a + b) / 2 - .09, (a + b) / 2 + .09, (c + d) / 2, None))
        else:
            hx = b - .035 if i % 2 == 0 else a + .035
            H.append((hx, None, z1 - .32 if z0 < .5 else z0 + .08, .22))
    return P, H


def pose(P, H, axis, pos, sens, mat, hmat):
    """axis 'y' : plan x-z à y=pos ; 'x' : plan y-z à x=pos. sens : direction de la face visible."""
    def bx(u0, u1, v0, v1, e, e0=0):
        a, b = sorted((pos + sens * e0, pos + sens * e))
        return (u0, a, v0, u1, b, v1) if axis == 'y' else (a, u0, v0, b, u1, v1)
    o = arr('facade', [bx(*p) for p in P], mat, .004)
    h = []
    for a, b, z, L in H:
        h.append(bx(a, b, z - .006, z + .006, .055, .043) if b else bx(a - .006, a + .006, z, z + L, .055, .043))
        for q in ((a + .01, b - .01) if b else (z + .01, z + L - .01)):
            h.append(bx(q - .005, q + .005, z - .005, z + .005, .05, .02) if b else bx(a - .005, a + .005, q - .005, q + .005, .05, .02))
    return o, arr('poignees', h, hmat, .003)


blanc = plain('mur', (.8, .77, .71), .85, var=.02)
plafond = plain('plafond', (.86, .85, .82), .9, var=.01)
laiton = plain('laiton', (.7, .45, .17), .25, .95, var=.05)
noir = plain('noir', (.02, .02, .022), .4, .4, var=.05)
eau_verre = Mat('verre_clair').set(color=(.95, 1., .98), rough=.0)
eau_verre.p.inputs['Alpha'].default_value = .1
verre = eau_verre.m


def fenetre_x(x, y0, y1, z0, z1, m=noir):
    e = .035
    ym, zm = (y0 + y1) / 2, z0 + (z1 - z0) * .55
    arr('fen', [(x - .05, y0, z0, x + .03, y0 + e, z1), (x - .05, y1 - e, z0, x + .03, y1, z1), (x - .05, y0, z0, x + .03, y1, z0 + e), (x - .05, y0, z1 - e, x + .03, y1, z1), (x - .02, ym - .012, z0, x + .02, ym + .012, z1), (x - .03, y0, zm - .02, x + .02, y1, zm + .02)], m, .004)


def fenetre_y(y, x0, x1, z0, z1, nx=2, m=noir):
    e = .04
    it = [(x0, y - .05, z0, x0 + e, y + .05, z1), (x1 - e, y - .05, z0, x1, y + .05, z1), (x0, y - .05, z0, x1, y + .05, z0 + e), (x0, y - .05, z1 - e, x1, y + .05, z1)]
    for i in range(1, nx):
        c = x0 + (x1 - x0) * i / nx
        it.append((c - .02, y - .04, z0, c + .02, y + .03, z1))
    for f in (.33, .66):
        c = z0 + (z1 - z0) * f
        it.append((x0, y - .02, c - .01, x1, y + .02, c + .01))
    arr('fen', it, m, .004)


def mur_perce_y(y, x0, x1, H, op, mat, t=.2):
    """mur à y, percé d'ouvertures (x0,x1,z0,z1)"""
    zs = sorted({0, H, *[o[2] for o in op], *[o[3] for o in op]})
    it = []
    for a, b in zip(zs, zs[1:]):
        c = x0
        for o in sorted(op):
            if o[2] < (a + b) / 2 < o[3]:
                it.append((c, y, a, o[0], y + t, b))
                c = o[1]
        it.append((c, y, a, x1, y + t, b))
    boxes('mur', it, mat)


def mur_perce_x(x, y0, y1, H, op, mat, t=.2):
    zs = sorted({0, H, *[o[2] for o in op], *[o[3] for o in op]})
    it = []
    for a, b in zip(zs, zs[1:]):
        c = y0
        for o in sorted(op):
            if o[2] < (a + b) / 2 < o[3]:
                it.append((x, c, a, x + t, o[0], b))
                c = o[1]
        it.append((x, c, a, x + t, y1, b))
    boxes('mur', it, mat)


def dehors():
    ciel(math.radians(38), math.radians(20), strength=.32, sun=5, clouds=True)
    rng = np.random.default_rng(1)
    mesh('sol_ext', [(-60, -60, -.4), (60, -60, -.4), (60, 60, -.4), (-60, 60, -.4)], [(0, 1, 2, 3)], plain('sable', (.55, .36, .2), .9))
    t = tree('neem', 2, plain('ec', (.13, .08, .05), .9), leaf_mat('fn', (.04, .1, .02), (.12, .22, .04)))
    hide(t)
    return t


# ================================================= SALON ET CHAMBRES : éléments communs
def coussin(at, taille, mat, rot=(0, 0, 0), n=18, e=4):
    """Coussin gonflé, centré sur at. taille : (largeur, profondeur, épaisseur)."""
    v, f = [], []
    for sg in (1, -1):
        for j in range(n + 1):
            for i in range(n + 1):
                u, w = 2 * i / n - 1, 2 * j / n - 1
                h = max(0, (1 - abs(u) ** e) * (1 - abs(w) ** e)) ** .5
                v.append((u * taille[0] / 2, w * taille[1] / 2, sg * h * taille[2] / 2))
    m = (n + 1) ** 2
    for k in (0, m):
        for j in range(n):
            for i in range(n):
                a = k + j * (n + 1) + i
                q = (a, a + 1, a + n + 2, a + n + 1)
                f.append(q if k == 0 else q[::-1])
    o = mesh('coussin', v, f, mat, True)
    o.location, o.rotation_euler = at, rot
    return o


def rideau(axe, pos, a, b, z0, z1, mat, amp=.05):
    n = int((b - a) * 90)
    pts = [(a + (b - a) * i / n, pos + amp * math.sin(i / n * (b - a) * 48) + .012 * math.sin(i * 1.7)) for i in range(n + 1)]
    v = [((p, q, z) if axe == 'x' else (q, p, z)) for z in (z0, z1) for p, q in pts]
    return mesh('rideau', v, [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)], mat, True)


def tele(centre, larg, axe='y', sens=-1):
    """Téléviseur allumé sur la villa SIS. axe 'y' : posé sur un mur du fond ; 'x' : mur latéral."""
    x, y, z = centre
    l, h = larg / 2, larg * 9 / 32
    ep = .045
    bx = (x - l, min(y, y + sens * ep), z - h, x + l, max(y, y + sens * ep), z + h) if axe == 'y' else (min(x, x + sens * ep), y - l, z - h, max(x, x + sens * ep), y + l, z + h)
    arr('tv', [bx], noir, .006)
    m = Mat('ecran')
    im = m.n('TexImage')
    im.image = D.images.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'public', 'rendus', 'etape-finale.webp'))
    m.l(m.n('UVMap').outputs[0], im.inputs[0])
    m.set(color=(0., 0., 0.), rough=.15, ecolor=im.outputs[0], emit=1.5)
    l, h = l - .012, h - .012
    if axe == 'y':
        q = y + sens * (ep + .002)
        v = [(x - l, q, z - h), (x + l, q, z - h), (x + l, q, z + h), (x - l, q, z + h)]
    else:
        q = x + sens * (ep + .002)
        v = [(q, y - l, z - h), (q, y + l, z - h), (q, y + l, z + h), (q, y - l, z + h)]
    o = mesh('image', v, [(0, 1, 2, 3)], m.m)
    uv = o.data.uv_layers.new()
    for k, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[k].uv = c


def suspension(at, r, haut, plaf, puissance=14):
    p = wood('vannerie', (.45, .28, .11), (.68, .47, .22), scale=3, rough=.8)
    prof = [(.16 * r, haut), (.55 * r, haut * .86), (.86 * r, haut * .45), (r, 0)]
    lines = [[(q * math.cos(a + sg * z * 1.6), q * math.sin(a + sg * z * 1.6), z) for q, z in prof] for a in np.linspace(0, 2 * math.pi, 52, endpoint=False) for sg in (1, -1)]
    tube('panier', lines, .0042, p, res=1).location = at
    for q, z in prof:
        tube('cercle', [[(q * math.cos(a), q * math.sin(a), z) for a in np.linspace(0, 6.283, 48)]], .007, p, res=1).location = at
    tube('fil', [[(at[0], at[1], at[2] + haut), (at[0], at[1], plaf)]], .005, noir)
    lathe('amp', [(0, 0), (.05, .04), (.03, .12), (0, .12)], glow('amp', (1., .7, .4), puissance), (at[0], at[1], at[2] + haut * .35))


def paniers_muraux(centre, axe):
    """Vans tressés du Sahel accrochés au mur."""
    cx, cy, cz = centre
    for k, (d, z, r) in enumerate(((0, 0, .3), (.5, .2, .2), (.42, -.24, .17), (-.45, -.14, .19), (-.38, .27, .15))):
        m = Mat('van%d' % k)
        t = m.n('TexCoord').outputs['Object']
        ln = m.n('VectorMath', operation='LENGTH')
        m.l(t, ln.inputs[0])
        w = m.math('SINE', m.math('MULTIPLY', ln.outputs['Value'], (62, 80, 95, 70, 90)[k]))
        m.set(color=m.ramp(w, [(.35, (.62, .42, .2)), (.6, ((.2, .07, .03), (.03, .1, .06), (.42, .14, .04), (.05, .04, .03), (.35, .2, .06))[k])]), rough=.85)
        o = lathe('van', [(0, .02), (r * .6, .03), (r, .07), (r * .98, .05), (0, 0)], m.m, n=56)
        o.location = (cx + d, cy, cz + z) if axe == 'y' else (cx, cy + d, cz + z)
        o.rotation_euler = (math.pi / 2, 0, 0) if axe == 'y' else (0, math.pi / 2, 0)


def lampe(at, h=.42, pied=None):
    lathe('pied', [(0, 0), (.07, 0), (.085, .07), (.05, .17), (.02, .21), (.012, h * .62), (0, h * .62)], pied or plain('gres', (.5, .24, .13), .6), at, 32)
    ab = Mat('abat').set(color=(.8, .68, .5), rough=.9, ecolor=(1., .66, .36), emit=2.2).m
    lathe('abat', [(.15, h * .55), (.11, h)], ab, at, 40)


def plante(at, H=1.5, graine=3):
    x, y, z = at
    lathe('pot', [(0, 0), (.14, 0), (.2, .38), (.18, .38), (0, .34)], plain('terre', (.5, .23, .12), .8), at)
    br = plain('brun', (.12, .07, .04), .8)
    tube('tiges', [[(x, y, z + .3), (x + .04, y, z + H * .8)], [(x, y, z + .3), (x - .14, y - .05, z + H * .65)], [(x, y, z + .3), (x + .16, y - .04, z + H * .6)]], .012, br)
    leaves('fic', [(x, y, z + H * .62), (x + .05, y, z + H * .85), (x - .12, y - .05, z + H * .7), (x + .15, y - .04, z + H * .66)], 120, .17, .1, leaf_mat('fi', (.03, .09, .02), (.08, .2, .04)), np.random.default_rng(graine))


def coque(X0, X1, Y1, H, fen, mur, Y0=-6.0):
    """Pièce ouverte côté caméra : fenêtres sur le mur de droite, rideaux, plafond à gorge lumineuse."""
    t = dehors()
    for x, y in ((9, 1), (11, 4), (10, -2.5), (13, 1.8), (8.5, 5.5)):
        instance(t, (x, y, -.4), x, 1.0)
    boxes('sol', [(X0 - .2, Y0, -.1, X1 + .2, Y1 + .2, 0)], tiles('parquet', (.44, .29, .17), (.35, .22, .125), (.12, .07, .04), 1.3, .16, .35, .37, .003).m)
    boxes('plafond', [(X0 - .2, Y0, H, X1 + .2, Y1 + .2, H + .1)], plafond)
    c = .42
    boxes('gorge', [(X0, Y0, H - .14, X0 + c, Y1, H - .09), (X1 - c, Y0, H - .14, X1, Y1, H - .09), (X0 + c, Y1 - c, H - .14, X1 - c, Y1, H - .09)], plafond)
    led = glow('led', (1., .72, .42), 7)
    boxes('leds', [(X0 + c - .06, Y0, H - .088, X0 + c - .04, Y1 - c, H - .075), (X1 - c + .04, Y0, H - .088, X1 - c + .06, Y1 - c, H - .075), (X0 + c, Y1 - c + .04, H - .088, X1 - c, Y1 - c + .06, H - .075)], led)
    boxes('murs', [(X0 - .2, Y1, 0, X1 + .2, Y1 + .2, H), (X0 - .2, Y0, 0, X0, Y1, H)], mur)
    mur_perce_x(X1, Y0, Y1, H, fen, mur)
    for a, b, d, e in fen:
        fenetre_x(X1 + .06, a, b, d, e)
    arr('plinthes', [(X0, Y1 - .015, 0, X1, Y1, .09), (X0, Y0, 0, X0 + .015, Y1, .09), (X1 - .015, Y0, 0, X1, Y1, .09)], plain('pl', (.82, .8, .76), .5), .003)


def tasseaux(x0, x1, y, z0, z1, mat):
    n = int((x1 - x0) / .055)
    p = (x1 - x0) / n
    fond = boxes('fond', [(x0, y - .012, z0, x1, y, z1)], plain('fd', (.03, .025, .02), .9))
    return boxes('tasseaux', [(x0 + i * p, y - .04, z0, x0 + i * p + p * .62, y - .012, z1) for i in range(n)], mat, .003, 0)


def tapis(x0, y0, x1, y1, mat):
    return arr('tapis', [(x0, y0, 0, x1, y1, .022)], mat, .01)


def tissu(nom, c):
    return plain(nom, c, .95, var=.1, bump=.35, scale=5)


tmp = plain('provisoire', (.7, .7, .7)) if piece in ('salon', 'chambre', 'enfants') else None
noyer = wood('noyer', (.12, .055, .025), (.24, .12, .055), axis=0)
noyer_v = wood('noyer_v', (.13, .06, .028), (.26, .13, .06), axis=2)
noyer_y = wood('noyer_y', (.12, .055, .025), (.24, .12, .055), axis=1)
chene = wood('chene', (.36, .22, .11), (.55, .37, .2), axis=0)
chene_v = wood('chene_v', (.36, .22, .11), (.55, .37, .2), axis=2)

# =============================================================== SALON
if piece == 'salon':
    X0, X1, Y1, H = -3.7, 3.7, 3.5, 3.0
    coque(X0, X1, Y1, H, [(-1.9, -.3, .1, 2.45), (.5, 2.1, .1, 2.45)], blanc)
    voile = tissu('lin', (.74, .68, .58))
    for a, b in ((-2.5, -1.95), (-.25, .45), (2.12, 2.65)):
        rideau('y', X1 - .13, a, b, .03, H - .16, voile)
    # mur de la télévision
    T = [tasseaux(-1.75, 1.75, Y1, .0, H - .14, tmp)]
    arr('panneau', [(-1.32, Y1 - .07, .78, 1.32, Y1 - .04, 2.22)], plain('ardoise', (.055, .055, .055), .5), .006)
    boxes('halo', [(-1.3, Y1 - .046, .765, 1.3, Y1 - .042, .78), (-1.3, Y1 - .046, 2.22, 1.3, Y1 - .042, 2.235)], glow('halo', (1., .7, .4), 16))
    tele((0, Y1 - .07, 1.5), 2.05)
    T.append(arr('meuble', [(-1.6, 2.98, .24, 1.6, 3.44, .56)], tmp, .008))
    arr('joints', [(x - .003, 2.976, .25, x + .003, 2.982, .55) for x in (-.8, 0, .8)], noir, 0)
    arr('barre', [(-.5, 3.05, .56, .5, 3.15, .62)], noir, .02)
    lathe('vase', [(0, 0), (.07, 0), (.11, .12), (.06, .3), (.035, .36), (.03, .36)], plain('vz', (.52, .25, .14), .6), (-1.3, 3.2, .56))
    lathe('vase2', [(0, 0), (.05, 0), (.08, .06), (.07, .16), (.03, .2), (.025, .2)], plain('vz2', (.7, .66, .58), .5), (-1.08, 3.2, .56))
    leaves('herbes', [(-1.3, 3.2, 1.12)], 110, .13, .06, leaf_mat('sec', (.3, .2, .08), (.55, .4, .18)), np.random.default_rng(8))
    arr('livres', [(1.0, 3.08, .56, 1.34, 3.32, .6), (1.03, 3.1, .6, 1.31, 3.3, .635)], plain('livre', (.12, .2, .15), .7), .004)
    # canapé d'angle
    C = [arr('base', [(-3.5, -1.5, .12, -2.5, 2.3, .36), (-2.5, 1.5, .12, -1.95, 2.3, .36)], tmp, .03)]
    C.append(arr('dos', [(-3.52, -1.5, .3, -3.26, 2.3, .8), (-3.52, -1.74, .12, -2.5, -1.5, .62)], tmp, .06))
    for y in (-.92, .22, 1.44):
        C.append(coussin((-2.88, y, .43), (.98, 1.16, .26), tmp, e=9))
    C.append(coussin((-2.18, 1.92, .43), (.5, .8, .26), tmp, e=9))
    for y in (-.92, .22, 1.4):
        C.append(coussin((-3.2, y, .74), (.58, 1.08, .26), tmp, (0, 1.32, 0), e=6))
    arr('pieds', [(x, y, 0, x + .05, y + .05, .13) for x in (-3.45, -2.6) for y in (-1.65, 2.2)], noir, .004)
    D2 = [coussin((-3.02, y, .76), (.46, .46, .2), tmp, (0, 1.15, a)) for y, a in ((-1.2, .15), (1.75, -.2))]
    D3 = [coussin((-3.0, y, .74), (.42, .42, .19), tmp, (0, 1.1, a)) for y, a in ((-.82, -.1), (.5, .1))]
    # fauteuils
    for y, r in ((-.55, 2.9), (1.15, 3.35)):
        g = [arr('assise', [(-.36, -.38, .3, .36, .38, .42)], tmp, .04), coussin((0, 0, .47), (.68, .72, .2), tmp, e=8), coussin((-.32, 0, .74), (.6, .72, .2), tmp, (0, 1.32, 0), e=7)]
        C += g[1:]
        b = tube('cadre', [[(.36, q, 0), (.34, q, .56), (-.36, q, .6), (-.5, q, 0)] for q in (-.41, .41)] + [[(-.42, -.41, .32), (-.42, .41, .32)], [(.35, -.41, .32), (.35, .41, .32)]], .02, noyer)
        swap([g[0]], noyer)
        for o in g + [b]:
            m = Vector(o.location)
            m.rotate(__import__('mathutils').Euler((0, 0, r)))
            o.location = m + Vector((1.85, y, 0))
            o.rotation_mode = 'QUATERNION'
            o.rotation_quaternion = __import__('mathutils').Euler((0, 0, r)).to_quaternion() @ o.rotation_euler.to_quaternion()
    R = [tapis(-2.75, -1.75, 1.95, 2.0, tmp)]
    # tables basses
    lathe('table', [(0, .0), (.3, .0), (.3, .02), (.06, .05), (.05, .33), (.5, .35), (.5, .385), (0, .385)], noyer, (-.75, .15, .022), 64)
    lathe('table2', [(0, .0), (.2, .0), (.2, .02), (.04, .05), (.04, .24), (.33, .26), (.33, .29), (0, .29)], marble('mt', (.82, .8, .77), (.38, .36, .35)), (-.05, -.42, .022), 64)
    lathe('coupe', [(0, 0), (.07, 0), (.08, .02), (.17, .08), (.18, .09), (.16, .08), (.05, .03), (0, .03)], plain('gres2', (.16, .1, .06), .4), (-.85, .25, .41))
    arr('revue', [(-.75, -.12, .41, -.5, .06, .425)], plain('rev', (.75, .7, .6), .6), .002)
    paniers_muraux((X0 + .01, .5, 1.85), 'x')
    suspension((-.7, .2, 2.05), .42, .42, H)
    # lampadaire, plante
    tube('lampadaire', [[(-3.2, 2.85, 0), (-3.2, 2.85, 1.5)]], .014, laiton)
    lathe('soc', [(0, 0), (.15, 0), (.15, .02), (0, .02)], laiton, (-3.2, 2.85, 0))
    lathe('abat', [(.24, 1.42), (.17, 1.78)], Mat('ab').set(color=(.8, .68, .5), rough=.9, ecolor=(1., .66, .36), emit=2.4).m, (-3.2, 2.85, 0))
    plante((2.75, 2.95, 0), 1.75)
    area((X1 - .3, .1, 1.5), (-1, .3, .6), 2.0, 170, (1, .94, .86), 3.4)
    area((0, -5.4, 2.6), (0, 1.5, 1), 4, 90, (1, .95, .88), 2)
    area((-.6, .4, 2.82), (-.6, .4, 0), 3.4, 42, (1, .88, .74), 2.6)
    camera((.75, -4.7, 1.55), (-.32, 1.6, 1.18), fov=70)
    if por:
        camera((.9, -5.6, 1.6), (-.32, 1.6, 1.32), fov=45)
    s.view_settings.exposure = .15
    tp = tissu('tp', (.6, .52, .41))
    V = {'sable': (tissu('t1', (.6, .52, .41)), tissu('t2', (.42, .17, .07)), tissu('t3', (.13, .17, .1)), chene_v, tp),
         'vert': (tissu('t4', (.045, .12, .075)), tissu('t5', (.6, .36, .08)), tissu('t6', (.66, .6, .5)), noyer_v, tissu('tv', (.6, .55, .45))),
         'terre': (tissu('t7', (.4, .15, .065)), tissu('t8', (.68, .6, .48)), tissu('t9', (.05, .055, .06)), noyer_v, tissu('tt', (.55, .48, .38)))}
    for nom, (a, b, c, d, e) in V.items():
        swap(C, a)
        swap(D2, b)
        swap(D3, c)
        swap(T, d)
        swap(R, e)
        rendre('salon-' + nom)

# =============================================================== CHAMBRE PARENTALE
if piece == 'chambre':
    X0, X1, Y1, H = -3.3, 3.3, 3.3, 2.95
    coque(X0, X1, Y1, H, [(-1.1, .9, .1, 2.4)], blanc)
    voile = tissu('lin', (.76, .7, .6))
    for a, b in ((-1.85, -1.1), (.92, 1.65)):
        rideau('y', X1 - .13, a, b, .03, H - .16, voile)
    bx = .35                                            # axe du lit
    M2 = [tasseaux(bx - 2.0, bx + 2.0, Y1, 0, H - .14, tmp)]
    TT = [arr('tete', [(bx - 1.25 + i * .5, Y1 - .16, .35, bx - .75 + i * .5, Y1 - .04, 1.38) for i in range(5)], tmp, .035)]
    arr('sommier', [(bx - .98, 1.0, .1, bx + .98, 3.16, .32)], noyer, .02)
    drap = tissu('drap', (.8, .77, .71))
    arr('matelas', [(bx - .95, 1.02, .32, bx + .95, 3.14, .56)], drap, .06)
    # couette et plaid, retombant sur les côtés
    def nappe(nom, y0, y1, ep, tombe, mat, plis, graine):
        rng = np.random.default_rng(graine)
        ph = rng.uniform(0, 6, 6)
        nx, ny = 90, max(10, int((y1 - y0) * 36))
        v, larg = [], .97 + ep
        tot = 2 * (larg + tombe)
        for j in range(ny + 1):
            y = y0 + (y1 - y0) * j / ny
            for i in range(nx + 1):
                d = -tot / 2 + tot * i / nx
                ond = plis * (math.sin(d * 5 + ph[0] + y * 3) + .7 * math.sin(y * 9 + ph[1] + d * 2) + .4 * math.sin(d * 13 + y * 7 + ph[2]))
                if abs(d) <= larg:
                    b = (abs(d) / larg) ** 10
                    v.append((bx + d, y, .56 + ep + ond * (1 - b) - .03 * b))
                else:
                    k = abs(d) - larg
                    v.append((bx + math.copysign(larg + .02 + plis * 1.4 * math.sin(y * 14 + ph[3]) * min(1, k * 6), d), y, .53 + ep - k))
        f = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]
        o = mesh(nom, v, f, mat, True)
        so = o.modifiers.new('s', 'SOLIDIFY')
        so.thickness = .03
        so.offset = 1
        return o
    nappe('couette', .98, 2.5, .05, .3, tissu('couette', (.78, .74, .67)), .009, 1)
    PLD = [nappe('plaid', 1.1, 1.72, .095, .36, tmp, .007, 2)]
    boxes('bout', [(bx - .98, .97, .3, bx + .98, 1.02, .61)], tissu('c2', (.78, .74, .67)))
    for x in (-.5, .5):
        coussin((bx + x, 2.93, .86), (.74, .5, .24), drap, (1.15, 0, 0), e=5)
    A = [coussin((bx + x, 2.7, .84), (.56, .56, .22), tmp, (1.1, 0, r)) for x, r in ((-.44, .06), (.44, -.05))]
    B = [coussin((bx, 2.5, .76), (.62, .34, .18), tmp, (1.05, 0, 0))]
    for x in (bx - 1.62, bx + 1.62):
        arr('chevet', [(x - .27, 2.8, .2, x + .27, 3.24, .5)], noyer, .012)
        arr('tir', [(x - .24, 2.79, .345, x + .24, 2.802, .352)], noir, 0)
        arr('pc', [(x + a, b, 0, x + a + .03, b + .03, .2) for a in (-.24, .21) for b in (2.84, 3.18)], noir, .002)
        lampe((x, 3.04, .5), .5)
    arr('livre', [(bx + 1.42, 2.84, .5, bx + 1.6, 2.98, .53)], plain('lv', (.12, .2, .15), .7), .003)
    # télévision et commode sur le mur de gauche
    arr('commode', [(X0, 0, .16, X0 + .46, 2.1, .8)], noyer_y, .01)
    arr('tirs', [(X0 + .458, 0 + .7 * i + .015, .18 + .305 * k, X0 + .474, 0.7 + .7 * i - .015, .47 + .305 * k) for i in range(3) for k in range(2)], noyer_y, .006)
    arr('boutons', [(X0 + .474, 0.29 + .7 * i, .33 + .305 * k, X0 + .49, 0.41 + .7 * i, .342 + .305 * k) for i in range(3) for k in range(2)], laiton, .002)
    arr('pcm', [(X0 + a, b, 0, X0 + a + .04, b + .04, .16) for a in (.04, .38) for b in (.05, 2.01)], noir, .003)
    tele((X0 + .02, 1.05, 1.55), 1.5, 'x', 1)
    lathe('vase', [(0, 0), (.06, 0), (.1, .1), (.05, .26), (.03, .3), (.025, .3)], plain('vz', (.7, .66, .58), .5), (X0 + .22, 1.9, .8))
    leaves('olv', [(X0 + .22, 1.9, 1.27)], 130, .12, .055, leaf_mat('ol', (.05, .1, .03), (.16, .22, .08)), np.random.default_rng(4))
    R = [tapis(bx - 1.75, -.35, bx + 1.75, 2.1, tmp)]
    # banc
    arr('banc', [(bx - .65, .42, .3, bx + .65, .8, .36)], noyer, .008)
    BA = [coussin((bx, .61, .41), (1.3, .38, .16), tmp, e=9)]
    arr('pb', [(bx + a, b, 0, bx + a + .04, b + .04, .3) for a in (-.6, .56) for b in (.46, .72)], noir, .003)
    suspension((bx, 1.0, 2.2), .36, .36, H, 11)
    plante((2.75, 2.55, 0), 1.5, 5)
    area((X1 - .3, -.1, 1.4), (-1, .6, .6), 1.8, 135, (1, .94, .86), 2.6)
    area((0, -5.2, 2.5), (0, 1.5, 1), 4, 82, (1, .95, .88), 2)
    area((bx, .6, 2.78), (bx, .8, 0), 3, 30, (1, .86, .7), 2.4)
    camera((.95, -3.85, 1.55), (-.28, 1.6, 1.08), fov=70)
    if por:
        camera((1.15, -4.9, 1.6), (-.5, 1.6, 1.22), fov=50)
    s.view_settings.exposure = .15
    V = {'lin': (tissu('h1', (.58, .5, .39)), chene_v, tissu('p1', (.42, .18, .08)), tissu('k1', (.5, .42, .31)), tissu('r1', (.6, .54, .44))),
         'nuit': (tissu('h2', (.035, .06, .13)), noyer_v, tissu('p2', (.03, .055, .12)), tissu('k2', (.6, .38, .12)), tissu('r2', (.55, .52, .46))),
         'terre': (tissu('h3', (.38, .15, .07)), noyer_v, tissu('p3', (.055, .12, .075)), tissu('k3', (.62, .5, .34)), tissu('r3', (.58, .5, .4)))}
    for nom, (a, b, c, d, e) in V.items():
        swap(TT + BA, a)
        swap(M2, b)
        swap(PLD, c)
        swap(A, c)
        swap(B, d)
        swap(R, e)
        rendre('chambre-' + nom)

# =============================================================== CHAMBRE DES ENFANTS
if piece == 'enfants':
    X0, X1, Y1, H = -3.1, 3.1, 3.2, 2.95
    coque(X0, X1, Y1, H, [(-.9, .9, .85, 2.35)], blanc)
    voile = tissu('lin', (.78, .73, .64))
    for a, b in ((-1.5, -.92), (.92, 1.5)):
        rideau('y', X1 - .13, a, b, .03, H - .16, voile)
    SB = [boxes('soubassement', [(X0, Y1 - .02, .0, X1, Y1, 1.3), (X0, -6, 0, X0 + .02, Y1, 1.3)], tmp)]
    arr('moulure', [(X0, Y1 - .035, 1.3, X1, Y1, 1.33), (X0, -6, 1.3, X0 + .035, Y1, 1.33)], chene, .004)
    LI, CO = [], []
    drap = tissu('drap', (.82, .79, .73))
    for x in (-1.75, 1.45):
        # lit maisonnette en bois clair
        a, b = x - .52, x + .52
        tube('maison', [[(p, y, 0), (p, y, 1.5), (x, y, 2.05), (2 * x - p, y, 1.5)] for y in (1.1, 3.12) for p in (a, b)] + [[(x, 1.1, 2.05), (x, 3.12, 2.05)]] + [[(p, 1.1, 1.5), (p, 3.12, 1.5)] for p in (a, b)], .028, chene_v)
        arr('cadre', [(a, 1.1, .18, b, 3.12, .34), (a, 3.08, .3, b, 3.12, .85)], chene, .012)
        arr('matelas', [(a + .03, 1.14, .34, b - .03, 3.08, .52)], drap, .05)
        LI.append(coussin((x, 1.85, .54), (1.04, 1.46, .22), tmp, e=14))
        coussin((x, 2.83, .66), (.62, .42, .2), drap, (.55, 0, 0), e=5)
        CO.append(coussin((x + .1, 2.55, .74), (.36, .36, .17), tmp, (.95, 0, .15)))
        # guirlande
        lathe('g', [(0, 0), (.02, .02), (0, .04)], laiton, (x, 3.12, 2.05), 12)
        pts = [(a + (b - a) * i / 24, 1.09, 1.5 + .55 * (1 - abs(2 * i / 24 - 1)) - .03) for i in range(25)]
        led = glow('gl', (1., .72, .4), 26)
        for p in pts[1::2]:
            lathe('led', [(0, -.014), (.014, 0), (0, .014)], led, p, 10)
    # bureau partagé entre les lits
    arr('bureau', [(-.85, 2.62, .7, .6, 3.18, .74)], chene, .008)
    arr('pbu', [(p, q, 0, p + .04, q + .04, .7) for p in (-.82, .53) for q in (2.66, 3.1)], chene_v, .004)
    lampe((.35, 2.98, .74), .42, laiton)
    arr('cahiers', [(-.65, 2.8, .74, -.4, 3.0, .77), (-.62, 2.82, .77, -.42, 2.98, .79)], plain('ch', (.6, .3, .08), .7), .003)
    lathe('potc', [(0, 0), (.04, 0), (.045, .1), (.038, .1), (0, .02)], plain('pc', (.12, .25, .17), .6), (-.15, 3.0, .74), 24)
    for i, c in enumerate(((.6, .1, .05), (.08, .2, .5), (.7, .5, .06), (.1, .35, .15))):
        tube('crayon', [[(-.15 + .008 * i, 3.0, .77), (-.18 + .025 * i, 2.98 + .01 * i, .93)]], .005, plain('cr%d' % i, c, .5))
    arr('etageres', [(-.75, 2.98, z, .5, 3.19, z + .03) for z in (1.5, 1.88)], chene, .005)
    rng = np.random.default_rng(6)
    cols = [plain('liv%d' % i, c, .7) for i, c in enumerate(((.5, .2, .08), (.08, .2, .13), (.65, .48, .16), (.07, .12, .25), (.7, .64, .54)))]
    for z, u, fin in ((1.53, -.7, -.05), (1.91, -.35, .3)):
        while u < fin:
            e, h = rng.uniform(.018, .042), rng.uniform(.17, .25)
            arr('l', [(u, 3.02, z, u + e, 3.17, z + h)], cols[rng.integers(5)], .002)
            u += e + .002
    lathe('globe', [(.0, 0), (.08, .0), (.07, .015), (.012, .03), (.012, .06), (.06, .08), (.1, .14), (.105, .17), (.1, .2), (.06, .26), (0, .28)], plain('gb', (.09, .25, .34), .4, var=.5, scale=14), (.25, 3.08, 1.53), 32)
    # chaise, coffre à jouets, cubes, pouf, ballon
    arr('chaise', [(-.35, 2.05, .42, .05, 2.45, .455), (-.35, 2.05, .62, .05, 2.08, .82)], chene, .012)
    tube('pch', [[(p, q, 0), (p * .9 - .015, q, .43)] for p in (-.33, .03) for q in (2.08, 2.42)] + [[(p, 2.065, .43), (p, 2.065, .8)] for p in (-.32, .02)], .014, chene_v)
    arr('meuble', [(X0, -.9, 0, X0 + .4, .8, .06), (X0, -.9, .84, X0 + .4, .8, .88), (X0, -.9, .44, X0 + .4, .8, .47)] + [(X0, y, .06, X0 + .4, y + .035, .84) for y in (-.9, -.345, .21, .765)] + [(X0, -.9, .06, X0 + .02, .8, .84)], chene, .005)
    BO = [arr('bacs', [(X0 + .04, -.84 + .555 * i, z, X0 + .38, -.38 + .555 * i, z + .27) for i, z in ((0, .07), (1, .07), (2, .07), (1, .48))], tmp, .02)]
    for k, (y, z) in enumerate(((-.7, .48), (-.6, .48), (.35, .48), (.5, .48))):
        arr('jl', [(X0 + .08, y, z, X0 + .3, y + .06, z + .24)], cols[k], .003)
    for i, (y, z, r) in enumerate(((-.6, .88, .3), (-.44, .88, .1), (-.53, 1.0, .5))):
        o = arr('cube', [(-.055, -.055, 0, .055, .055, .11)], cols[i], .008)
        o.location, o.rotation_euler = (X0 + .2, y, z), (0, 0, r)
    lathe('ourson', [(0, 0), (.1, .02), (.12, .1), (.09, .19), (.05, .215), (.085, .25), (.09, .31), (.05, .37), (0, .385)], plain('peluche', (.4, .24, .12), 1, bump=.8), (X0 + .2, .45, .88), 28)
    for q in (-.07, .07):
        coussin((X0 + .2, .45 + q, 1.25), (.05, .06, .06), plain('p2', (.4, .24, .12), 1), n=8, e=2)
    R = [lathe('tapis', [(0, .022), (1.28, .022), (1.3, .0)], tmp, (-.15, .35, 0), 72)]
    PO = [lathe('pouf', [(0, .36), (.2, .36), (.3, .3), (.34, .18), (.3, .05), (.2, 0), (0, 0)], tmp, (.75, .45, .022), 40)]
    lathe('ballon', [(0.0001 + .13 * math.sin(a), .13 - .13 * math.cos(a)) for a in np.linspace(0, math.pi, 20)], plain('bal', (.7, .42, .07), .4), (-.95, -.15, .022), 36)
    for i, (x, y, r, z) in enumerate(((-.35, .1, .3, 0), (-.18, .22, .9, 0), (-.28, .15, .1, .11))):
        o = arr('cube', [(-.055, -.055, 0, .055, .055, .11)], cols[(i + 1) % 5], .008)
        o.location, o.rotation_euler = (x, y, .022 + z), (0, 0, r)
    paniers_muraux((X0 + .03, .2, 1.95), 'x')
    suspension((-.15, .8, 2.2), .34, .34, H, 10)
    area((X1 - .3, 0, 1.6), (-1, .8, .5), 1.5, 120, (1, .95, .88), 1.8)
    area((0, -5, 2.5), (0, 1.5, 1), 4, 88, (1, .96, .9), 2)
    area((0, .8, 2.78), (0, .8, 0), 3, 34, (1, .9, .76), 2.4)
    camera((.7, -3.65, 1.5), (-.22, 1.6, 1.12), fov=70)
    if por:
        camera((.45, -5.0, 1.55), (-.16, 1.6, 1.25), fov=45)
    s.view_settings.exposure = .2
    V = {'ciel': (plain('s1', (.33, .47, .55), .8, var=.02), tissu('q1', (.12, .24, .34)), tissu('w1', (.7, .47, .12)), tissu('u1', (.55, .56, .52))),
         'soleil': (plain('s2', (.72, .5, .2), .8, var=.02), tissu('q2', (.65, .38, .08)), tissu('w2', (.38, .15, .07)), tissu('u2', (.62, .54, .42))),
         'menthe': (plain('s3', (.3, .45, .33), .8, var=.02), tissu('q3', (.09, .24, .14)), tissu('w3', (.68, .32, .16)), tissu('u3', (.58, .57, .47)))}
    for nom, (a, b, c, d) in V.items():
        swap(SB, a)
        swap(LI, b)
        swap(CO + BO + PO, c)
        swap(R, d)
        rendre('enfants-' + nom)

# =============================================================== CUISINE
if piece == 'cuisine':
    t = dehors()
    for x, y in ((9, 1), (11, 4), (10, -2.5), (13, 1.8)):
        instance(t, (x, y, -.4), x, 1.0)
    X0, X1, Y1, H = -3.4, 3.4, 3.2, 3.0
    boxes('sol', [(X0 - .2, -5.5, -.1, X1 + .2, Y1 + .2, 0)], tiles('parquet', (.46, .3, .17), (.36, .22, .12), (.12, .07, .04), 1.3, .15, .35, .37, .003).m)
    boxes('plafond', [(X0 - .2, -5.5, H, X1 + .2, Y1 + .2, H + .1)], plafond)
    boxes('murs', [(X0 - .2, Y1, 0, X1 + .2, Y1 + .2, H), (X0 - .2, -5.5, 0, X0, Y1, H)], blanc)
    fx = [(-.75, .3, 1.1, 2.45), (.65, 1.7, 1.1, 2.45)]
    mur_perce_x(X1, -5.5, Y1, H, fx, blanc)
    for a, b, c, d in fx:
        fenetre_x(X1 + .06, a, b, c, d)
    F, PL = [], []
    tmp = plain('tmp', (.7, .7, .7))

    def add(P, H_, ax, pos, sens):
        o, h = pose(P, H_, ax, pos, sens, tmp, laiton)
        F.append(o)
    # caissons
    corps = [(-2.35, 2.62, .1, 3.4, 3.2, .88), (2.8, -1.6, .1, 3.4, 3.2, .88), (-3.4, .6, 0, -2.72, 3.2, 2.75), (-2.72, 2.85, 1.5, -1.0, 3.2, 2.75), (1.0, 2.85, 1.5, 3.4, 3.2, 2.75), (-3.4, .6, 2.7, -2.7, 3.2, H), (-2.72, 2.82, 2.72, -1.0, 3.2, H), (1.0, 2.82, 2.72, 3.4, 3.2, H)]
    F.append(arr('caissons', corps, tmp, .004))
    add(*facade(0, -2.7, -.5, .12, .87, n=4), 'y', 2.62, -1)
    add(*facade(0, .5, 2.8, .12, .87, n=4), 'y', 2.62, -1)
    for z0, z1 in ((.12, .38), (.38, .64), (.64, .87)):
        add(*facade(0, -1.6, .4, z0, z1, n=1, tir=True), 'x', 2.8, -1)
    add(*facade(0, .4, 2.6, .12, .87, n=4), 'x', 2.8, -1)
    add(*facade(0, -2.72, -1.0, 1.5, 2.3, n=3), 'y', 2.85, -1)
    add(*facade(0, -2.72, -1.0, 2.3, 2.74, n=3), 'y', 2.85, -1)
    add(*facade(0, 1.0, 2.8, 1.5, 2.3, n=3), 'y', 2.85, -1)
    add(*facade(0, 1.0, 2.8, 2.3, 2.74, n=3), 'y', 2.85, -1)
    P, Hh = facade(0, .6, 1.7, .1, 2.05, n=2)
    add(P, [(1.09, None, .85, .75), (1.21, None, .85, .75)], 'x', -2.72, 1)
    add(*facade(0, .6, 1.7, 2.05, 2.74, n=2), 'x', -2.72, 1)
    add(*facade(0, 1.75, 2.8, .1, 2.74, n=2), 'x', -2.72, 1)
    arr('plinthe', [(-2.7, 2.68, 0, 3.4, 3.2, .1), (2.86, -1.6, 0, 3.4, 3.2, .1)], noir, 0)
    # hotte et cuisson
    arr('hotte', [(-.72, 2.55, 1.72, .72, 3.2, 1.95), (-.62, 2.68, 1.95, .62, 3.2, H)], blanc, .02)
    inox = plain('inox', (.5, .5, .5), .25, .95, var=.05)
    arr('piano', [(-.48, 2.58, .12, .48, 3.15, .93)], inox, .01)
    arr('four', [(-.42, 2.565, .22, .42, 2.6, .72)], noir, .008)
    tube('barre', [[(-.38, 2.52, .76), (.38, 2.52, .76)]], .012, laiton)
    for i in range(5):
        lathe('btn', [(0, 0), (.022, 0), (.022, .03), (0, .03)], laiton, (-.32 + i * .16, 2.55, .85), 16).rotation_euler = (math.pi / 2, 0, 0)
    for x in (-.26, .26):
        for y in (2.75, 2.98):
            tube('grille', [[(x - .15, y, .955), (x + .15, y, .955)], [(x, y - .09, .955), (x, y + .09, .955)]], .011, noir)
    # plans de travail
    PL.append(arr('plan', [(-2.72, 2.58, .88, -.49, 3.2, .93), (.49, 2.58, .88, 3.4, 3.2, .93), (2.76, -1.62, .88, 3.4, 2.6, .93)], tmp, .006))
    cred = tiles('zellige', (.74, .7, .61), (.62, .57, .48), (.5, .46, .4), .1, .1, .16, 0, .003, 'xz', .5).m
    boxes('credence', [(-2.72, 3.185, .93, 2.8 + .6, 3.205, 1.72)], cred)
    # îlot
    F.append(arr('ilot', [(-1.35, -.35, .1, 1.35, .55, .9)], tmp, .006))
    PL.append(arr('plan_ilot', [(-1.6, -.75, .9, 1.6, .65, .96), (-1.6, -.75, 0, -1.54, .65, .9), (1.54, -.75, 0, 1.6, .65, .9)], tmp, .006))
    add(facade(0, -1.35, 1.35, .12, .89, n=4)[0], [], 'y', -.35, -1)
    tissu = plain('tissu', (.6, .5, .38), .95, var=.08, bump=.3)
    noyer = wood('noyer', (.12, .055, .025), (.24, .12, .055), axis=2)
    for x in (-1.08, -.36, .36, 1.08):
        y = -.95
        arr('assise', [(x - .23, y - .2, .62, x + .23, y + .24, .72)], tissu, .035)
        v, f = [], []
        for j in range(9):
            for i in range(13):
                a = math.radians(-200 + 220 * i / 12 - 0)
                r = .245 + .02 * j / 8
                z = .66 + .4 * j / 8 * (.55 + .45 * math.sin(math.pi * i / 12) ** .6)
                v.append((x + r * math.cos(a), y + r * .95 * math.sin(a), z))
        for j in range(8):
            for i in range(12):
                f.append((j * 13 + i, j * 13 + i + 1, (j + 1) * 13 + i + 1, (j + 1) * 13 + i))
        o = mesh('dossier', v, f, tissu, True)
        so = o.modifiers.new('s', 'SOLIDIFY')
        so.thickness = .045
        o.modifiers.new('v', 'SUBSURF').render_levels = 2
        tube('pieds', [[(x + sx * .17, y + sy * .16, .64, 1.1), (x + sx * .22, y + sy * .2, 0, .7)] for sx in (-1, 1) for sy in (-1, 1)] + [[(x - .2, y - .185, .25), (x + .2, y - .185, .25)]], .017, noyer)
    # suspensions en vannerie
    paille = wood('vannerie', (.45, .28, .11), (.68, .47, .22), scale=3, rough=.8, axis=0)
    for x in (-.78, .78):
        prof = [(.07, .46), (.15, .42), (.24, .3), (.29, .15), (.3, .0)]
        lines = []
        for k in range(44):
            a = 2 * math.pi * k / 44
            for sg in (1, -1):
                lines.append([(r * math.cos(a + sg * z * 1.2), r * math.sin(a + sg * z * 1.2), z) for r, z in prof])
        o = tube('panier', lines, .0042, paille, res=1)
        o.location = (x, -.05, 1.95)
        for r, z in prof:
            c = tube('cercle', [[(r * math.cos(a), r * math.sin(a), z) for a in np.linspace(0, 6.283, 40)]], .006, paille, res=1)
            c.location = (x, -.05, 1.95)
        tube('fil', [[(x, -.05, 2.4), (x, -.05, H)]], .005, noir)
        lathe('ampoule', [(0, 0), (.04, .02), (.05, .07), (.02, .13), (0, .13)], glow('amp', (1., .68, .36), 28), (x, -.05, 2.14))
    # évier, robinet, objets
    arr('evier', [(2.72, .55, .62, 2.86, 1.35, .9)], plain('ceram', (.85, .85, .83), .12, var=.01), .02)
    tube('robinet', [[(3.22, .95, .93), (3.22, .95, 1.25), (3.18, .95, 1.34), (3.08, .95, 1.36), (2.99, .95, 1.31), (2.97, .95, 1.22)]], .013, laiton)
    lathe('coupe', [(0, .0), (.07, 0), (.08, .02), (.19, .09), (.2, .1), (.18, .09), (.05, .03), (0, .03)], plain('gres', (.16, .1, .06), .4), (.12, .05, .96))
    mg = plain('mangue', (.85, .4, .05), .35, var=.35)
    for i, (a, r, z) in enumerate(((0, .08, .08), (2.1, .08, .08), (4.2, .08, .08), (1, .02, .15))):
        lathe('mangue', [(0, -.055), (.03, -.045), (.045, 0), (.03, .05), (0, .06)], mg, (.12 + r * math.cos(a), .05 + r * math.sin(a), .96 + z), 20).rotation_euler = (1.3, 0, a)
    lathe('pot1', [(0, 0), (.055, 0), (.06, .1), (.05, .14), (.045, .14), (.04, .02)], plain('p1', (.45, .2, .1), .7), (-1.05, 2.95, .93))
    tube('cuill', [[(-1.05 + .01 * i, 2.95, 1.0), (-1.12 + .035 * i, 2.93, 1.24)] for i in range(5)], .007, noyer)
    arr('planche', [(-1.75, 3.1, .94, -1.4, 3.13, 1.32)], noyer, .015)
    v1 = leaves('bouquet', [(2.35, 2.95, 1.35)], 240, .11, .05, leaf_mat('olv', (.05, .1, .03), (.16, .22, .08)), np.random.default_rng(2))
    lathe('vase', [(0, 0), (.06, 0), (.085, .08), (.05, .2), (.035, .24), (.03, .24)], plain('vz', (.7, .66, .58), .5), (2.35, 2.95, .93))
    area((3.32, .45, 1.8), (0, .3, .8), 1.4, 130, (1, .93, .84), 2.6)
    area((-.2, -4.8, 2.6), (0, 1, 1.2), 4, 95, (1, .95, .88), 2)
    area((0, .6, 2.95), (0, .6, 0), 3.4, 45, (1, .9, .78), 2.2)
    area((-1.7, 3.02, 1.49), (-1.7, 3, 0), 1.5, 5, (1, .75, .45), .05)
    area((1.9, 3.02, 1.49), (1.9, 3, 0), 1.6, 5, (1, .75, .45), .05)
    camera((-.25, -4.75, 1.62), (.05, 1, 1.36), fov=70)
    if por:
        camera((-.35, -5.2, 1.6), (.12, 1, 1.42), fov=47)
    s.view_settings.exposure = .2
    fac = {'blanc': plain('f1', (.72, .67, .58), .4, var=.02), 'vert': plain('f2', (.035, .1, .062), .4, var=.04),
           'nuit': plain('f3', (.025, .05, .11), .4, var=.04), 'bois': wood('f4', (.28, .14, .055), (.5, .3, .14), scale=1.4, axis=2)}
    pla = {'marbre': marble('m1', (.82, .8, .77), (.38, .36, .35)), 'granit': marble('m2', (.022, .022, .025), (.3, .28, .25), 2.2)}
    for f, fm in fac.items():
        for q, qm in pla.items():
            swap(F, fm)
            swap(PL, qm)
            rendre('cuisine-%s-%s' % (f, q))

# =============================================================== SALLE DE BAIN
if piece == 'bain':
    t = dehors()
    for x, y in ((-3, 9), (0.8, 11), (4, 9.5)):
        instance(t, (x, y, -.4), x, 1.05)
    X0, X1, Y1, H = -2.5, 2.7, 3.4, 2.95
    mur = plain('enduit', (.8, .77, .72), .8, var=.02)
    solm = tiles('dallage', (.72, .69, .64), (.68, .65, .6), (.5, .48, .45), .8, .8, .18, 0, .003, bump=.2).m
    S1 = [boxes('sol', [(X0 - .2, -4.5, -.1, X1 + .2, Y1 + .2, 0)], solm)]
    boxes('plafond', [(X0 - .2, -4.5, H, X1 + .2, Y1 + .2, H + .1)], plafond)
    M1 = [boxes('mg', [(X0 - .2, -4.5, 0, X0, Y1, H)], mur)]
    boxes('md', [(X1, -4.5, 0, X1 + .2, Y1, H)], mur)
    ops = [(-1.95, -1.3, .95, 2.35), (-.55, .75, .75, 2.5)]
    mur_perce_y(Y1, X0, X1, H, ops, mur)
    fenetre_y(Y1 + .08, *ops[0], 2)
    fenetre_y(Y1 + .08, *ops[1], 2)
    # douche à droite
    zel = {}
    D1 = [boxes('douche', [(1.3, Y1 - .02, 0, X1, Y1, H), (X1 - .02, .7, 0, X1, Y1, H)], mur)]
    boxes('bac', [(1.3, .7, 0, X1, Y1, .02)], tiles('gal', (.6, .56, .5), (.5, .46, .4), (.35, .33, .3), .06, .06, .4, .5, .006).m)
    boxes('paroi', [(1.28, .7, .02, 1.295, 2.9, 2.2)], verre)
    boxes('paroi2', [(1.28, .7, .02, 1.9, .712, 2.2)], verre)
    arr('cadre', [(1.275, .69, .02, 1.3, .715, 2.2), (1.275, .69, 2.19, 1.3, Y1, 2.215), (1.275, .69, 2.19, 1.9, .715, 2.215)], laiton, .002)
    tube('colonne', [[(2.0, Y1 - .05, 1.0), (2.0, Y1 - .05, 2.35), (2.0, Y1 - .09, 2.42), (2.0, Y1 - .5, 2.42), (2, Y1 - .5, 2.36)]], .012, laiton)
    lathe('pomme', [(0, .03), (.14, .02), (.14, 0), (0, 0)], laiton, (2.0, Y1 - .5, 2.33))
    arr('banc', [(2.25, 1.0, 0, X1, 2.6, .45)], plain('pierre', (.62, .58, .52), .4), .01)
    # baignoire
    ceram = plain('ceram', (.87, .86, .84), .1, var=.01)
    prof = [(0, 0), (.62, 0), (.68, .05), (.74, .3), (.83, .6), (.85, .62), (.83, .62), (.79, .6), (.7, .3), (.6, .16), (0, .14)]
    lathe('baignoire', prof, ceram, (.12, 2.35, 0), 72, 1.0, .5)
    tube('mitigeur', [[(.12, 2.98, 0), (.12, 2.98, .95), (.12, 2.95, 1.02), (.12, 2.82, 1.04), (.12, 2.72, 1.0)]], .014, laiton)
    # meuble double vasque à gauche
    F, tmp = [], plain('tmp', (.7,) * 3)
    F.append(arr('caisson', [(X0, -.95, .12, X0 + .56, 1.75, .84)], tmp, .004))
    for a, b, n in ((-.95, .05, 2), (.75, 1.75, 2)):
        F.append(pose(*facade(0, a, b, .14, .83, n=n), 'x', X0 + .56, 1, tmp, laiton)[0])
    for z0, z1 in ((.14, .37), (.37, .6), (.6, .83)):
        F.append(pose(*facade(0, .05, .75, z0, z1, tir=True), 'x', X0 + .56, 1, tmp, laiton)[0])
    arr('pl', [(X0, -.9, 0, X0 + .5, 1.7, .12)], noir, 0)
    PL = [arr('plan', [(X0, -.99, .84, X0 + .6, 1.79, .88), (X0, -.99, .88, X0 + .02, 1.79, .98)], tmp, .004)]
    miroir = Mat('miroir').set(color=(.9, .9, .9), rough=.01, metal=1.0).m
    for y in (-.4, 1.2):
        lathe('vasque', [(0, .0), (.12, 0), (.2, .1), (.21, .11), (.195, .11), (.11, .02), (0, .015)], ceram, (X0 + .32, y, .88), 48, 1, 1.15)
        tube('rob', [[(X0 + .07, y, .88), (X0 + .07, y, 1.1), (X0 + .1, y, 1.15), (X0 + .2, y, 1.15), (X0 + .22, y, 1.11)]], .011, laiton)
        # miroir arqué
        w, zb, zt = .33, 1.12, 1.85
        arc = [(y - w, zb), (y + w, zb)] + [(y + w * math.cos(a), zt + w * math.sin(a)) for a in np.linspace(0, math.pi, 28)]
        mesh('miroir', [(X0 + .025, a, b) for a, b in arc], [tuple(range(len(arc)))], miroir)
        tube('cadre', [[(X0 + .025, a, b) for a, b in arc]], .012, laiton, True)
    for y in (-.98, .4, 1.72):
        tube('appl', [[(X0, y, 1.62), (X0 + .09, y, 1.62), (X0 + .09, y, 1.68)]], .009, laiton)
        lathe('globe', [(0, 0), (.035, .01), (.05, .06), (.045, .15), (0, .16)], glow('g', (1., .74, .46), 6), (X0 + .09, y, 1.68), 24)
    # suspension vannerie, tabouret, plante, serviettes
    paille = wood('vannerie', (.45, .28, .11), (.68, .47, .22), scale=3, rough=.8)
    lines = []
    for k in range(48):
        a = 2 * math.pi * k / 48
        for sg in (1, -1):
            lines.append([(r * math.cos(a + sg * z * 2), r * math.sin(a + sg * z * 2), z) for r, z in ((.06, .24), (.2, .2), (.31, .1), (.36, 0))])
    tube('susp', lines, .004, paille, res=1).location = (.12, 1.6, 2.35)
    tube('fil', [[(.12, 1.6, 2.58), (.12, 1.6, H)]], .005, noir)
    lathe('amp', [(0, 0), (.05, .04), (.02, .12), (0, .12)], glow('g2', (1., .7, .4), 14), (.12, 1.6, 2.4))
    noyer = wood('noyer', (.12, .055, .025), (.24, .12, .055), axis=0)
    lathe('tab', [(0, .42), (.2, .42), (.21, .4), (.13, .3), (.1, .2), (.14, .06), (.2, 0), (0, 0)], noyer, (1.0, 1.55, 0))
    arr('serv', [(.88, 1.45, .42, 1.12, 1.65, .47), (.89, 1.46, .47, 1.11, 1.64, .52)], plain('eponge', (.75, .7, .62), 1, bump=.5), .02)
    lathe('pot', [(0, 0), (.13, 0), (.19, .36), (.17, .36), (0, .33)], plain('terre', (.5, .23, .12), .8), (-1.6, 2.95, 0))
    leaves('ficus', [(-1.6, 2.95, .8), (-1.55, 2.95, 1.15), (-1.7, 2.9, 1.0)], 130, .16, .1, leaf_mat('fi', (.03, .09, .02), (.08, .2, .04)), np.random.default_rng(3))
    tube('tige', [[(-1.6, 2.95, .3), (-1.62, 2.95, 1.2)], [(-1.6, 2.95, .3), (-1.7, 2.9, 1.0)]], .012, noyer)
    area((.1, 3.3, 1.7), (0, 0, .8), 1.3, 95, (1, .95, .88), 1.6)
    area((.3, -4, 2.6), (0, 1.5, 1), 3.5, 80, (1, .96, .9), 2)
    area((0, .8, 2.92), (0, .8, 0), 3, 34, (1, .92, .82), 2)
    camera((.75, -3.35, 1.55), (-.12, 1.5, 1.2), fov=70)
    if por:
        camera((.85, -4.2, 1.6), (-.42, 1.5, 1.25), fov=46)
    s.view_settings.exposure = .2
    mb, mn = marble('m1', (.82, .8, .77), (.4, .38, .37)), marble('m2', (.022, .022, .025), (.3, .28, .25), 2.2)
    z1 = tiles('z1', (.03, .16, .1), (.05, .24, .15), (.2, .24, .2), .1, .1, .12, 0, .003, 'xz', .6).m
    z2 = tiles('z2', (.06, .06, .065), (.085, .085, .09), (.03, .03, .03), .6, .3, .3, .5, .003, 'xz', .3).m
    z3 = tiles('z3', (.6, .5, .38), (.5, .39, .28), (.4, .33, .25), .1, .1, .15, 0, .003, 'xz', .6).m
    sn = tiles('sn', (.09, .09, .095), (.075, .075, .08), (.04, .04, .04), .8, .8, .22, 0, .003, bump=.2).m
    V = {'blanc': (plain('b1', (.72, .68, .6), .4, var=.02), mb, mur, solm), 'nuit': (plain('b2', (.022, .05, .13), .4, var=.04), mb, mur, solm),
         'zellige': (wood('b3', (.26, .13, .05), (.46, .27, .12), scale=1.4, axis=2), mb, z1, solm), 'noir': (plain('b4', (.02, .02, .022), .45), mn, z3, sn)}
    for nom, (f, p, d, so) in V.items():
        swap(F, f)
        swap(PL, p)
        swap(D1, d)
        swap(S1, so)
        rendre('bain-' + nom)

# =============================================================== COUR
if piece == 'cour':
    from villa import *
    v = Villa()
    v.etat(1)
    M = v.M
    rng = np.random.default_rng(5)
    hide(v.cloture + [v.pave] + v.jar_arbres[3])
    murs = [(-6.6, 1.5, 0, -6.4, 30, 2.3), (17.4, 1.5, 0, 17.6, 30, 2.3), (-6.6, 1.5, 0, -4.4, 1.7, 2.3), (15.4, 1.5, 0, 17.6, 1.7, 2.3)]
    boxes('murs', murs, M['creme'])
    boxes('couv', [(-6.66, 1.5, 2.3, -6.34, 30, 2.37), (17.34, 1.5, 2.3, 17.66, 30, 2.37)], M['taupe'])
    dal = tiles('terrasse', (.5, .42, .33), (.44, .36, .28), (.25, .2, .16), .6, .6, .6, 0, .006, bump=.4).m
    boxes('terrasse', [(-6.4, 1.7, 0, 0, 13, .05), (11, 1.7, 0, 17.4, 13, .05), (-6.4, 13, 0, 17.4, 16.2, .07)], dal)
    gz = Mat('gazon')
    gz.set(color=gz.ramp(gz.noise(1.2), [(.3, (.05, .115, .02)), (.7, (.1, .18, .035))]), rough=.95)
    boxes('gazon', [(-6.4, 16.2, 0, 17.4, 34, .05)], gz.m)

    def herbe(zones, n):
        P = []
        while len(P) < n:
            x, y = rng.uniform(-6.4, 17.4), rng.uniform(16.2, 27)
            if not any(a < x < c and b < y < d for a, b, c, d in zones):
                P.append((x, y, .05))
        P = np.array(P)
        a = rng.uniform(0, 6.283, n)
        L = rng.uniform(.035, .085, n)
        w = np.stack([np.cos(a), np.sin(a), 0 * a], 1) * .006
        tip = P + np.stack([rng.normal(0, .025, n), rng.normal(0, .025, n), L], 1)
        V = np.concatenate([P - w, P + w, tip], 1).reshape(-1, 3)
        me = D.meshes.new('brins')
        me.vertices.add(3 * n)
        me.vertices.foreach_set('co', V.ravel())
        me.loops.add(3 * n)
        me.loops.foreach_set('vertex_index', np.arange(3 * n))
        me.polygons.add(n)
        me.polygons.foreach_set('loop_start', np.arange(0, 3 * n, 3))
        me.materials.append(M['herbe'])
        me.update()
        me.validate()
        return link(D.objects.new('brins', me))

    def massif(y0, y1, x, r=.6):
        for y in np.arange(y0, y1, .8):
            m = M['f_bougain'] if rng.random() < .3 else (M['f_vif'] if rng.random() < .6 else M['f_neem'])
            leaves('m', [(x + rng.uniform(-.1, .1), y, .4)], 420, .28, .075, m, rng, .8)
    massif(13.5, 26, -5.9)
    massif(13.5, 26, 16.9)
    for k, x, y, r, sc in (('palme', -5.4, 14.6, 0, .95), ('palme', 16.2, 17.5, 2, 1.05), ('neem', -9.5, 9, 1, 1.4), ('neem', 20.5, 8, 3, 1.4), ('neem', 6, -11, 2, 1.5), ('palme', 1, -9.5, 1, 1.4), ('acacia', 13, -13, 1, 1.6)):
        instance(v.modeles[k][int(x) % len(v.modeles[k])], (x, y, 0), r, sc)
    noyer = wood('teck', (.2, .1, .045), (.38, .21, .1), axis=0)
    coton = plain('coton', (.74, .69, .6), .95, bump=.2)

    def salon(x, y):
        o = [lathe('table', [(0, .36), (.5, .36), (.5, .32), (.09, .3), (.08, .03), (.28, 0), (0, 0)], noyer, (x, y, .07))]
        for a in (20, 110, 200, 290):
            a = math.radians(a)
            c = arr('faut', [(-.36, -.36, .22, .36, .36, .3), (-.36, .28, .3, .36, .36, .82), (-.4, -.36, 0, -.34, .36, .58), (.34, -.36, 0, .4, .36, .58)], noyer, .015)
            q = arr('couss', [(-.33, -.34, .3, .33, .27, .42), (-.33, .16, .42, .33, .28, .8)], coton, .04)
            for i in (c, q):
                i.location = (x + 1.15 * math.cos(a), y + 1.15 * math.sin(a), .07)
                i.rotation_euler[2] = a - math.pi / 2
            o += [c, q]
        return o
    salon(1.2, 14.7)
    # --- piscine
    G1, G2, G3 = [], [], []
    px0, py0, px1, py1 = 1.8, 17.8, 11.4, 21.6
    marg = tiles('margelle', (.66, .59, .48), (.6, .53, .43), (.4, .35, .28), .5, .5, .5, 0, .005, bump=.3).m
    m = .75
    G1.append(boxes('margelle', [(px0 - m, py0 - m, 0, px1 + m, py0, .12), (px0 - m, py1, 0, px1 + m, py1 + m, .12), (px0 - m, py0, 0, px0, py1, .12), (px1, py0, 0, px1 + m, py1, .12)], marg))
    mos = tiles('mosaique', (.12, .5, .52), (.2, .62, .62), (.45, .7, .68), .12, .12, .3, 0, .004).m
    G1.append(boxes('fond', [(px0, py0, .051, px1, py1, .06)], mos))
    eau = Mat('eau').set(color=(.02, .28, .3), rough=.02, spec=.9)
    eau.p.inputs['Alpha'].default_value = .55
    eau.bump(eau.noise(2.6, 3), .16, .1)
    G1.append(boxes('eau', [(px0, py0, .062, px1, py1, .085)], eau.m))
    for x in (4.2, 6.0):
        a = arr('transat', [(-.34, -1, .24, .34, .35, .3)], noyer, .01)
        b = arr('matelas', [(-.32, -.98, .3, .32, .35, .4)], coton, .035)
        c = arr('dos', [(-.32, 0, 0, .32, .75, .1)], coton, .035)
        c.rotation_euler, c.location = (.75, 0, 0), (x, 16.75, .42)
        d = tube('pieds', [[(x + i, 16.45 + j, 0), (x + i, 16.45 + j, .27)] for i in (-.3, .3) for j in (-.8, .3)], .025, noyer)
        a.location = b.location = (x, 16.45, .07)
        G1 += [a, b, c, d]
    # --- paillote
    cx, cy = 6.6, 20.0
    chaume = wood('chaume', (.3, .19, .075), (.56, .4, .18), scale=2.4, rough=.95, axis=2)
    G2.append(lathe('socle', [(0, .16), (3.1, .16), (3.1, 0), (0, 0)], dal, (cx, cy, .04), 64))
    G2.append(lathe('toit', [(.05, 4.5), (.35, 4.25), (1.5, 3.35), (3.35, 2.25), (3.42, 2.12), (3.3, 2.15), (1.4, 3.2), (0, 4.2)], chaume, (cx, cy, 0), 96))
    br = []
    for _ in range(5200):
        a, t_ = rng.uniform(0, 6.283), rng.random() ** .55
        r0 = .2 + 3.2 * t_
        z = 4.42 - 2.22 * (t_ ** .93) + .03
        br.append([(cx + r0 * math.cos(a), cy + r0 * math.sin(a), z), (cx + (r0 + .3) * math.cos(a + .02), cy + (r0 + .3) * math.sin(a + .02), z - .24 + rng.uniform(-.03, .05))])
    G2.append(tube('brins', br, .009, chaume, res=0))
    G2.append(tube('poteaux', [[(cx + 2.7 * math.cos(a), cy + 2.7 * math.sin(a), .1), (cx + 2.7 * math.cos(a), cy + 2.7 * math.sin(a), 2.62)] for a in np.linspace(.4, 6.683, 9)[:-1]], .075, M['boisz']))
    G2 += salon(cx, cy)
    l = D.lights.new('p', 'POINT')
    l.energy, l.color, l.shadow_soft_size = 130, (1, .62, .3), .15
    o = link(D.objects.new('p', l))
    o.location = (cx, cy, 2.6)
    G2.append(o)
    # --- jardin planté
    ter = plain('terreau2', (.1, .05, .028), .98, bump=.6, scale=6)
    pas = []
    for i in range(10):
        pas.append((6.3 + .35 * math.sin(i * .7), 16.5 + i * .85, .05, 7.3 + .35 * math.sin(i * .7), 17.1 + i * .85, .09))
    G3.append(arr('pas', pas, marg, .015))
    for x0 in (-3.6, .6, 9.2, 13.0):
        for y0 in (17.8, 21.2):
            G3.append(arr('bac', [(x0, y0, .03, x0 + 2.9, y0 + .1, .38), (x0, y0 + 1.5, .03, x0 + 2.9, y0 + 1.6, .38), (x0, y0, .03, x0 + .1, y0 + 1.6, .38), (x0 + 2.8, y0, .03, x0 + 2.9, y0 + 1.6, .38)], M['bois'], .008))
            G3.append(boxes('t', [(x0 + .1, y0 + .1, .03, x0 + 2.8, y0 + 1.5, .32)], ter))
            mt = [M['f_vif'], M['f_neem'], M['f_bougain'], M['f_vif']][rng.integers(4)]
            for i in range(5):
                for j in range(3):
                    G3.append(leaves('leg', [(x0 + .4 + i * .52, y0 + .35 + j * .45, .5)], 90, .1, .075, mt, rng, .9))
    for x, y in ((-2.2, 20.3), (10.6, 20.4), (3.2, 24.2), (14.6, 24)):
        G3 += instance(v.modeles['neem'][int(abs(x)) % 3], (x, y, 0), x, .62)
    zones = {'piscine': [(px0 - m, py0 - m, px1 + m, py1 + m)], 'paillote': [], 'jardin': []}
    camera((9.4, 28.6, 4.5), (5.2, 11.5, .9), fov=64)
    if por:
        camera((8.6, 30.5, 5.6), (5.6, 13, .6), fov=40)
    ciel(math.radians(24), math.radians(68), strength=.1, sun=4.3)
    brins = None
    for nom, g in (('piscine', G1), ('paillote', G2), ('jardin', G3)):
        if only and 'cour-' + nom not in only:
            continue
        for q in (G1, G2, G3):
            hide(q, q is not g)
        if brins:
            hide(brins)
        brins = herbe(zones[nom], 420000)
        rendre('cour-' + nom)
