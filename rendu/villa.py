"""Villa SIS n° 003 : terrain, maison, étapes du chantier. etat(p) règle la scène pour p dans [0,1]."""
import math, random
import numpy as np
from commun import *

CX, CY = 5.5, 5.2
HL, HR, YF = 3.9, 4.9, -.6            # hauteurs des deux volumes, nu avant du volume droit
TH = .2
# ouvertures : (mur, s0, s1, z0, z1)
WALLS = {                              # (x0,y0,x1,y1,hauteur,[(s0,s1,z0,z1)])
    'av_g': (0, 0, 6.2, 0, HL, [(1.0, 3.2, 1.25, 2.75), (4.15, 5.15, .45, 2.75)]),
    'av_d': (6.2, YF, 11, YF, HR, [(1.0, 3.6, 1.15, 2.75)]),
    'ret': (6.2, YF, 6.2, 13, HR, [(2.1, 3.0, .45, 2.6), (8.6, 9.5, .45, 2.6)]),   # refend
    'g': (0, 0, 0, 13, HL, [(2.2, 3.2, 1.25, 2.75), (6, 6.5, 2.1, 2.7), (9, 10.2, 1.25, 2.75)]),
    'd': (11, YF, 11, 13, HR, [(2.6, 3.8, 1.25, 2.75), (8.5, 9.1, 2.1, 2.7), (10.6, 11.8, 1.25, 2.75)]),
    'ar_g': (0, 13, 6.2, 13, HL, [(.9, 2.1, 1.25, 2.75), (3.0, 5.6, .45, 2.75)]),
    'ar_d': (6.2, 13, 11, 13, HR, [(1.7, 3.3, 1.25, 2.75)]),
}
CLOIS = {
    'c2': (0, 5.6, 6.2, 5.6, 3.2, [(4, 5, .45, 2.6)]),
    'c3': (6.2, 4.6, 11, 4.6, 3.2, []),
    'c4': (6.2, 8.8, 11, 8.8, 3.2, []),
    'c5': (0, 9, 3, 9, 3.2, []),
}
Z0 = .45                               # niveau du sol fini


def rects(w, t, z0=None, z1=None):
    """Découpe un mur en pavés autour des ouvertures."""
    x0, y0, x1, y1, H, ops = w
    L = abs(x1 - x0) + abs(y1 - y0)
    zs = sorted({Z0, H, *[o[2] for o in ops], *[o[3] for o in ops]}) if z0 is None else [z0, z1]
    out = []
    for a, b in zip(zs, zs[1:]):
        m = (a + b) / 2
        cur = -t / 2
        for s0, s1, o0, o1 in sorted(ops):
            if o0 < m < o1:
                out.append((cur, s0, a, b))
                cur = s1
        out.append((cur, L + t / 2, a, b))
    res = []
    for s0, s1, a, b in out:
        if x0 != x1:
            res.append((x0 + s0, y0 - t / 2, a, x0 + s1, y0 + t / 2, b))
        else:
            res.append((x0 - t / 2, y0 + s0, a, x0 + t / 2, y0 + s1, b))
    return res


def S(a, b, p):
    t = max(0, min(1, (p - a) / (b - a)))
    return t * t * (3 - 2 * t)


def lin(a, b, p):
    return max(0, min(1, (p - a) / (b - a)))


