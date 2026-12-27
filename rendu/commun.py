"""Outils partagés par les scènes Blender du site SIS (matériaux, géométrie, végétation)."""
import math, random
import bpy, bmesh
import numpy as np
from mathutils import Vector

D = bpy.data


def reset(w, h, samples, exposure=0.0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    c = s.cycles
    c.samples = samples
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.03
    c.use_denoising = True
    c.max_bounces = 6
    c.diffuse_bounces = 3
    c.transparent_max_bounces = 16
    c.sample_clamp_indirect = 6
    c.caustics_reflective = c.caustics_refractive = False
    s.render.resolution_x, s.render.resolution_y = w, h
    s.render.image_settings.file_format = 'PNG'
    s.render.use_persistent_data = True
    s.view_settings.view_transform = 'AgX'
    s.view_settings.look = 'AgX - Medium High Contrast'
    s.view_settings.exposure = exposure
    s.world = D.worlds.new('monde')
    s.world.use_nodes = True
    return s


# ------------------------------------------------------------- matériaux
class Mat:
    """Fine surcouche : m.n(type) crée un noeud, m.l(a, b) relie."""

    def __init__(self, name):
        self.m = D.materials.new(name)
        self.m.use_nodes = True
        self.t = self.m.node_tree
        self.p = self.t.nodes['Principled BSDF']
        self.out = self.t.nodes['Material Output']

    def n(self, kind, **kw):
        node = self.t.nodes.new('ShaderNode' + kind)
        for k, v in kw.items():
            setattr(node, k, v)
        return node

    def l(self, a, b):
        self.t.links.new(a, b)

    def noise(self, scale, detail=6, rough=.6, vec=None):
        n = self.n('TexNoise')
        n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = detail
        n.inputs['Roughness'].default_value = rough
        self.l(vec or self.pos(), n.inputs['Vector'])
        return n.outputs[0]

    def pos(self):
        if not hasattr(self, '_g'):
            self._g = self.n('NewGeometry')
        return self._g.outputs['Position']

    def ramp(self, fac, stops):
        r = self.n('ValToRGB')
        e = r.color_ramp.elements
        while len(e) < len(stops):
            e.new(.5)
        for el, (p, c) in zip(e, stops):
            el.position = p
            el.color = (*c, 1)
        self.l(fac, r.inputs[0])
        return r.outputs[0]

    def mix(self, f, a, b):
        x = self.n('Mix', data_type='RGBA')
        for sock, v in ((x.inputs[0], f), (x.inputs[6], a), (x.inputs[7], b)):
            if hasattr(v, 'links'):
                self.l(v, sock)
            else:
                sock.default_value = v if isinstance(v, (int, float)) else (*v, 1)
        return x.outputs[2]

    def math(self, op, a, b=0.0):
        x = self.n('Math', operation=op)
        for sock, v in ((x.inputs[0], a), (x.inputs[1], b)):
            if hasattr(v, 'links'):
                self.l(v, sock)
            else:
                sock.default_value = v
        return x.outputs[0]

    def bump(self, h, strength=.3, dist=.02):
        b = self.n('Bump')
        b.inputs['Strength'].default_value = strength
        b.inputs['Distance'].default_value = dist
        self.l(h, b.inputs['Height'])
        self.l(b.outputs[0], self.p.inputs['Normal'])

    def set(self, **kw):
        names = dict(color='Base Color', rough='Roughness', metal='Metallic', trans='Transmission Weight',
                     ecolor='Emission Color', emit='Emission Strength', ior='IOR', coat='Coat Weight', spec='Specular IOR Level')
        for k, v in kw.items():
            s = self.p.inputs[names[k]]
            if hasattr(v, 'links'):
                self.l(v, s)
            else:
                s.default_value = (*v, 1) if isinstance(v, tuple) else v
        return self

    def value(self, name, v=0.0):
        n = self.n('Value')
        n.name = name
        n.outputs[0].default_value = v
        return n.outputs[0]

    def clip(self, keep):
        """keep : 1 = visible, 0 = transparent."""
        tr = self.n('BsdfTransparent')
        mx = self.n('MixShader')
        self.l(keep, mx.inputs[0])
        self.l(tr.outputs[0], mx.inputs[1])
        self.l(self.p.outputs[0], mx.inputs[2])
        self.l(mx.outputs[0], self.out.inputs[0])

    def axis(self, i):
        s = self.n('SeparateXYZ')
        self.l(self.pos(), s.inputs[0])
        return s.outputs[i]


def plain(name, color, rough=.6, metal=0, var=.12, bump=0, scale=3):
    m = Mat(name)
    dark = tuple(c * (1 - var) for c in color)
    light = tuple(min(1, c * (1 + var)) for c in color)
    m.set(color=m.ramp(m.noise(scale), [(.3, dark), (.7, light)]), rough=rough, metal=metal)
    if bump:
        m.bump(m.noise(60, 4), bump, .01)
    return m.m


def glow(name, color, strength):
    m = Mat(name)
    m.set(color=(0., 0., 0.), ecolor=color, emit=strength)
    return m.m


def glass(name='verre', tint=(.03, .04, .045)):
    m = Mat(name)
    m.set(color=tint, rough=.03, spec=.9, coat=1.0)
    m.p.inputs['Alpha'].default_value = .72
    return m.m


def wood(name, a, b, scale=1.0, rough=.45, axis=0):
    m = Mat(name)
    mp = m.n('Mapping')
    s = [14 * scale] * 3
    s[axis] = .8 * scale
    mp.inputs['Scale'].default_value = s
    m.l(m.pos(), mp.inputs[0])
    n = m.noise(1.6, 8, .65, mp.outputs[0])
    m.set(color=m.ramp(n, [(.3, a), (.68, b)]), rough=rough)
    m.bump(n, .12, .01)
    return m.m


def marble(name, base, vein, scale=1.2, rough=.12):
    m = Mat(name)
    n = m.noise(scale, 10, .62)
    d = m.math('ABSOLUTE', m.math('SUBTRACT', n, .5))
    m.set(color=m.ramp(d, [(0, vein), (.035, base), (1, base)]), rough=rough, coat=.4)
    return m.m


def tiles(name, a, b, joint, w=.3, h=.3, rough=.3, offset=0.0, gap=.006, plane='xy', bump=.4):
    m = Mat(name)
    v = uvw(m, plane)
    br = m.n('TexBrick')
    br.offset = offset
    for k, x in dict(Scale=1, **{'Mortar Size': gap, 'Brick Width': w, 'Row Height': h, 'Mortar Smooth': .1}).items():
        br.inputs[k].default_value = x
    br.inputs['Color1'].default_value = (*a, 1)
    br.inputs['Color2'].default_value = (*b, 1)
    br.inputs['Mortar'].default_value = (*joint, 1)
    m.l(v, br.inputs['Vector'])
    dirt = m.noise(1.3)
    m.set(color=m.mix(m.math('MULTIPLY', dirt, .25), br.outputs[0], tuple(x * .45 for x in a)), rough=rough)
    m.bump(m.math('SUBTRACT', 1, br.outputs[1]), bump, .008)
    return m


def uvw(m, plane):
    s = m.n('SeparateXYZ')
    m.l(m.pos(), s.inputs[0])
    c = m.n('CombineXYZ')
    if plane == 'xy':
        a, b = s.outputs[0], s.outputs[1]
    else:                       # mur aligné sur un axe : (x+y, z)
        a, b = m.math('ADD', s.outputs[0], s.outputs[1]), s.outputs[2]
    m.l(a, c.inputs[0])
    m.l(b, c.inputs[1])
    return c.outputs[0]


# ------------------------------------------------------------- géométrie
def link(o, col=None):
    bpy.context.scene.collection.objects.link(o)
    return o


def boxes(name, items, mat, bevel=0, ecart=.0003):
    """items : (x0,y0,z0,x1,y1,z1)."""
    v, f = [], []
    for n, (x0, y0, z0, x1, y1, z1) in enumerate(items):
        i = len(v)
        e = (n % 47) * ecart            # évite les faces coplanaires là où les pavés se chevauchent
        x0, y0, z0, x1, y1, z1 = x0 - e, y0 - e, z0 - e, x1 + e, y1 + e, z1 + e
        v += [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        f += [tuple(i + k for k in q) for q in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]
    me = D.meshes.new(name)
    me.from_pydata(v, [], f)
    o = link(D.objects.new(name, me))
    me.materials.append(mat)
    if bevel:
        b = o.modifiers.new('b', 'BEVEL')
        b.width = bevel
        b.segments = 3
    return o


def mesh(name, v, f, mat, smooth=False):
    me = D.meshes.new(name)
    me.from_pydata([tuple(x) for x in v], [], f)
    me.materials.append(mat)
    if smooth:
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    return link(D.objects.new(name, me))


def lathe(name, prof, mat, at=(0, 0, 0), n=40, sx=1, sy=1):
    v, f = [], []
    for r, z in prof:
        for k in range(n):
            a = 2 * math.pi * k / n
            v.append((r * sx * math.cos(a), r * sy * math.sin(a), z))
    for j in range(len(prof) - 1):
        for k in range(n):
            f.append((j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k))
    o = mesh(name, v, f, mat, True)
    o.location = at
    return o


def tube(name, lines, r, mat, cyclic=False, res=3):
    cu = D.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = r
    cu.bevel_resolution = res
    cu.use_fill_caps = True
    for pts in lines:
        rad = None
        sp = cu.splines.new('POLY')
        sp.points.add(len(pts) - 1)
        for p, q in zip(sp.points, pts):
            p.co = (q[0], q[1], q[2], 1)
            p.radius = q[3] if len(q) > 3 else 1
        sp.use_cyclic_u = cyclic
    cu.materials.append(mat)
    return link(D.objects.new(name, cu))


def edges(b):
    x0, y0, z0, x1, y1, z1 = b
    P = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    return [[P[a], P[c]] for a, c in ((0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4), (0, 4), (1, 5), (2, 6), (3, 7))]


# ------------------------------------------------------------- végétation
def leaf_mat(name, a, b):
    m = Mat(name)
    inf = m.n('ObjectInfo')
    n = m.noise(1.1, 3)
    m.set(color=m.ramp(n, [(.3, a), (.72, b)]), rough=.55)
    tl = m.n('BsdfTranslucent')
    tl.inputs[0].default_value = (b[0] * 1.6, b[1] * 1.5, b[2], 1)
    mx = m.n('MixShader')
    mx.inputs[0].default_value = .35
    m.l(m.p.outputs[0], mx.inputs[1])
    m.l(tl.outputs[0], mx.inputs[2])
    m.l(mx.outputs[0], m.out.inputs[0])
    return m.m


def leaves(name, centers, per, spread, size, mat, rng, flat=1.0):
    n = len(centers) * per
    c = np.repeat(np.array(centers), per, 0)
    d = rng.normal(size=(n, 3)) * spread
    d[:, 2] *= flat
    c = c + d
    u = rng.normal(size=(n, 3))
    u /= np.linalg.norm(u, axis=1)[:, None]
    w = np.cross(u, rng.normal(size=(n, 3)))
    w /= np.linalg.norm(w, axis=1)[:, None]
    s = size * rng.uniform(.6, 1.3, (n, 1))
    v = np.concatenate([c - u * s, c + w * s * .42, c + u * s, c - w * s * .42], 1).reshape(-1, 3)
    me = D.meshes.new(name)
    me.vertices.add(4 * n)
    me.vertices.foreach_set('co', v.ravel())
    me.loops.add(4 * n)
    me.loops.foreach_set('vertex_index', np.arange(4 * n))
    me.polygons.add(n)
    me.polygons.foreach_set('loop_start', np.arange(0, 4 * n, 4))
    me.materials.append(mat)
    me.update()
    me.validate()
    return link(D.objects.new(name, me))


def tree(kind, seed, bark, leaf):
    """Arbre modèle (tronc + feuillage), renvoie la liste de ses objets."""
    rng = np.random.default_rng(seed)
    lines, tips = [], []

    def grow(p, d, L, r, k):
        pts = [(*p, r)]
        for i in range(4):
            d = d + Vector(rng.normal(size=3) * .13)
            if kind == 'acacia' and k:
                d.z *= .8
            d.normalize()
            p = p + d * L / 4
            pts.append((*p, r * (1 - .1 * (i + 1))))
        lines.append(pts)
        if k == 3:
            tips.append(tuple(p))
            return
        if k >= 1:
            tips.append(tuple(p))
        for _ in range(4 if k else 5):
            a = rng.uniform(0, 6.283)
            t = rng.uniform(.5, 1.1)
            q = (d + Vector((math.cos(a) * t, math.sin(a) * t, rng.uniform(-.05, .35)))).normalized()
            grow(p, q, L * rng.uniform(.6, .82), r * .55, k + 1)

    if kind == 'acacia':
        grow(Vector((0, 0, -.1)), Vector((.08, 0, 1)), 2.6, 1, 0)
        objs = [leaves('feuil', tips, 85, .42, .1, leaf, rng, .32)]
    else:
        grow(Vector((0, 0, -.1)), Vector((.03, 0, 1)), 1.9, 1, 0)
        objs = [leaves('feuil', tips, 120, .46, .125, leaf, rng, .9)]
    objs.append(tube('tronc', lines, .15, bark, res=2))
    return objs


def palm(seed, bark, leaf, H=6):
    rng = np.random.default_rng(seed)
    lean = rng.uniform(-.5, .5)
    tr = [(lean * (z / H) ** 2, 0, z, 1.25 - .45 * z / H + .12 * (i % 2)) for i, z in enumerate(np.linspace(-.1, H, 34))]
    objs = [tube('stipe', [tr], .16, bark)]
    v, f = [], []
    top = Vector((lean, 0, H))
    for k in range(46):
        a = k * 2.39996 + rng.uniform(-.2, .2)
        up = 1.35 - 1.5 * (k / 46) ** 1.3 + rng.uniform(-.1, .1)
        L = rng.uniform(2.1, 2.8)
        d = Vector((math.cos(a), math.sin(a), 0))
        side = Vector((-math.sin(a), math.cos(a), 0))
        N = 52
        for i in range(2, N):
            t = i / N
            c = top + d * (L * t * math.cos(up * .55)) + Vector((0, 0, L * (up * t - .95 * t * t)))
            ll = .62 * math.sin(math.pi * min(1, t * .88 + .1)) + .08
            for sgn in (-1, 1):
                tip = c + side * sgn * ll * .8 + d * ll * .55 + Vector((0, 0, -.18 * ll + .1))
                j = len(v)
                w = d * .034 + Vector((0, 0, .012))
                v += [c - w, c + w, tip]
                f.append((j, j + 1, j + 2))
    objs.append(mesh('palmes', v, f, leaf))
    return objs


def instance(objs, at, rot=0, s=1.0):
    out = []
    for o in objs:
        c = link(D.objects.new(o.name, o.data))
        c.location = at
        c.rotation_euler[2] = rot
        c.scale = (s, s, s)
        out.append(c)
    return out


def hide(objs, h=True):
    for o in (objs if isinstance(objs, (list, tuple)) else [objs]):
        o.hide_render = h


def camera(loc, target, lens=None, fov=None, shift=(0, 0), portrait=False):
    s = bpy.context.scene
    if not s.camera:
        s.camera = link(D.objects.new('cam', D.cameras.new('cam')))
        s.camera.data.clip_end = 2000
    cam = s.camera
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.sensor_fit = 'HORIZONTAL'
    if fov:
        cam.data.angle = math.radians(fov)
    if lens:
        cam.data.lens = lens
    cam.data.shift_x, cam.data.shift_y = shift
    return cam


def area(at, target, size, power, color=(1, 1, 1), size_y=None):
    l = D.lights.new('a', 'AREA')
    l.energy = power
    l.color = color
    l.size = size
    if size_y:
        l.shape = 'RECTANGLE'
        l.size_y = size_y
    o = link(D.objects.new('a', l))
    o.location = at
    o.rotation_euler = (Vector(target) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    return o


def ciel(elev, az, strength=.12, sun=3.2, clouds=True):
    """Ciel physique + soleil. az : azimut (radians, sens trigo depuis +X)."""
    s = bpy.context.scene
    t = s.world.node_tree
    if 'SKY' not in t.nodes:
        k = t.nodes.new('ShaderNodeTexSky')
        k.name = 'SKY'
        k.sky_type = 'MULTIPLE_SCATTERING'
        k.sun_disc = False
        k.aerosol_density = 3.2
        bg = t.nodes['Background']
        geo = t.nodes.new('ShaderNodeTexCoord')
        mp = t.nodes.new('ShaderNodeMapping')
        mp.name = 'NUAGE'
        mp.inputs['Scale'].default_value = (1, 1, 4.5)
        no = t.nodes.new('ShaderNodeTexNoise')
        no.inputs['Scale'].default_value = 1.7
        no.inputs['Detail'].default_value = 9
        no.inputs['Roughness'].default_value = .56
        ra = t.nodes.new('ShaderNodeValToRGB')
        ra.color_ramp.elements[0].position = .5
        ra.color_ramp.elements[1].position = .78
        ra.color_ramp.elements[1].color = (.75, .75, .75, 1)
        mx = t.nodes.new('ShaderNodeMix')
        mx.data_type = 'RGBA'
        mx.name = 'MX'
        t.links.new(geo.outputs['Generated'], mp.inputs[0])
        t.links.new(mp.outputs[0], no.inputs['Vector'])
        t.links.new(no.outputs[0], ra.inputs[0])
        t.links.new(ra.outputs[0], mx.inputs[0])
        t.links.new(k.outputs[0], mx.inputs[6])
        t.links.new(mx.outputs[2], bg.inputs[0])
        l = D.lights.new('soleil', 'SUN')
        l.angle = math.radians(1.2)
        link(D.objects.new('soleil', l))
    k = t.nodes['SKY']
    k.sun_elevation = elev
    k.sun_rotation = math.pi / 2 - az
    t.nodes['Background'].inputs[1].default_value = strength
    warm = max(0, min(1, (elev - .1) / .7))
    t.nodes['MX'].inputs[7].default_value = (9 + 2 * warm, 7 + 3.4 * warm, 5.2 + 5 * warm, 1)
    o = D.objects['soleil']
    d = Vector((math.cos(az) * math.cos(elev), math.sin(az) * math.cos(elev), math.sin(elev)))
    o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    o.data.energy = sun
    o.data.color = (1, .72 + .2 * warm, .46 + .4 * warm)
