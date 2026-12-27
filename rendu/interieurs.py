"""Pièces configurables. python interieurs.py <dossier> <cuisine|bain|cour> <spp> <largeur> [variantes,…|-] [portrait]"""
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