class Villa:
    def __init__(self, decor=True):
        self.mats()
        self.sol()
        self.maison()
        self.chantier()
        self.jardin()
        if decor:
            self.decor()

    # ---------------------------------------------------------------- matériaux
    def mats(self):
        M = self.M = {}
        b = Mat('parpaing')
        br = b.n('TexBrick')
        br.offset = .5
        for k, x in {'Scale': 1, 'Mortar Size': .009, 'Brick Width': .4, 'Row Height': .2, 'Mortar Smooth': .2}.items():
            br.inputs[k].default_value = x
        br.inputs['Color1'].default_value = (.33, .31, .28, 1)
        br.inputs['Color2'].default_value = (.24, .225, .2, 1)
        br.inputs['Mortar'].default_value = (.13, .12, .11, 1)
        b.l(uvw(b, 'xz'), br.inputs['Vector'])
        n = b.noise(5)
        b.set(color=b.mix(b.math('MULTIPLY', n, .5), br.outputs[0], (.36, .27, .2)), rough=.95)
        b.bump(b.math('ADD', b.math('MULTIPLY', b.math('SUBTRACT', 1, br.outputs[1]), 1.0), b.math('MULTIPLY', b.noise(70, 3), .35)), .8, .012)
        M['parp'] = b.m
        M['beton'] = plain('beton', (.36, .345, .32), .85, var=.22, bump=.4, scale=2.4)
        # enduit : monte en z (ENDUIT) puis peinture balayée (PEINT)
        for nm, col in (('creme', (.66, .565, .42)), ('taupe', (.205, .15, .115))):
            e = Mat(nm)
            z = e.axis(2)
            nz = e.math('MULTIPLY', e.math('SUBTRACT', e.noise(1.6), .5), 1.1)
            keep = e.math('LESS_THAN', e.math('ADD', z, nz), e.value('ENDUIT', 9))
            raw = e.ramp(e.noise(1.1, 8), [(.25, (.27, .25, .225)), (.75, (.4, .375, .335))])
            sw = e.math('ADD', e.axis(0), e.math('MULTIPLY', e.axis(1), .8))
            lim = e.math('ADD', sw, e.math('MULTIPLY', e.noise(2.2), 1.2))
            k = e.math('LESS_THAN', lim, e.value('PEINT', 40))
            pc = e.ramp(e.noise(.5), [(.3, tuple(c * .93 for c in col)), (.7, col)])
            e.set(color=e.mix(k, raw, pc), rough=.8)
            e.bump(e.noise(90, 3), .12, .006)
            e.clip(keep)
            M[nm] = e.m
        M['noir'] = plain('alu', (.018, .018, .02), .35, .6, var=.05)
        M['verre'] = glass()
        M['blanc'] = plain('blanc', (.78, .77, .74), .5, var=.03)
        M['porte'] = wood('porte', (.13, .05, .02), (.26, .11, .045), axis=2)
        M['granit'] = plain('granit', (.17, .175, .185), .3, var=.35, scale=70)
        M['marine'] = plain('marine', (.025, .05, .085), .4, var=.05)
        t = Mat('tole')
        w = t.n('TexWave')
        w.inputs['Scale'].default_value = 2.1
        t.l(t.pos(), w.inputs['Vector'])
        t.set(color=t.ramp(t.noise(1.5), [(.3, (.26, .035, .022)), (.7, (.38, .055, .035))]), rough=.42, metal=.25)
        t.bump(w.outputs[1], .9, .04)
        M['tole'] = t.m
        M['bois'] = wood('coffrage', (.36, .2, .085), (.62, .4, .19), axis=1, rough=.75)
        M['boisz'] = wood('perche', (.3, .19, .1), (.5, .35, .2), axis=2, rough=.85)
        M['acier'] = plain('acier', (.2, .085, .045), .7, .5)
        led = Mat('led')
        led.set(color=(.8, .5, .25), ecolor=(1., .5, .16), emit=led.value('LED', 0))
        M['led'] = led.m
        itr = Mat('interieur')
        itr.set(color=(.6, .52, .42), ecolor=(1., .62, .3), emit=itr.value('INT', 0))
        M['int'] = itr.m
        M['holo'] = glow('holo', (.25, 1., .72), 5)
        M['craie'] = plain('chaux', (.8, .78, .72), .9)
        M['corde'] = glow('cordeau', (.9, .12, .04), .5)
        M['ecorce'] = plain('ecorce', (.13, .085, .055), .95, var=.4, bump=.6, scale=9)
        M['stipe'] = plain('stipe', (.2, .145, .1), .95, var=.4, bump=.6, scale=9)
        M['f_neem'] = leaf_mat('f_neem', (.035, .085, .015), (.09, .17, .03))
        M['f_acacia'] = leaf_mat('f_acacia', (.07, .1, .025), (.16, .19, .055))
        M['f_palme'] = leaf_mat('f_palme', (.03, .08, .018), (.085, .16, .035))
        M['f_vif'] = leaf_mat('f_vif', (.03, .11, .015), (.1, .25, .03))
        M['f_bougain'] = leaf_mat('f_bougain', (.45, .015, .12), (.7, .04, .25))
        M['herbe'] = leaf_mat('herbe', (.045, .12, .015), (.12, .23, .035))
        M['pot'] = plain('pot', (.68, .64, .58), .5, var=.05)
        pv = tiles('pave', (.44, .31, .235), (.35, .24, .185), (.13, .095, .075), .24, .12, .75, .5, .008)
        r = pv.math('ADD', pv.axis(1), pv.math('MULTIPLY', pv.noise(1.5), 1.6))
        pv.clip(pv.math('LESS_THAN', r, pv.value('PAVE', -99)))
        M['pave'] = pv.m
        M['sable'] = plain('sable', (.6, .42, .25), .98, var=.15, bump=.5, scale=4)

    def val(self, m, name, v):
        self.M[m].node_tree.nodes[name].outputs[0].default_value = v

    # ---------------------------------------------------------------- terrain
    def sol(self):
        m = Mat('laterite')
        n1, n2 = m.noise(.16, 9, .62), m.noise(2.6, 9, .7)
        c1 = m.ramp(n1, [(.3, (.36, .165, .075)), (.5, (.47, .25, .125)), (.72, (.58, .37, .21))])
        c = m.mix(m.math('MULTIPLY', n2, .55), c1, (.27, .13, .065))
        m.set(color=c, rough=.97)
        m.bump(m.math('ADD', m.math('MULTIPLY', n2, 1.0), m.math('MULTIPLY', m.noise(18, 6), .35)), .8, .09)
        N = 150
        rng = np.random.default_rng(4)
        g = np.linspace(-1, 1, N)
        g = np.sign(g) * (np.abs(g) ** 2.6) * 700
        v = []
        for y in g:
            for x in g:
                r = max(0, math.hypot(x, y) - 24)
                und = .05 * math.sin(x * .9 + 1) * math.cos(y * .7) if r <= 0 else 0
                v.append((x + CX, y + CY, und * .5 - .02 + min(1.3, r * .012) * math.sin(x * .031) * math.cos(y * .027 + 1)))
        f = [(j * N + i, j * N + i + 1, (j + 1) * N + i + 1, (j + 1) * N + i) for j in range(N - 1) for i in range(N - 1)]
        mesh('sol', v, f, m.m, True)
        # cailloux
        cv, cf = [], []
        for _ in range(1500):
            a, r = rng.uniform(0, 6.283), rng.uniform(8, 32)
            x, y, s = CX + r * math.cos(a), CY + r * math.sin(a), rng.uniform(.012, .05)
            i = len(cv)
            for k in range(6):
                d = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, .7), (0, 0, -.7)][k]
                cv.append(tuple(np.array((x, y, .01)) + np.array(d) * s * rng.uniform(.7, 1.3)))
            cf += [tuple(i + q for q in t) for t in ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4))]
        self.cailloux = mesh('cailloux', cv, cf, plain('caillou', (.4, .25, .15), .95, var=.4, scale=20))

    # ---------------------------------------------------------------- maison
    def maison(self):
        M = self.M
        allw = {**WALLS, **CLOIS}
        # fondations : semelles, soubassement, dalle
        t = .4
        self.semelle = boxes('semelle', [q for w in allw.values() for q in rects((*w[:5], []), .5, -.2, .03)], M['beton'])
        self.soub = [boxes('soub%d' % i, [q for w in allw.values() for q in rects((*w[:5], []), .22, 0 + i * .18, .18 + i * .18)], M['parp']) for i in range(2)]
        self.dalle = boxes('dalle', [(-.1, -.1, .1, 6.2, 13.1, Z0), (6.1, YF - .1, .1, 11.1, 13.1, Z0)], M['beton'])
        # assises de parpaings
        self.assises = []
        z = Z0
        while z < HR - .01:
            it = [q for w in allw.values() if z < w[4] - .05 for q in rects(w, .18, z, min(z + .2, w[4]))]
            self.assises.append((z, boxes('assise', it, M['parp'])))
            z += .2
        # ossature béton : poteaux, linteaux, chaînage
        P = [(0, 0, HL), (0, 5.6, HL), (0, 13, HL), (6.2, YF, HR), (11, YF, HR), (11, 4.6, HR), (11, 8.8, HR), (11, 13, HR), (6.2, 13, HR), (6.2, 5.6, HL), (0, 9, HL)]
        self.poteaux = boxes('poteaux', [(x - .105, y - .105, Z0, x + .105, y + .105, h + .02) for x, y, h in P], M['beton'])
        self.fers = tube('fers', [[(x + a, y + b, h - .1), (x + a, y + b, h + .75)] for x, y, h in P for a in (-.06, .06) for b in (-.06, .06)], .008, M['acier'])
        self.chain = boxes('chainage', [q for w in WALLS.values() for q in rects((*w[:5], []), .215, 2.76, 2.98)] +
                           [q for w in WALLS.values() for q in rects((*w[:5], []), .215, w[4] - .18, w[4] + .02)], M['beton'])
        # porche : dalle, poteau taupe, bandeau
        self.porche_br = boxes('porche_brut', [(-.05, -2.35, 3.0, 6.25, .02, 3.18), (5.4, -2.3, .02, 6.15, -.02, 3.0), (.75, -2.05, .4, .93, -1.87, 3.0), (1.25, -2.05, .4, 1.43, -1.87, 3.0)], M['beton'])
        self.porche_sol_br = boxes('porche_sol_b', [(-.1, -2.3, .0, 3.0, .0, .42), (3.0, -1.2, .0, 5.4, 0, .42)], M['beton'])
        self.etais = tube('etais', [[(x, y, .4), (x, y, 3.0)] for x in (.3, 2.1, 3.3, 4.6) for y in (-2.1, -1.1, -.3)], .035, M['boisz'])
        self.coffrage = boxes('coffrage', [(-.15, -2.45, 2.94, 6.3, .0, 3.0), (-.15, -2.45, 2.94, 6.3, -2.4, 3.22), (-.15, -2.45, 2.94, -.1, 0, 3.22)], M['bois'])
        # charpente + tôle
        pann = [(.1, y, HL - .75, 6.1, y + .08, HL - .6) for y in np.arange(.5, 13, 1.15)] + [(6.3, y, HR - .75, 10.9, y + .08, HR - .6) for y in np.arange(.1, 13, 1.15)]
        self.pannes = [boxes('panne', [q], M['bois']) for q in pann]
        self.chevrons = boxes('chevrons', [(x, .1, HL - .6, x + .06, 12.9, HL - .53) for x in np.arange(.4, 6.1, .92)] + [(x, YF + .1, HR - .6, x + .06, 12.9, HR - .53) for x in np.arange(6.6, 10.9, .92)], M['bois'])
        self.toles = [boxes('tole', [(.1, y, HL - .52, 6.1, y + 1.31, HL - .49), (6.3, y - .5, HR - .52, 10.9, y + .81, HR - .49)], M['tole']) for y in np.arange(.1, 12.4, 1.3)]
        # peau finie
        fin = {k: w for k, w in WALLS.items()}
        self.peau = boxes('peau', [q for w in fin.values() for q in rects(w, .235)] + [q for w in WALLS.values() for q in rects((*w[:5], []), .238, .0, Z0)], M['creme'])
        cap = []
        for w in WALLS.values():
            q = rects((*w[:5], []), .33, w[4], w[4] + .09)
            cap += q
        fr = [(10.55, YF - .42, 0, 11.14, YF - .1, HR + .09), (6.05, YF - .42, HR - .42, 11.14, YF - .1, HR + .09), (6.05, YF - .42, 3.0, 6.4, YF - .1, HR + .09)]
        por = [(-.12, -2.45, 2.98, 6.3, -2.2, 3.72), (-.12, -2.45, 2.98, .12, .0, 3.72), (6.06, -2.45, 2.98, 6.3, -.7, 3.72), (-.1, -2.4, 3.0, 6.25, 0, 3.2), (5.35, -2.42, 0, 6.22, -.0, 3.0)]
        jard = [(3.05, -2.42, 0, 5.4, -2.3, .62), (3.05, -1.5, 0, 5.4, -1.4, .62), (3.0, -2.42, 0, 3.12, -1.4, .62)]
        self.taupe = boxes('taupe', cap + fr + por + jard, M['taupe'], .008)
        self.plaf = boxes('plafond_porche', [(.12, -2.2, 2.97, 5.35, -.1, 2.995)], M['blanc'])
        self.colonnes = [lathe('col', [(.0, .42), (.1, .42), (.1, 2.98), (0, 2.98)], M['blanc'], (x, -1.96, 0)) for x in (.84, 1.34)]
        self.perron = boxes('perron', [(-.12, -2.42, 0, 1.9, .0, Z0), (1.9, -1.75, 0, 3.0, 0, Z0), (3.0, -1.4, 0, 5.36, 0, Z0), (1.9, -2.1, 0, 3.0, -1.75, .3), (1.9, -2.45, 0, 3.0, -2.1, .15)], M['granit'], .01)
        self.led = boxes('led', [(10.5, YF - .3, .1, 10.55, YF - .24, HR - .42), (6.4, YF - .3, HR - .47, 10.55, YF - .24, HR - .42), (.2, -.16, 2.92, 5.3, -.13, 2.96), (.13, -2.15, 2.92, .16, -.15, 2.96), (.2, -2.19, 2.92, 5.3, -2.16, 2.96)], M['led'])
        # plaque 003
        pl = [boxes('plaque', [(5.33, -2.44, 1.72, 6.24, -2.3, 2.12), (6.2, -2.44, 1.72, 6.235, -.9, 2.12)], M['marine'])]
        tx = D.curves.new('num', 'FONT')
        tx.body = '003'
        tx.size = .3
        tx.extrude = .006
        tx.align_x = 'RIGHT'
        tx.materials.append(M['blanc'])
        o = link(D.objects.new('num', tx))
        o.location = (6.18, -2.45, 1.82)
        o.rotation_euler = (math.pi / 2, 0, 0)
        self.plaque = pl + [o]
        # menuiseries
        self.menui = []
        for k, w in WALLS.items():
            if k == 'ret':
                continue
            x0, y0, x1, y1, H, ops = w
            al = x0 != x1
            for (s0, s1, a, b) in ops:
                door = (k, a) == ('av_g', .45)
                inward = 1 if k in ('av_g', 'av_d', 'g') else -1
                fr, gl, cu = [], [], []

                def q(u0, u1, z0, z1, d0, d1):
                    d0, d1 = sorted((d0 * inward, d1 * inward))
                    return (x0 + u0, y0 + d0, z0, x0 + u1, y0 + d1, z1) if al else (x0 + d0, y0 + u0, z0, x0 + d1, y0 + u1, z1)
                e = .055
                fr += [q(s0, s1, a, a + e, -.04, .05), q(s0, s1, b - e, b, -.04, .05), q(s0, s0 + e, a, b, -.04, .05), q(s1 - e, s1, a, b, -.04, .05)]
                nb = max(1, round((s1 - s0) / .8))
                for i in range(1, nb):
                    c = s0 + (s1 - s0) * i / nb
                    fr.append(q(c - e / 2, c + e / 2, a, b, -.04, .05))
                if door:
                    self.menui.append(boxes('porte', [q(s0 + e, s1 - e, a, b - e, -.02, .03)], M['porte']))
                    gl.append(q(s0 + .25, s0 + .38, a + .3, b - .4, -.03, -.015))
                    gl.append(q(s1 - .38, s1 - .25, a + .3, b - .4, -.03, -.015))
                    fr.append(q(s1 - .19, s1 - .15, a + .9, a + 1.3, -.09, -.06))
                else:
                    gl.append(q(s0, s1, a, b, 0, .012))
                    cu.append(q(s0 - .2, s1 + .2, a - .1, b + .1, .35, .36))
                self.menui.append(boxes('chassis', fr, M['noir'], .004))
                self.menui.append(boxes('vitre', gl, M['verre']))
                if cu:
                    self.menui.append(boxes('fond', cu, M['int']))
        # hologramme
        L = []
        for b in [(0, 0, .05, 6.2, 13, HL), (6.2, YF, .05, 11, 13, HR), (-.1, -2.4, 3.0, 6.2, 0, 3.7), (5.4, -2.4, .05, 6.2, 0, 3.0), (-.1, -2.4, .05, 3, 0, .45)]:
            L += edges(b)
        for x in (.84, 1.34):
            L.append([(x, -1.96, .45), (x, -1.96, 3)])
        for w in WALLS.values():
            x0, y0, x1, y1, H, ops = w
            for s0, s1, a, b in ([] if w is WALLS['ret'] else ops):
                P4 = [(x0 + s, y0, z) if x0 != x1 else (x0, y0 + s, z) for s, z in ((s0, a), (s1, a), (s1, b), (s0, b))]
                L += [[P4[i], P4[(i + 1) % 4]] for i in range(4)]
                nb = max(1, round((s1 - s0) / .8))
                for i in range(1, nb):
                    s = s0 + (s1 - s0) * i / nb
                    L.append([(x0 + s, y0, z) if x0 != x1 else (x0, y0 + s, z) for z in (a, b)])
        self.holo = tube('holo', L, .018, M['holo'], res=1)
        g = [[(x, YF - 2, .03), (x, 14, .03)] for x in np.arange(-1, 12.5, 1)] + [[(-1, y, .03), (12, y, .03)] for y in np.arange(YF - 2, 14.1, 1)]
        self.holo_g = tube('grille', g, .006, M['holo'], res=1)
        h = self.M['holo'].node_tree
        tr = h.nodes.new('ShaderNodeBsdfTransparent')
        mx = h.nodes.new('ShaderNodeMixShader')
        mx.name = 'HX'
        h.links.new(tr.outputs[0], mx.inputs[1])
        h.links.new(h.nodes['Principled BSDF'].outputs[0], mx.inputs[2])
        h.links.new(mx.outputs[0], h.nodes['Material Output'].inputs[0])

    # ---------------------------------------------------------------- chantier
    def chantier(self):
        M = self.M
        rng = random.Random(3)
        cor = [(-1.2, -3.4), (12.2, -3.4), (12.2, 14.2), (-1.2, 14.2)]
        ax = [(0, -3.4, 0, 14.2), (6.2, -3.4, 6.2, 14.2), (11, -3.4, 11, 14.2), (-1.2, 0, 12.2, 0), (-1.2, 13, 12.2, 13), (-1.2, 5.6, 12.2, 5.6)]
        pq = cor + [p for a in ax for p in ((a[0], a[1]), (a[2], a[3]))]
        self.piquets = [boxes('piquets', [(x - .025, y - .025, 0, x + .025, y + .025, .75) for x, y in pq], M['boisz']),
                        tube('cordeau', [[(a[0], a[1], .6), (a[2], a[3], .6)] for a in ax], .008, M['corde'])]
        self.chaux = boxes('chaux', [(min(w[0], w[2]) - .05, min(w[1], w[3]) - .05, .0, max(w[0], w[2]) + .05, max(w[1], w[3]) + .05, .035) for w in {**WALLS, **CLOIS}.values()], M['craie'])

        def tas(x, y, r, h, mat):
            v, f, N, K = [], [], 26, 40
            nr = np.random.default_rng(int(x * 10) % 97)
            jit = nr.normal(size=(N, K)) * .035
            for j in range(N):
                t = j / (N - 1)
                for k in range(K):
                    a = 2 * math.pi * k / K
                    rr = r * t * (1 + .12 * math.sin(3 * a + x) + .06 * math.sin(7 * a))
                    v.append((x + rr * math.cos(a), y + rr * math.sin(a), h * (1 - t) ** 1.15 * (1 + jit[j, k]) + jit[j, k] * .3 * (1 - t) - .02))
            for j in range(N - 1):
                for k in range(K):
                    f.append((j * K + k, (j + 1) * K + k, (j + 1) * K + (k + 1) % K, j * K + (k + 1) % K))
            return mesh('tas', v, f, mat, True)
        self.tas = [tas(-4.2, -4.2, 1.7, 1.05, M['sable']), tas(14.6, 1.5, 1.9, 1.15, M['sable']), tas(4, 17.2, 1.8, 1.0, M['sable'])]
        pal = []
        for px, py in ((-3.8, 3), (14.2, 7.5), (8.5, 16.8), (13.6, -3.4)):
            for i in range(5):
                for j in range(3):
                    for k in range(rng.choice((4, 5, 6))):
                        pal.append((px + i * .42 + rng.uniform(-.01, .01), py + j * .24, k * .205, px + i * .42 + .39, py + j * .24 + .19, k * .205 + .195))
        self.palettes = boxes('palettes', pal, M['parp'], .006)
        sacs = [(1.2 + i * .62, -4.7 + .04 * (k % 2), k * .15, 1.8 + i * .62, -4.3 + .04 * (k % 2), k * .15 + .14) for i in range(3) for k in range(5)]
        self.sacs = boxes('sacs', sacs, plain('ciment', (.5, .46, .38), .9), .05)
        # échafaudage en perches
        L = []
        for (ax_, a0, a1, d, H) in (('x', -.3, 11.4, YF - 1.05, 4.6), ('y', -.2, 13.2, -1.05, 4.2), ('y', -.2, 13.2, 12.05, 4.8), ('x', -.3, 11.4, 14.05, 4.2)):
            inn = {YF - 1.05: YF - .3, -1.05: -.3, 12.05: 11.3, 14.05: 13.3}[d]
            if d == YF - 1.05:
                a0 = 6.7
            P = lambda s, dd, z: (s, dd, z) if ax_ == 'x' else (dd, s, z)
            ss = np.arange(a0, a1 + .1, 1.9)
            for s in ss:
                L.append([P(s, d, 0), P(s + .04, d + .03, H + rng.uniform(0, .5))])
                for z in (1.9, 3.5):
                    L.append([P(s, d - .1 * (1 if inn < d else -1) * -1, z), P(s, inn, z)])
            for z in (1.0, 1.9, 3.5):
                L.append([P(a0 - .2, d, z), P(ss[-1] + .3, d, z + .04)])
        self.echaf = [tube('echaf', L, .036, M['boisz'], res=2)]
        self.echaf.append(boxes('planches', [(6.6, YF - 1.05, 1.94, 11.4, YF - .4, 1.98), (-1.05, 0, 1.94, -.4, 13, 1.98), (11.4, 0, 1.94, 12.05, 13, 1.98), (0, 13.4, 1.94, 11.2, 14.05, 1.98)], M['bois']))

    # ---------------------------------------------------------------- jardin
    def jardin(self):
        M = self.M
        rng = np.random.default_rng(8)
        self.pave = boxes('pave', [(-4.4, -7, -.05, 15.4, 19.6, .06)], M['pave'])
        # gazon : bandes latérales et arrière
        self.bordure = boxes('bordure', [(-4.0, -4.2, 0, -2.9, 12, .16), (12.9, 1, 0, 14.9, 12, .16)], M['beton'], .02)
        self.terre = boxes('terre', [(-3.92, -4.12, .02, -2.98, 11.9, .18), (12.98, 1.1, .02, 14.8, 11.9, .18), (3.14, -2.3, .3, 5.35, -1.5, .56)], plain('terreau', (.09, .05, .03), .98))
        cl = 0.0
        self.cloture = [boxes('cloture', [(-4.6, 1.5, 0, -4.4, 19.8, 2.3), (15.4, 1.5, 0, 15.6, 19.8, 2.3), (-4.6, 19.6, 0, 15.6, 19.8, 2.3), (-4.6, -7, 0, -4.4, 1.5, .5), (15.4, -7, 0, 15.6, 1.5, .5)], M['creme']),
                        boxes('couvertine', [(-4.66, 1.44, 2.3, -4.34, 19.86, 2.37), (15.34, 1.44, 2.3, 15.66, 19.86, 2.37), (-4.6, 19.54, 2.3, 15.6, 19.86, 2.37), (-4.66, -7.05, .5, -4.34, 1.5, .56), (15.34, -7.05, .5, 15.66, 1.5, .56)], M['taupe'])]
        self.plantes = []                       # (objets, échelle, rang)

        def touffe(x, y, z, r, h, mat, n=260, big=.13):
            o = leaves('touffe', [(0, 0, h * .55)], n, r * .45, big, mat, rng, h / max(r, .1) * .5)
            o.location = (x, y, z)
            self.plantes.append(o)

        def potee(x, y, h=.95):
            p = lathe('pot', [(0, 0), (.17, 0), (.27, h), (.24, h), (.22, h - .08), (0, h - .08)], M['pot'], (x, y, .05))
            self.plantes.append(p)
            v, f = [], []
            for k in range(15):
                a, L, up = rng.uniform(0, 6.283), rng.uniform(.55, .95), rng.uniform(.5, 1.2)
                d = Vector((math.cos(a), math.sin(a), 0))
                sd = Vector((-math.sin(a), math.cos(a), 0))
                pts = [d * (L * t * .8) + Vector((0, 0, L * (up * t * 1.3 - .75 * t * t))) for t in np.linspace(0, 1, 9)]
                for i in range(9):
                    w = .13 * math.sin(math.pi * min(1, max(.04, (i / 8 - .15) * 1.17)))
                    v += [pts[i] - sd * w, pts[i] + sd * w]
                    if i < 8:
                        j = len(v) - 2
                        f.append((j, j + 1, j + 3, j + 2))
            q = mesh('plante', v, f, M['f_vif'], True)
            q.location = (x, y, h - .02)
            self.plantes.append(q)
        for x, y, h in ((6.75, YF - .75, .95), (7.35, YF - .85, .8), (.35, -.5, .85), (4.0, 13.5, .8), (7.5, 13.5, .8)):
            potee(x, y, h)
            if y > -.55 and y < 0:
                self.plantes[-1].location.z += .4
                self.plantes[-2].location.z += .4
        for x in np.arange(3.35, 5.3, .22):
            touffe(x, -1.9 + rng.uniform(-.15, .15), .5, .3, .38, M['f_vif'], 90, .1)
        for y in np.arange(-3.7, 11.8, .85):
            touffe(-3.45, y, .12, .55, rng.uniform(.5, .8), M['f_vif'] if rng.random() < .7 else M['f_bougain'], 420, .07)
        for y in np.arange(1.6, 11.6, .9):
            touffe(13.9, y, .12, .6, rng.uniform(.5, .9), M['f_neem'] if rng.random() < .75 else M['f_bougain'], 420, .07)
        self.modeles = {'acacia': [tree('acacia', s, M['ecorce'], M['f_acacia']) for s in (1, 5)],
                        'neem': [tree('neem', s, M['ecorce'], M['f_neem']) for s in (2, 9, 12)],
                        'palme': [palm(s, M['stipe'], M['f_palme'], h) for s, h in ((3, 5.2), (6, 6.6))]}
        for g in self.modeles.values():
            for t in g:
                hide(t)
        self.jar_arbres = [instance(self.modeles['palme'][0], (-3.4, 9.5, .1), 1.1, .95), instance(self.modeles['palme'][1], (14, 4.2, .1), 2.4, .95),
                           instance(self.modeles['palme'][0], (14, 10.6, .1), 4, 1.05), instance(self.modeles['neem'][0], (-1.8, 16.8, 0), 2, .85), instance(self.modeles['palme'][1], (13.4, 17.4, 0), .4, .9)]

    # ---------------------------------------------------------------- environnement
    def decor(self):
        rng = np.random.default_rng(21)
        self.env = []
        for i in range(210):
            a = rng.uniform(0, 6.283)
            r = 37 + 105 * rng.random() ** 1.35
            k = 'neem' if rng.random() < .55 else ('acacia' if rng.random() < .75 else 'palme')
            t = self.modeles[k][rng.integers(len(self.modeles[k]))]
            self.env.append(instance(t, (CX + r * math.cos(a), CY + r * math.sin(a), -.1), rng.uniform(0, 6.3), rng.uniform(.75, 1.35)))
        M = [plain('v%d' % i, c, .9, var=.15, scale=.7) for i, c in enumerate(((.5, .33, .2), (.58, .45, .3), (.44, .27, .16), (.62, .54, .42)))]
        noir = self.M['noir']
        for i in range(34):
            a = i / 34 * 6.283 + rng.uniform(-.06, .06)
            r = rng.uniform(52, 98)
            w, d, h = rng.uniform(7, 13), rng.uniform(7, 11), rng.choice((3.3, 3.6, 4, 6.6))
            m = M[rng.integers(4)]
            b = [(-w / 2, -d / 2, 0, w / 2, d / 2, h), (-w / 2 - 4, -d / 2 - 4, 0, w / 2 + 4, -d / 2 - 3.8, 2), (-w / 2 - 4, -d / 2 - 4, 0, -w / 2 - 3.8, d / 2 + 3, 2), (w / 2 + 3.8, -d / 2 - 4, 0, w / 2 + 4, d / 2 + 3, 2)]
            fen = [(x, -d / 2 - .03, z, x + 1.1, -d / 2 + .1, z + 1.2) for x in np.arange(-w / 2 + 1, w / 2 - 1.2, 2.4) for z in ([1.1] if h < 5 else [1.1, 4.3])]
            for o in (boxes('voisin', b, m), boxes('fenv', fen, noir)):
                o.location = (CX + r * math.cos(a), CY + r * math.sin(a), -.1)
                o.rotation_euler[2] = a - math.pi / 2 + rng.uniform(-.2, .2)
        # herbes sèches
        c = []
        for _ in range(420):
            a, r = rng.uniform(0, 6.283), rng.uniform(32, 80)
            c.append((CX + r * math.cos(a), CY + r * math.sin(a), .1))
        leaves('herbes', c, 45, .26, .17, plain('paille', (.42, .32, .13), .9, var=.3), rng, .5)

    # ---------------------------------------------------------------- état du chantier
    def etat(self, p):
        # implantation 0-.09 · fondations -.18 · murs -.31 · ossature -.41 · charpente -.50 · toiture -.58
        # enduits/menuiseries -.70 · peinture -.80 · aménagements -.92 · bienvenue
        h = lin(-.01, .03, p) * (1 - lin(.085, .125, p))
        self.M['holo'].node_tree.nodes['HX'].inputs[0].default_value = h
        hide([self.holo, self.holo_g], h <= 0)
        hide(self.piquets, p > .135)
        hide(self.chaux, p > .13)
        hide(self.semelle, p < .098)
        for i, o in enumerate(self.soub):
            hide(o, p < .115 + i * .015)
        hide(self.dalle, p < .15)
        hide(self.porche_sol_br, p < .165 or p > .78)
        n = len(self.assises)
        for i, (z, o) in enumerate(self.assises):
            hide(o, p < .185 + .125 * (i / n) or p > .72)
        hide(self.poteaux, p < .32 or p > .72)
        hide(self.fers, p < .235 or p > .57)
        hide(self.chain, p < .345 or p > .72)
        hide(self.coffrage, p < .36 or p > .53)
        hide(self.etais, p < .355 or p > .59)
        hide(self.porche_br, p < .38 or p > .72)
        for i, o in enumerate(self.pannes):
            hide(o, p < .415 + .05 * i / len(self.pannes))
        hide(self.chevrons, p < .475)
        for i, o in enumerate(self.toles):
            hide(o, p < .505 + .065 * i / len(self.toles))
        hide([self.peau, self.taupe], p < .585)
        for m in ('creme', 'taupe'):
            self.val(m, 'ENDUIT', -.7 + 7.2 * lin(.585, .665, p))
            self.val(m, 'PEINT', -4 + 30 * lin(.705, .79, p) if p < .795 else 99)
        hide(self.menui, p < .672)
        hide([self.plaf, *self.colonnes], p < .70)
        hide(self.perron, p < .78)
        hide(self.led, p < .76)
        hide(self.plaque, p < .79)
        hide(self.echaf, p < .565 or p > .80)
        hide(self.tas, p < .1 or p > .815)
        hide(self.palettes, p < .15 or p > .60)
        hide(self.sacs, p < .1 or p > .80)
        hide(self.cailloux, p > .86)
        pv = lin(.815, .885, p)
        hide(self.pave, pv <= 0)
        self.val('pave', 'PAVE', 23 - 31 * (1 - pv) if pv < 1 else 99)
        hide(self.cloture, p < .845)
        hide([self.bordure, self.terre], p < .86)
        for i, o in enumerate(self.plantes):
            k = S(.87 + .035 * i / len(self.plantes), .895 + .035 * i / len(self.plantes), p)
            hide(o, k <= .01)
            o.scale = (k, k, k)
        for i, g in enumerate(self.jar_arbres):
            k = S(.865 + .01 * i, .9 + .01 * i, p)
            hide(g, k <= .01)
            for o in g:
                o.scale = (max(k, .01),) * 3
        e = S(.93, 1, p)
        self.val('led', 'LED', 14 * e + 1.2 * lin(.8, .93, p))
        self.val('int', 'INT', .9 * e)


