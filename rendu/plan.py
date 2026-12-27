"""Scène 01 : le plan de la villa sur la table. python plan.py <dossier> <paysage|portrait> <spp> <largeur>"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from commun import *
from villa import WALLS, CLOIS, HL, HR, YF

out, fmt, spp, W = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
por = fmt == 'portrait'
s = reset(W, round(W * 16 / 9) if por else round(W * 9 / 16), spp)
s.world.node_tree.nodes['Background'].inputs[0].default_value = (.012, .014, .02, 1)
t = Mat('table')
mp = t.n('Mapping')
mp.inputs['Scale'].default_value = (.35, 7, 1)
t.l(t.pos(), mp.inputs[0])
n = t.noise(1.5, 10, .65, mp.outputs[0])
pl = t.n('TexBrick')
pl.offset = .37
for k, x in {'Scale': 1, 'Mortar Size': .006, 'Brick Width': 9, 'Row Height': .9}.items():
    pl.inputs[k].default_value = x
pl.inputs['Color1'].default_value = (.9, .9, .9, 1)
pl.inputs['Color2'].default_value = (.6, .6, .6, 1)
pl.inputs['Mortar'].default_value = (.03, .03, .03, 1)
t.l(t.pos(), pl.inputs['Vector'])
mu = t.n('Mix', data_type='RGBA', blend_type='MULTIPLY')
mu.inputs[0].default_value = 1
t.l(t.ramp(n, [(.28, (.13, .045, .014)), (.52, (.36, .15, .05)), (.75, (.5, .24, .09))]), mu.inputs[6])
t.l(pl.outputs[0], mu.inputs[7])
t.set(color=mu.outputs[2], rough=t.ramp(n, [(.3, (.5,) * 3), (.7, (.28,) * 3)]))
t.bump(n, .2, .02)
boxes('table', [(-9, -15 if por else -4.1, -.3, 9, 4, 0)], t.m, .04)
boxes('mur', [(-40, 14, -10, 40, 14.2, 20)], plain('mur', (.05, .04, .035), .9))
b = Mat('papier')
g = b.n('TexBrick')
g.offset = 0
for k, x in {'Scale': 1, 'Mortar Size': .004, 'Brick Width': .25, 'Row Height': .25}.items():
    g.inputs[k].default_value = x
g.inputs['Color1'].default_value = g.inputs['Color2'].default_value = (.012, .13, .5, 1)
g.inputs['Mortar'].default_value = (.03, .2, .6, 1)
b.l(b.pos(), g.inputs['Vector'])
b.set(color=b.mix(b.math('MULTIPLY', b.noise(1.2), .5), g.outputs[0], (.01, .08, .34)), rough=.7)
# feuille légèrement ondulée
N = 60
V = [(-4.4 + 8.8 * i / N, -3.05 + 6.1 * j / N, .012 + .05 * max(0, abs(i / N - .5) * 2 - .82) ** 1.4 * 8 * (.5 + .5 * math.sin(j / 9)) + .006 * math.sin(i / 5 + j / 11)) for j in range(N + 1) for i in range(N + 1)]
F = [(j * (N + 1) + i, j * (N + 1) + i + 1, (j + 1) * (N + 1) + i + 1, (j + 1) * (N + 1) + i) for j in range(N) for i in range(N)]
mesh('feuille', V, F, b.m, True)

LINE = Mat('trait')
LINE.set(color=(.75, .88, 1.), ecolor=(.45, .85, 1.), emit=LINE.value('E', .35), rough=.8)
L, L2 = [], []
Z = .035


def seg(P, thin=False):
    (L2 if thin else L).append([(x, y, Z) for x, y in P])


def rect(x0, y0, x1, y1, thin=False):
    seg([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], thin)


# élévation (façade avant), échelle k
k, ox, oy = .5, -2.75, .28
E = lambda x, z: (ox + x * k, oy + z * k)


def er(x0, z0, x1, z1, thin=False):
    seg([E(x0, z0), E(x1, z0), E(x1, z1), E(x0, z1), E(x0, z0)], thin)


seg([E(-1.6, 0), E(12.6, 0)])
er(0, .45, 6.2, 3.9); er(-.1, 3.0, 6.3, 3.72); er(6.05, 0, 11.14, 5); er(6.4, 0, 10.55, 4.5)
er(5.35, 0, 6.22, 3.0); er(5.33, 1.72, 6.24, 2.12, True); er(.75, .45, .93, 3); er(1.25, .45, 1.43, 3)
er(-.1, 0, 3, .45); er(3.05, 0, 5.4, .62)
for z in (.15, .3):
    seg([E(1.9, z), E(3, z)], True)
for x0, z0, x1, z1, nb in ((1.6, 1.25, 3.2, 2.75, 2), (4.15, .62, 5.15, 2.75, 1), (7.2, 1.15, 9.8, 2.75, 3)):
    er(x0, z0, x1, z1)
    er(x0 + .06, z0 + .06, x1 - .06, z1 - .06, True)
    for i in range(1, nb):
        c = x0 + (x1 - x0) * i / nb
        seg([E(c, z0), E(c, z1)], True)
for x in (3.45, 3.8, 4.2, 4.6, 5.0):
    for a in (-.12, 0, .12):
        seg([E(x, .62), E(x + a, .95)], True)
# palmiers dessinés
for px in (-1.0, 12.0):
    seg([E(px, 0), E(px + .1, 2), E(px, 4.1)], True)
    for a in range(9):
        q = math.pi * (a / 8)
        seg([E(px + math.cos(q) * r * 1.3, 4.1 + math.sin(q) * r * .9 - .55 * r * r) for r in (0, .4, .8, 1.1)], True)
# plan au sol, couché
k2, px, py = .19, -1.45, -.42
Pp = lambda x, y: (px + y * k2, py - (11 - x) * k2 + 0.0)
for nm, w in {**WALLS, **CLOIS}.items():
    x0, y0, x1, y1, H, ops = w
    Ln = abs(x1 - x0) + abs(y1 - y0)
    cur = 0
    for (a, c, *_r) in sorted(ops) + [(Ln, Ln)]:
        for d in (-.1, .1):
            P = lambda q: Pp(x0 + q, y0 + d) if x0 != x1 else Pp(x0 + d, y0 + q)
            seg([P(cur), P(a)])
            if c > a:
                seg([P(a), P(c)], True)
        cur = c
seg([Pp(0, -2.4), Pp(6.2, -2.4), Pp(6.2, -.6)], True)
seg([Pp(0, -2.4), Pp(0, 0)], True)
for a, c in (((0, 14), (11, 14)), ((-1, 0), (-1, 13)), ((12, -.6), (12, 5)), ((12, 5), (12, 13))):
    seg([Pp(*a), Pp(*c)], True)
    for q in (a, c):
        x, y = Pp(*q)
        seg([(x - .04, y - .04), (x + .04, y + .04)], True)
rect(-4.2, -2.86, 4.2, 2.86)
rect(-4.13, -2.79, 4.13, 2.79, True)
rect(2.1, -2.7, 4.05, -1.75, True)
for y in (-2.3, -2.02):
    seg([(2.1, y), (4.05, y)], True)
H = [tube('traits', L, .0105, LINE.m, res=1), tube('fins', L2, .005, LINE.m, res=1)]


def txt(body, x, y, size, al='LEFT'):
    c = D.curves.new('t', 'FONT')
    c.body, c.size, c.align_x = body, size, al
    c.materials.append(LINE.m)
    o = link(D.objects.new('t', c))
    o.location = (x, y, Z)


txt('SIS', 2.2, -1.97, .19)
txt('SOCIÉTÉ IMMOBILIÈRE SAHÉLIENNE', 2.55, -1.93, .078)
txt('VILLA N° 003 — FAÇADE ET PLAN', 2.2, -2.2, .088)
txt('ILLUSTRATION · NIAMEY', 2.2, -2.42, .078)
txt('PL. 01 / 11', 2.2, -2.6, .078)
txt('FAÇADE PRINCIPALE', ox + 2.75, -.07, .085, 'CENTER')
for nm, x, y in (('SALON', 3, 2.8), ('CUISINE', 4.4, 9.4), ('CH. 1', 8.6, 2), ('BAIN', 8.6, 6.7), ('CH. 2', 8.6, 11), ('CH. 3', 1.5, 11)):
    txt(nm, *Pp(x, y), .085, 'CENTER')
# crayon, règle, rouleaux, lampe
cr = tube('crayon', [[(2.55, -.55, .07), (3.35, -1.45, .07)]], .045, plain('jaune', (.75, .4, .04), .35))
tube('mine', [[(2.55, -.55, .07, 1), (2.45, -.44, .03, .15)]], .044, plain('mine', (.6, .42, .25)))
r = boxes('regle', [(-.13, -2.3, 0, .13, 2.3, .05)], plain('regle', (.62, .6, .55), .35, .3), .008)
r.location, r.rotation_euler = (4.85, -.3, .01), (0, 0, .07)
for i, (x, rr) in enumerate(((5.5, .2), (5.98, .26))):
    c = tube('rouleau', [[(x, -2.4, rr), (x + .25, 2.5, rr)]], rr, plain('kraft%d' % i, ((.62, .52, .38), (.7, .64, .52))[i], .8))
laiton = plain('laiton', (.52, .32, .1), .28, .9)
z0 = 2.05
lathe('lampe', [(.06, 1.1), (.09, .7), (.22, .55), (.42, .45), (.75, .1), (.82, 0), (.8, 0), (.72, .1), (.4, .4), (0, .45)], laiton, (.1, 3.0, z0))
tube('cable', [[(.1, 3.0, z0 + 1), (.1, 3.0, 12)]], .025, plain('cable', (.02, .02, .02)))
lathe('ampoule', [(0, -.05), (.12, 0), (.16, .12), (.08, .3), (0, .3)], glow('amp', (1., .7, .38), 25), (.1, 3.0, z0))
area((.1, 2.3, 3.6), (0, -.4, 0), .9, 620, (1, .72, .42))
area((-7, -5, 6), (0, 0, 0), 5, 130, (.45, .62, 1))
area((7, 3, 5), (1, 0, 0), 3, 170, (1, .6, .32))
if por:
    camera((.3, -9.6, 10.6), (.1, -.9, 0), fov=38, shift=(0, .0))
else:
    camera((.25, -7.9, 6.7), (.15, .1, 0), fov=54, shift=(0, .0))
os.makedirs(out, exist_ok=True)
for nm, e in (('plan', .35), ('plan-lumiere', 5)):
    LINE.t.nodes['E'].outputs[0].default_value = e
    s.render.filepath = '%s/%s-%s.png' % (out, nm, fmt)
    bpy.ops.render.render(write_still=True)