def cam_angle(p):
    """Tour complet (degrés parcourus) entre les fondations et la remise des clés."""
    t = lin(.07, .955, p)
    return 360 * (.88 * t + .12 * t * t * (3 - 2 * t))


def vue(p, portrait=False):
    a = math.radians(247 - cam_angle(p) - 6 * lin(0, .07, p) + 6 * lin(.955, 1, p) - 0)
    haut = 2.7 + 5.3 * S(.12, .42, p) * (1 - S(.6, .8, p)) - .7 * S(.9, 1, p)
    R = 20.5 - 1.6 * S(.8, 1, p) + 1.5 * S(.2, .4, p) * (1 - S(.6, .8, p))
    zc = 2.2 + .15 * S(.3, .5, p)
    if portrait:
        R *= 1.42
        camera((CX + R * math.cos(a), CY + R * math.sin(a), haut * 1.15), (CX, CY, zc - .2), fov=39, shift=(0, .1))
    else:
        camera((CX + R * math.cos(a), CY + R * math.sin(a), haut), (CX, CY, zc), fov=62, shift=(0, .0))
    sol = a + math.radians(-48)
    el = math.radians(34 - 8 * S(.0, .3, p) + 8 * S(.4, .7, p) - 20 * S(.84, 1, p))
    e = S(.86, 1, p)
    ciel(el, sol, strength=.115 - .025 * e, sun=4.3 - 1.1 * e)
