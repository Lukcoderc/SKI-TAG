# SkiTag-Chip in der seitlichen Tasche einer Winterjacke, als Produktfoto mit unsichtbarer Puppe (Ghost Mannequin).
#
# blender -b --python jacke.py -- <einstellung.json> <modus> <ausgabe.png> [proben]
#   modus: ansicht (nur Jacke, schnell), ganz (Jacke von vorn), nah (Nahaufnahme der Tasche),
#          held (Produktfoto für den Einstieg der Chip-Seite: nah an der Tasche, 3/4-Ansicht, links die Seitenkante der
#          Jacke vor durchsichtigem Grund, geringe Schärfentiefe, kein Boden; Einstellungen im Block 'held'),
#          breit (wie held, aber Querformat 5120 × 2880 für ein Bild über den ganzen Bildschirm: Jacke rechts,
#          links durchsichtig; Block 'breit' überschreibt Werte aus 'held')
#   [proben] [prozent] [x0,y0,x1,y1]: Proben je Pixel, Auflösung in Prozent, Ausschnitt (Anteile, von oben links)
#
# Die Jacke ist ein frei lizenziertes Modell von Sketchfab (siehe herkunft.json), der Chip ist chip.glb aus der
# Website-Werkstatt (in Millimetern, szene.py setzt seine Materialien). Beide GLB-Dateien liegen nicht im Repo.
# Ablauf: Jacke laden und einfärben, Logos ausblenden, an der Stelle der Tasche einen Schlitz in die Vorderseite
# schneiden, den Stoff unter dem Schlitz über die untere Chiphälfte wölben, Reißverschluss an beide Kanten setzen,
# Chip hineinstellen (obere Hälfte schaut heraus), Licht, Kamera, Schattenfänger, rendern.
import bpy, bmesh, sys, os, math, json
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
import numpy as np

argv = sys.argv[sys.argv.index('--') + 1:]
E = json.load(open(argv[0], encoding='utf-8'))
MODUS, AUS = argv[1], argv[2]
HELD = MODUS in ('held', 'breit')
# 'breit' (Querformat für den ganzen Bildschirm) erbt alles aus 'held' und überschreibt im Block 'breit'
H = (dict(E.get('held', {}), **E.get('breit', {})) if MODUS == 'breit' else E.get('held', {})) if HELD else {}
if H.get('tasche'): E['tasche'] = dict(E['tasche'], **H['tasche'])   # z. B. Tasche auf der anderen Seite des Hauptreißverschlusses
PROBEN = int(argv[3]) if len(argv) > 3 else (256 if MODUS != 'ansicht' else 48)
PROZENT = int(argv[4]) if len(argv) > 4 else 100
HIER = os.path.dirname(os.path.abspath(__file__)) if '__file__' in dir() else os.path.dirname(argv[0])
sys.path.insert(0, os.path.join(HIER, '..'))
import szene as Z

MM = 0.001

def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1.0,)

def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ---------------------------------------------------------------- Chip zuerst (szene.materialien kennt nur seine Namen)
bpy.ops.import_scene.gltf(filepath=E['chip'])
Z.materialien()
chip_objs = set(bpy.data.objects)
for o in list(chip_objs):
    if o.name.startswith('ebene_') and o.get('innen'):
        for c in o.children_recursive: c.hide_render = True; c.hide_viewport = True
wurzel = bpy.data.objects['Node_72']
bpy.context.view_layer.update()
cm = [o for o in chip_objs if o.type == 'MESH' and not o.hide_render]
pts = [o.matrix_world @ Vector(c) for o in cm for c in o.bound_box]
cmn = Vector([min(p[i] for p in pts) for i in range(3)]); cmx = Vector([max(p[i] for p in pts) for i in range(3)])
chip = bpy.data.objects.new('chip', None); sc.collection.objects.link(chip)
wurzel.parent = chip; wurzel.location = wurzel.location - (cmn + cmx) / 2
for o in cm:
    if o.type == 'MESH': o.data.shade_smooth()
# Maße im aufrechten Chip (GRUND: lange Seite nach oben, Vorderseite nach -Y)
chip.matrix_world = Z.GRUND.to_4x4(); bpy.context.view_layer.update()
pts = [o.matrix_world @ Vector(c) for o in cm for v in [None] for c in o.bound_box]
g = Vector([max(p[i] for p in pts) - min(p[i] for p in pts) for i in range(3)])
CB, CT, CH = g.x * MM, g.y * MM, g.z * MM          # Breite, Dicke, Höhe in m
print('CHIP', round(CB * 1000, 1), round(CT * 1000, 1), round(CH * 1000, 1))

# ---------------------------------------------------------------- Jacke
vorher = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=E['glb'])
jacke = [o for o in bpy.data.objects if o not in vorher]
wurzeln = [o for o in jacke if o.parent is None]
halter = bpy.data.objects.new('jacke', None); sc.collection.objects.link(halter)
for o in wurzeln: o.parent = halter
halter.scale = (E.get('massstab', 1.0),) * 3
bpy.context.view_layer.update()
netze = [o for o in jacke if o.type == 'MESH']
for o in netze:
    n = o.name
    if any(n == x for x in E.get('ausblenden', []) + H.get('ausblenden', [])) or any(m and m.name in E.get('ausblenden_mat', []) for m in o.data.materials): o.hide_render = True; o.hide_viewport = True
    if E.get('nur_ueber') is not None:
        zmin = min((o.matrix_world @ Vector(c)).z for c in o.bound_box) / E.get('massstab', 1.0)
        if zmin < E['nur_ueber']: o.hide_render = True; o.hide_viewport = True
netze = [o for o in netze if not o.hide_render]
# alles in Weltkoordinaten auflösen (einfacheres Schneiden), Halter bleibt leer
for o in netze:
    mw = o.matrix_world.copy(); o.parent = None; o.data = o.data.copy(); o.data.transform(mw); o.matrix_world = Matrix.Identity(4)
    o.data.shade_smooth()
    o.parent = halter; o.matrix_parent_inverse = halter.matrix_world.inverted()
halter.scale = (1, 1, 1); bpy.context.view_layer.update()
for o in netze:
    o.matrix_parent_inverse = Matrix.Identity(4)
bpy.context.view_layer.update()
pts = np.array([v.co[:] for o in netze for v in o.data.vertices])
jmn, jmx = pts.min(0), pts.max(0)
print('JACKE', jmn.round(3), jmx.round(3))

# ---------------------------------------------------------------- Farben: Stofftextur nach Helligkeit behalten, Ton ersetzen
def einfaerben(mat, farbe, rau=None, glanz=0.0, knitter=0.0):
    nt = mat.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    lk = b.inputs['Base Color'].links
    if lk:
        tex = lk[0].from_node
        mittel = 0.2
        if getattr(tex, 'image', None) is not None and tex.image.size[0]:
            px = np.array(tex.image.pixels[:]).reshape(-1, 4)[:, :3]
            if tex.image.colorspace_settings.name == 'sRGB': px = np.where(px > 0.04045, ((px + 0.055) / 1.055) ** 2.4, px / 12.92)
            mittel = float((px @ np.array([0.2126, 0.7152, 0.0722])).mean()) or 0.2
        bw = nt.nodes.new('ShaderNodeRGBToBW'); nt.links.new(tex.outputs['Color'], bw.inputs[0])
        dv = nt.nodes.new('ShaderNodeMath'); dv.operation = 'DIVIDE'; dv.inputs[1].default_value = mittel
        nt.links.new(bw.outputs[0], dv.inputs[0])
        # Kontrast der Webstruktur etwas dämpfen
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'FLOAT'; mx.inputs['Factor'].default_value = 0.55
        mx.inputs['A'].default_value = 1.0; nt.links.new(dv.outputs[0], mx.inputs['B'])
        mu = nt.nodes.new('ShaderNodeMix'); mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; mu.inputs['Factor'].default_value = 1.0
        mu.inputs['A'].default_value = farbe; nt.links.new(mx.outputs['Result'], mu.inputs['B'])
        nt.links.new(mu.outputs['Result'], b.inputs['Base Color'])
    else:
        b.inputs['Base Color'].default_value = farbe
    b.inputs['Metallic'].default_value = 0.0
    for l in list(b.inputs['Metallic'].links): nt.links.remove(l)
    if rau is not None:
        for l in list(b.inputs['Roughness'].links): nt.links.remove(l)
        b.inputs['Roughness'].default_value = rau
    if knitter:
        # feine Knitter im Nylon (Rauschen, in Längsrichtung gestreckt), über der Webstruktur aus der Normalenkarte
        tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (1.0, 1.0, 2.2)
        nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
        no = nt.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 38; no.inputs['Detail'].default_value = 8
        no.inputs['Roughness'].default_value = 0.62; no.inputs['Distortion'].default_value = 0.4
        nt.links.new(mp.outputs['Vector'], no.inputs['Vector'])
        bu = nt.nodes.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = knitter; bu.inputs['Distance'].default_value = 0.0015
        nt.links.new(no.outputs['Fac'], bu.inputs['Height'])
        nl = b.inputs['Normal'].links
        if nl: nt.links.new(nl[0].from_socket, bu.inputs['Normal'])
        nt.links.new(bu.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Sheen Weight'].default_value = glanz; b.inputs['Sheen Roughness'].default_value = 0.35
    b.inputs['Sheen Tint'].default_value = (1, 1, 1, 1)

# ---------------------------------------------------------------- Steppnähte finden
# Die Normalenkarte des Modells (1024 px für 2,6 m Schnittbild) ist für Nahaufnahmen viel zu grob, zeigt aber, wo die
# Steppnähte liegen: in jedem Schnittteil waagrechte Linien mit festem Abstand (etwa 21 px = 53 mm). Je Teil werden
# Abstand, Winkel und Lage dieser Linien gesucht und als Eigenschaften am Objekt abgelegt; der Stoff-Shader rechnet
# daraus in jedem Punkt den Abstand zur nächsten Naht (in mm, beliebig fein) und legt dort Nahtrille, Stiche und
# Raffung des Stoffs an.
UV_M = E.get('uv_m', 2.588)          # Meter je UV-Einheit (aus Kantenlängen gemessen)
def naehte_finden(objs, mat):
    nmimg = next((n.inputs['Color'].links[0].from_node.image for n in mat.node_tree.nodes
                  if n.type == 'NORMAL_MAP' and n.inputs['Color'].links), None)
    bcimg = next((l.from_node.image for l in next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].links), None)
    if nmimg is None: return
    w_, h_ = nmimg.size
    nm = np.array(nmimg.pixels[:], dtype=np.float32).reshape(h_, w_, 4)
    s = np.abs(nm[..., 0] - 0.5) + np.abs(nm[..., 1] - 0.5)
    if bcimg is not None and tuple(bcimg.size) == (w_, h_):
        s = s * (np.array(bcimg.pixels[:], dtype=np.float32).reshape(h_, w_, 4)[..., :3].max(2) > 0.15)
    rng = np.random.default_rng(3)
    for o in objs:
        me = o.data; me.calc_loop_triangles()
        uv = np.array([d.uv[:] for d in me.uv_layers[0].data])
        tri = np.array([t.loops[:] for t in me.loop_triangles])
        b = rng.dirichlet((1, 1, 1), size=(len(tri), 24))
        pu = (uv[tri][:, None, :, :] * b[..., None]).sum(2).reshape(-1, 2)
        px = np.clip((pu[:, 0] * w_).astype(int), 0, w_ - 1); py = np.clip((pu[:, 1] * h_).astype(int), 0, h_ - 1)
        wt = s[py, px]; u_, v_ = pu[:, 0] * w_, pu[:, 1] * h_
        def guete(th, P):
            vr = v_ * math.cos(th) - u_ * math.sin(th)
            k = np.floor(((vr / P) % 1.0) * 64).astype(int)
            hs = np.bincount(k, wt, 64) / np.maximum(np.bincount(k, None, 64), 1)
            return hs.max() / max(np.median(hs), 1e-6), hs
        best = (0, 0, 21.0)
        for th in np.radians(np.arange(-8, 8.01, 0.5)):
            for P in np.arange(20.4, 21.61, 0.1):
                g_, _ = guete(th, P)
                if g_ > best[0]: best = (g_, th, P)
        g0, th0, P0 = best
        for th in th0 + np.radians(np.arange(-0.5, 0.51, 0.1)):
            for P in P0 + np.arange(-0.1, 0.101, 0.02):
                g_, _ = guete(th, P)
                if g_ > best[0]: best = (g_, th, P)
        g_, th, P = best
        _, hs = guete(th, P)
        i = int(hs.argmax()); idx = np.arange(i - 3, i + 4)
        ww = np.maximum(hs[idx % 64] - np.median(hs), 0)
        ph = ((idx + 0.5) * ww).sum() / max(ww.sum(), 1e-9) / 64 * P
        o['naht_p'] = float(P); o['naht_w'] = float(th); o['naht_ph'] = float(ph)
        o['naht_an'] = float(min(1.0, max(0.0, (g_ - 1.4) / 0.6)))     # schwache Treffer: keine Nähte zeichnen
        o['naht_seed'] = float(rng.random() * 100)
        print('NAHT', o.name, 'Abstand %.2f px  Winkel %.2f°  Lage %.2f  Güte %.2f' % (P, math.degrees(th), ph, g_))

def stoff(mat, farbe, R):
    """Daunenjacke aus mattem Ripstop-Nylon: Nahtrille mit Stichen, Raffung zur Naht hin, weiche Daunenunruhe,
    Ripstop-Gitter und Webung in echter Größe, Schimmer (Sheen) und leicht anisotroper Glanz entlang der Fäden"""
    nt = mat.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial'); b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(b.outputs[0], out.inputs[0])
    def k(x):
        return x if not isinstance(x, (int, float)) else None
    def M(op, a, c=None, d=None, clamp=False):
        m_ = nt.nodes.new('ShaderNodeMath'); m_.operation = op; m_.use_clamp = clamp
        for j, x in enumerate((a, c, d)):
            if x is None: continue
            if isinstance(x, (int, float)): m_.inputs[j].default_value = x
            else: nt.links.new(x, m_.inputs[j])
        return m_.outputs[0]
    def attr(name):
        a_ = nt.nodes.new('ShaderNodeAttribute'); a_.attribute_type = 'OBJECT'; a_.attribute_name = name; return a_.outputs['Fac']
    def V(x, y, z=0.0):
        c_ = nt.nodes.new('ShaderNodeCombineXYZ')
        for j, q in enumerate((x, y, z)):
            if isinstance(q, (int, float)): c_.inputs[j].default_value = q
            else: nt.links.new(q, c_.inputs[j])
        return c_.outputs[0]
    def rausch(vec, detail=2.0, rau=0.5, verz=0.0, dim='3D'):
        n_ = nt.nodes.new('ShaderNodeTexNoise'); n_.noise_dimensions = dim; n_.inputs['Scale'].default_value = 1.0
        n_.inputs['Detail'].default_value = detail; n_.inputs['Roughness'].default_value = rau; n_.inputs['Distortion'].default_value = verz
        nt.links.new(vec, n_.inputs['Vector']); return n_.outputs['Fac']
    def glatt(a, c, x):           # smoothstep
        mr = nt.nodes.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'
        mr.inputs['From Min'].default_value = a; mr.inputs['From Max'].default_value = c
        nt.links.new(x, mr.inputs['Value']); return mr.outputs['Result']
    def mix(a, c, f):
        return M('ADD', a, M('MULTIPLY', M('SUBTRACT', c, a), f))
    # Stoffkoordinaten in mm: entlang der Naht (al) und quer dazu (vf), Abstand zur nächsten Naht (sd)
    uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UVMap'
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(uvn.outputs['UV'], sep.inputs[0])
    u_, v_ = sep.outputs[0], sep.outputs[1]
    th = attr('naht_w'); P = attr('naht_p'); ph = attr('naht_ph'); an = attr('naht_an'); seed = attr('naht_seed')
    c_, s_ = M('COSINE', th), M('SINE', th)
    PX = 1024.0
    vr = M('MULTIPLY', M('SUBTRACT', M('MULTIPLY', v_, c_), M('MULTIPLY', u_, s_)), PX)      # in Pixeln der Vorlage
    ur = M('MULTIPLY', M('ADD', M('MULTIPLY', u_, c_), M('MULTIPLY', v_, s_)), PX)
    mm_px = UV_M * 1000 / PX
    al = M('MULTIPLY', ur, mm_px); vf = M('MULTIPLY', vr, mm_px)
    t_ = M('DIVIDE', M('SUBTRACT', vr, ph), P)
    sd = M('MULTIPLY', M('MULTIPLY', M('SUBTRACT', M('FRACT', M('ADD', t_, 0.5)), 0.5), P), mm_px)   # mm, mit Vorzeichen
    sd = M('ADD', sd, R.get('naht_versatz', 0.0))
    ad = M('ABSOLUTE', sd)
    # Nahtrille: der Stoff wird von der Steppnaht zusammengezogen (Geometrie hat die große Mulde, hier die scharfe Linie)
    rille = M('EXPONENT', M('MULTIPLY', M('POWER', M('DIVIDE', ad, R.get('rille_breite', 1.3)), 2.0), -1.0))
    # Stiche: 0,5 mm Faden, 2,8 mm lang, 0,5 mm Lücke
    sl = R.get('stich', 3.3)
    ph_st = M('FRACT', M('DIVIDE', al, sl))
    strich = M('MULTIPLY', glatt(0.06, 0.14, ph_st), M('SUBTRACT', 1.0, glatt(0.78, 0.86, ph_st)))
    faden = M('MULTIPLY', M('SUBTRACT', 1.0, glatt(0.18, 0.32, ad)), strich)
    # Faden ist rund: in der Mitte am höchsten
    faden_h = M('MULTIPLY', faden, M('SUBTRACT', 1.0, M('POWER', M('DIVIDE', M('MINIMUM', ad, 0.3), 0.3), 2.0)))
    faden = M('MULTIPLY', faden, an); faden_h = M('MULTIPLY', faden_h, an)
    # Raffung: kleine Falten quer zur Naht, nah an der Naht kräftig, zur Puffmitte hin auslaufend
    pv = V(M('DIVIDE', al, R.get('raff_abstand', 4.2)), M('DIVIDE', sd, R.get('raff_laenge', 7.0)), seed)
    pn = rausch(pv, 3.0, 0.55, 0.3)
    kamm = M('POWER', M('SUBTRACT', 1.0, M('ABSOLUTE', M('SUBTRACT', M('MULTIPLY', pn, 2.0), 1.0))), 2.2)   # scharfe Grate
    staerke = M('ADD', 0.45, M('MULTIPLY', rausch(V(M('DIVIDE', al, 45.0), seed, 0.5), 1.0), 1.1))
    raff_m = M('MULTIPLY', M('EXPONENT', M('DIVIDE', ad, -R.get('raff_reichweite', 5.0))), staerke)
    raff_m = M('MULTIPLY', raff_m, an)
    raff = M('MULTIPLY', M('SUBTRACT', kamm, 0.35), raff_m)
    # Daunenunruhe überall (weich, groß) und feine Knitter im Nylon (Objektkoordinaten in mm)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    pos = nt.nodes.new('ShaderNodeVectorMath'); pos.operation = 'SCALE'; pos.inputs['Scale'].default_value = 1000.0
    nt.links.new(tc.outputs['Object'], pos.inputs[0])
    def skal(vec, f):
        s2 = nt.nodes.new('ShaderNodeVectorMath'); s2.operation = 'SCALE'; s2.inputs['Scale'].default_value = f
        nt.links.new(vec, s2.inputs[0]); return s2.outputs[0]
    daune = rausch(skal(pos.outputs[0], 1 / 22.0), 4.0, 0.5, 0.2)
    knit = rausch(V(M('DIVIDE', al, 6.0), M('DIVIDE', vf, 2.2), M('ADD', seed, 7.0)), 5.0, 0.6, 0.6)
    knit = M('POWER', M('SUBTRACT', 1.0, M('ABSOLUTE', M('SUBTRACT', M('MULTIPLY', knit, 2.0), 1.0))), 3.0)
    # Ripstop: Verstärkungsfäden im Gitter, dazwischen Leinwandbindung
    rg = R.get('ripstop', 4.6)
    def gitter(x):
        f_ = M('FRACT', M('DIVIDE', x, rg)); return M('SUBTRACT', 1.0, glatt(0.0, 0.05, M('MINIMUM', f_, M('SUBTRACT', 1.0, f_))))
    rip = M('MAXIMUM', gitter(al), gitter(vf))
    wb = R.get('webung', 0.38)
    web = M('MULTIPLY', M('SINE', M('MULTIPLY', al, 2 * math.pi / wb)), M('SINE', M('MULTIPLY', vf, 2 * math.pi / wb)))
    # Höhe in mm
    hoehe = M('MULTIPLY', rille, -R.get('rille_tiefe', 0.5))
    hoehe = M('ADD', hoehe, M('MULTIPLY', faden_h, R.get('faden_hoehe', 0.28)))
    hoehe = M('ADD', hoehe, M('MULTIPLY', raff, R.get('raff_tiefe', 0.8)))
    hoehe = M('ADD', hoehe, M('MULTIPLY', daune, R.get('daune', 0.45)))
    hoehe = M('ADD', hoehe, M('MULTIPLY', knit, R.get('knitter_tiefe', 0.022)))
    hoehe = M('ADD', hoehe, M('MULTIPLY', rip, R.get('rip_hoehe', 0.009)))
    hoehe = M('ADD', hoehe, M('MULTIPLY', web, R.get('web_hoehe', 0.008)))
    bu = nt.nodes.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = 1.0; bu.inputs['Distance'].default_value = 0.001
    nt.links.new(hoehe, bu.inputs['Height']); nt.links.new(bu.outputs['Normal'], b.inputs['Normal'])
    # Farbe: Grundton mit leichter Unruhe, Rille etwas dunkler (der Stoff fällt dort ab), Faden heller und glänzender
    var = rausch(skal(pos.outputs[0], 1 / 140.0), 2.0, 0.5)
    fein = rausch(V(M('DIVIDE', al, 0.9), M('DIVIDE', vf, 0.35), seed), 2.0, 0.5)
    hell = M('ADD', M('ADD', 1.0, M('MULTIPLY', M('SUBTRACT', var, 0.5), R.get('farb_unruhe', 0.10))),
             M('MULTIPLY', M('SUBTRACT', fein, 0.5), 0.06))
    hell = M('MULTIPLY', hell, M('SUBTRACT', 1.0, M('MULTIPLY', rille, R.get('rille_dunkel', 0.3))))
    hell = M('MULTIPLY', hell, M('ADD', 1.0, M('MULTIPLY', rip, 0.02)))
    farbe_n = nt.nodes.new('ShaderNodeMix'); farbe_n.data_type = 'RGBA'; farbe_n.blend_type = 'MULTIPLY'; farbe_n.inputs['Factor'].default_value = 1.0
    farbe_n.inputs['A'].default_value = farbe
    hv = V(hell, hell, hell); nt.links.new(hv, farbe_n.inputs['B'])
    fmix = nt.nodes.new('ShaderNodeMix'); fmix.data_type = 'RGBA'
    nt.links.new(faden, fmix.inputs['Factor']); nt.links.new(farbe_n.outputs['Result'], fmix.inputs['A'])
    fmix.inputs['B'].default_value = lin(R.get('fadenfarbe', '#27304c'))
    nt.links.new(fmix.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Metallic'].default_value = 0.0
    rau = M('ADD', R.get('rau', 0.6), M('MULTIPLY', M('SUBTRACT', var, 0.5), 0.12))
    rau = mix(rau, 0.62, faden)
    nt.links.new(rau, b.inputs['Roughness'])
    b.inputs['Specular IOR Level'].default_value = R.get('spiegel', 0.34)
    b.inputs['Anisotropic'].default_value = R.get('aniso', 0.2)
    tg = nt.nodes.new('ShaderNodeTangent'); tg.direction_type = 'UV_MAP'; tg.uv_map = 'UVMap'
    nt.links.new(tg.outputs['Tangent'], b.inputs['Tangent'])
    b.inputs['Sheen Weight'].default_value = R.get('glanz', 0.2); b.inputs['Sheen Roughness'].default_value = 0.45
    b.inputs['Sheen Tint'].default_value = (0.8, 0.86, 1.0, 1.0)
    b.inputs['Coat Weight'].default_value = R.get('lack', 0.02); b.inputs['Coat Roughness'].default_value = 0.28
    if E.get('debug_naht'):
        em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 3.0
        nt.links.new(V(faden, M('MULTIPLY', raff_m, 0.3), rille), em.inputs['Color'])
        ad_ = nt.nodes.new('ShaderNodeAddShader'); nt.links.new(b.outputs[0], ad_.inputs[0]); nt.links.new(em.outputs[0], ad_.inputs[1])
        nt.links.new(ad_.outputs[0], out.inputs[0])

jmats = {m for o in netze for m in o.data.materials if m}
for m in jmats:
    regel = next((r for r in E['farben'] if r['muster'] in m.name), None)
    if regel and regel.get('stoff'):
        naehte_finden([o for o in netze if m.name in [x.name for x in o.data.materials if x]], m)
        stoff(m, lin(regel['farbe']), regel)
    elif regel: einfaerben(m, lin(regel['farbe']), regel.get('rau'), regel.get('glanz', 0.0), regel.get('knitter', 0.0))
    if 'normal' in E and m.use_nodes:
        for n in m.node_tree.nodes:
            if n.type == 'NORMAL_MAP': n.inputs['Strength'].default_value = E['normal']

# ---------------------------------------------------------------- Kamera und Drehung der Jacke
DREH = math.radians(H.get('dreh', E.get('dreh', 20)))
halter.rotation_euler = (0, 0, -DREH)          # Vorderseite schaut etwas nach links (vom Betrachter aus)
bpy.context.view_layer.update()

def welt(p): return halter.matrix_world @ Vector(p)

# ---------------------------------------------------------------- Tasche
T = E['tasche']
if MODUS != 'ansicht' or T.get('in_ansicht'):
    halter.rotation_euler = (0, 0, 0); bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    ziel = Vector((T['x'], jmn[1] - 0.5, T['z']))
    ok, hit, nrm, idx, obj, _ = sc.ray_cast(deps, ziel, Vector((0, 1, 0)))
    assert ok, 'keine Vorderseite an der Taschenstelle'
    aussen = bpy.data.objects[obj.name]
    print('TASCHE auf', aussen.name, tuple(round(x, 3) for x in hit))
    # Fläche mitteln: Normale aus der Umgebung (die Steppung soll sie nicht verkippen)
    bm = bmesh.new(); bm.from_mesh(aussen.data)
    # feiner machen: Catmull-Clark einmal auf das ganze Teil, im Umkreis der Tasche noch einmal
    bm.free()
    mod = aussen.modifiers.new('fein', 'SUBSURF'); mod.levels = 2; mod.render_levels = 2; mod.subdivision_type = 'CATMULL_CLARK'
    mod.boundary_smooth = 'PRESERVE_CORNERS'; mod.use_limit_surface = True
    with bpy.context.temp_override(object=aussen, active_object=aussen, selected_objects=[aussen]):
        bpy.ops.object.modifier_apply(modifier='fein')
    me = aussen.data
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    P = Vector(hit)
    nah = [v for v in bm.verts if (v.co - P).length < 0.05]
    n = Vector((0, 0, 0))
    for v in nah: n += v.normal
    n = n.normalized()
    if n.y > 0: n = -n
    # Richtung des Schlitzes: waagrecht, zur Seitennaht hin um 'winkel' ansteigend
    w = math.radians(T.get('winkel', 10)) * (1 if T['x'] > 0 else -1)
    t0 = Vector((math.cos(w), 0, math.sin(w)))
    t = (t0 - n * t0.dot(n)).normalized()
    u = n.cross(t).normalized()
    if u.z < 0: t, u = -t, -u
    L = T.get('laenge', 0.16)
    def tu(p):
        d = Vector(p) - P; return d.dot(t), d.dot(u), d.dot(n)

    # Chip-Rahmen: in der Fläche um 'neigung' gedreht, oben 'kipp' Grad vom Körper weg
    a = math.radians(T.get('neigung', -8))
    ct = (t * math.cos(a) + u * math.sin(a)).normalized(); cu = n.cross(ct).normalized()
    k = math.radians(T.get('kipp', 5))
    cu2 = (cu * math.cos(k) + n * math.sin(k)).normalized(); cn = ct.cross(cu2).normalized()   # cn zeigt nach vorn
    # Rückseite des Chips: vor die meisten Puffs der oberen Hälfte (der Rest wird eingedrückt)
    oben = [tu(v.co) for v in bm.verts]
    hs = [h for (a_, b_, h) in oben if abs(a_) < CB / 2 and 0 < b_ < CH / 2]
    rueck = float(np.percentile(hs, T.get('perzentil', 65))) if hs else 0.0
    mitte_schlitz = T.get('heraus', 0.5)                  # Anteil der Chiphöhe über dem Schlitz
    # Mittelpunkt: Rückseite liegt auf der Ebene 'rueck' (gemessen am Schlitz), Chipmitte so, dass 'heraus' oben bleibt
    C = P + n * rueck + cn * (CT / 2) + cu2 * (CH * (mitte_schlitz - 0.5))
    R = Matrix((ct, -cn, cu2)).transposed()          # Spalten: X=ct, Y=-cn, Z=cu2
    def chiplokal(p):
        d = Vector(p) - C; return d.dot(ct), d.dot(cu2), d.dot(cn)   # quer, hoch, vor
    r_ecke = 0.009                                   # Rundung der Chipecken (für den Abstand)
    def abstand_fuss(x, y, hx=CB / 2, hy=CH / 2):
        """Abstand eines Punkts (in der Chipebene) vom gerundeten Rechteck des Chips, 0 innen"""
        qx = abs(x) - (hx - r_ecke); qy = abs(y) - (hy - r_ecke)
        return max(0.0, math.hypot(max(qx, 0), max(qy, 0)) - r_ecke)

    # Schlitz schneiden
    def vorn(p, tiefe=0.03):
        return abs(tu(p)[2]) < tiefe
    # Taschenbeutel: Kopie der Vorderseite unter dem Schlitz, 3 mm nach innen, dunkel (sieht man durch die Öffnung)
    bmb = bmesh.new(); vmap = {}
    for f in bm.faces:
        c = f.calc_center_median(); a_, b_, h_ = tu(c)
        if abs(a_) < L / 2 + 0.01 and -CH * 0.9 < b_ < 0.004 and vorn(c):
            vs_ = []
            for v in f.verts:
                if v.index not in vmap: vmap[v.index] = bmb.verts.new(v.co - n * 0.003)
                vs_.append(vmap[v.index])
            try: bmb.faces.new(vs_)
            except ValueError: pass
    beutel_me = bpy.data.meshes.new('beutel'); bmb.to_mesh(beutel_me); bmb.free()
    def kreuzt(f):
        bs = [tu(v.co)[1] for v in f.verts]
        return min(bs) < 1e-5 and max(bs) > -1e-5 and all(abs(tu(v.co)[0]) < L / 2 + 0.01 and vorn(v.co) for v in f.verts)
    geom_f = [f for f in bm.faces if kreuzt(f)]
    res = bmesh.ops.bisect_plane(bm, geom=list({v for f in geom_f for v in f.verts}) + list({e for f in geom_f for e in f.edges}) + geom_f,
                                 plane_co=P, plane_no=u, dist=1e-7)
    # alle Kanten auf der Schnittlinie, deren zwei Flächen auf verschiedenen Seiten liegen (auch schon vorhandene)
    def auf_linie(e):
        if not all(abs(tu(v.co)[0]) <= L / 2 and abs(tu(v.co)[1]) < 2e-5 and vorn(v.co) for v in e.verts): return False
        if len(e.link_faces) != 2: return False
        s = [tu(f.calc_center_median())[1] for f in e.link_faces]
        return s[0] * s[1] < 0
    cut = [e for e in bm.edges if auf_linie(e)]
    bmesh.ops.split_edges(bm, edges=cut)
    quer_f = [f for f in bm.faces if min(tu(v.co)[1] for v in f.verts) < -1e-4 and max(tu(v.co)[1] for v in f.verts) > 1e-4 and all(abs(tu(v.co)[0]) < L / 2 and vorn(v.co) for v in f.verts)]
    print('UEBER SCHLITZ', len(quer_f))
    bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    def seite(v):
        s = sum(tu(f.calc_center_median())[1] for f in v.link_faces)
        return 1 if s > 0 else -1
    kante_unten, kante_oben = [], []
    geschnitten = {v for e in cut for v in e.verts}
    for v in bm.verts:
        a_, b_, h_ = tu(v.co)
        if abs(b_) < 1e-4 and abs(a_) <= L / 2 + 1e-4 and vorn(v.co) and (v.is_boundary):
            (kante_oben if seite(v) > 0 else kante_unten).append(v)
    print('SCHLITZ', len(cut), 'Kanten', len(kante_oben), len(kante_unten))

    # Stoff verformen
    WOELB = T.get('woelbung', 0.032)              # Breite des Auslaufs der Wölbung
    vor_ziel = CT + T.get('luft', 0.0025)
    hx, hy = CB / 2, CH / 2
    # (Start x, Start y, Richtung x, Richtung y, Länge, Höhe) im Chiprahmen
    FALTEN = [(-hx + 0.004, -hy + 0.006, -0.8, -0.75, 0.05, 0.0022), (hx - 0.004, -hy + 0.006, 0.8, -0.75, 0.05, 0.0022),
              (-hx + 0.002, -hy * 0.2, -1.0, -0.35, 0.045, 0.0016), (hx - 0.002, -hy * 0.2, 1.0, -0.35, 0.045, 0.0016),
              (-hx * 0.3, -hy - 0.002, -0.15, -1.0, 0.03, 0.0012)] if T.get('falten', True) else []
    for v in bm.verts:
        a_, b_, h_ = tu(v.co)
        if abs(a_) > L / 2 + 0.08 or abs(b_) > CH + 0.08 or not vorn(v.co, 0.05): continue
        unten = b_ < -1e-4 or (abs(b_) <= 1e-4 and (v in kante_unten or (not v.is_boundary and seite(v) < 0 and abs(a_) < L / 2)))
        x, y, z = chiplokal(v.co)
        if unten:
            # untere Lippe legt sich über den Chip: über dem Chip straff, danach weich auslaufend
            d = abstand_fuss(x, y)
            f = (1 - smooth(0, WOELB, d)) ** 1.3
            jetzt = z + CT / 2                       # Höhe über der Chiprückseite
            if f > 0 and vor_ziel > jetzt:
                v.co += cn * ((vor_ziel - jetzt) * f)
            # Zugfalten: von den unteren Chipecken schräg nach außen unten, und seitlich am Schlitz entlang
            falte = 0.0
            for (x0, y0, wx, wy, lang, hoch) in FALTEN:
                ax, ay = x - x0, y - y0
                ln = math.hypot(wx, wy); dx, dy = wx / ln, wy / ln
                s_ = ax * dx + ay * dy; q_ = -ax * dy + ay * dx
                if 0 < s_ < lang:
                    falte += hoch * math.exp(-(q_ / 0.0032) ** 2) * math.sin(math.pi * s_ / lang) ** 0.8
            if falte: v.co += cn * falte
            # Lippe am Schlitz entlang leicht offen halten (Zug durch den Chip), läuft zu den Enden aus
            if abs(b_) <= 0.012:
                offen = (1 - smooth(CB / 2, L / 2, abs(a_))) * (1 - smooth(0, 0.012, -b_)) * T.get('lippe', 0.004)
                v.co += cn * offen
        else:
            # obere Hälfte: Puffs unter dem Chip eindrücken (Chip liegt auf), weicher Rand
            d = abstand_fuss(x, y)
            erlaubt = -CT / 2 - 0.0008 + d * 0.55 + (d * d) * 8
            if z > erlaubt:
                v.co -= cn * (z - erlaubt)
    bm.normal_update()
    bm.to_mesh(me); me.update()
    kante_unten = [v.index for v in kante_unten]; kante_oben = [v.index for v in kante_oben]
    bm.free()

    # andere Teile im Bereich (zweite Stofflage, Futter) ebenfalls aus dem Chip schieben
    for o in netze:
        if o is aussen: continue
        me2 = o.data; geaendert = False
        for v in me2.vertices:
            a_, b_, h_ = tu(v.co)
            if abs(a_) > 0.12 or abs(b_) > 0.12 or abs(h_) > 0.05: continue
            x, y, z = chiplokal(v.co)
            d = abstand_fuss(x, y)
            erlaubt = -CT / 2 - 0.002 + d * 0.55 + (d * d) * 8
            if z > erlaubt and b_ > -CH:
                v.co -= cn * (z - erlaubt); geaendert = True
        if geaendert: me2.update()
        # hinter der Öffnung liegende Lagen (Rückseite des Stoffs, Futter) ausschneiden, dort sieht man den Beutel
        weg = [p.index for p in me2.polygons
               if (lambda c: abs(c[0]) < L / 2 + 0.004 and -CH * 0.85 < c[1] < 0.008 and abs(c[2]) < 0.035)(tu(o.matrix_world @ p.center))]
        if weg:
            bm2 = bmesh.new(); bm2.from_mesh(me2); bm2.faces.ensure_lookup_table()
            bmesh.ops.delete(bm2, geom=[bm2.faces[i] for i in weg], context='FACES')
            bm2.to_mesh(me2); bm2.free(); me2.update()
            print('AUSGESCHNITTEN', o.name, len(weg))

    # Stoffdicke (damit die Lippe eine Kante hat)
    so = aussen.modifiers.new('dicke', 'SOLIDIFY'); so.show_render = so.show_viewport = T.get('stoffdicke', 0.0015) > 0; so.thickness = T.get('stoffdicke', 0.0015); so.offset = -1; so.use_rim = True
    so.use_even_offset = False; so.use_quality_normals = True

    # Reißverschluss: Band und Zähne an beiden Kanten
    me = aussen.data; _bm = bmesh.new(); _bm.from_mesh(me); bvh = BVHTree.FromBMesh(_bm)
    zmat = bpy.data.materials.new('reissverschluss'); zmat.use_nodes = True
    zb = zmat.node_tree.nodes['Principled BSDF']; zb.inputs['Base Color'].default_value = lin(E.get('zipfarbe', '#15171c'))
    zb.inputs['Roughness'].default_value = 0.5; zb.inputs['Coat Weight'].default_value = 0.08
    bmat = bpy.data.materials.new('band'); bmat.use_nodes = True
    bb = bmat.node_tree.nodes['Principled BSDF']; bb.inputs['Base Color'].default_value = lin(E.get('bandfarbe', '#1a1d24'))
    bb.inputs['Roughness'].default_value = 0.8
    STICHE = []
    def kante(indices, richtung):
        """richtung +1: Band liegt oberhalb (obere Kante), -1: unterhalb"""
        roh = sorted((me.vertices[i].co.copy() for i in indices), key=lambda p: tu(p)[0])
        # in 3-mm-Fächern mitteln, dann glätten (die geschnittenen Punkte liegen unregelmäßig)
        faecher = {}
        for p in roh: faecher.setdefault(int(math.floor(tu(p)[0] / 0.003)), []).append(p)
        ps = [sum(v, Vector()) / len(v) for k_, v in sorted(faecher.items())]
        for _ in range(3):
            ps = [ps[0]] + [(ps[i - 1] + ps[i] * 2 + ps[i + 1]) / 4 for i in range(1, len(ps) - 1)] + [ps[-1]]
        # gleichmäßig neu abtasten
        acc = [0.0]
        for i in range(1, len(ps)): acc.append(acc[-1] + (ps[i] - ps[i - 1]).length)
        def bei(s):
            for i in range(1, len(ps)):
                if acc[i] >= s:
                    f = (s - acc[i - 1]) / max(1e-9, acc[i] - acc[i - 1]); return ps[i - 1].lerp(ps[i], f)
            return ps[-1]
        teil = T.get('zahn_teilung', 0.0017); anz = int(acc[-1] / teil)
        bmz = bmesh.new(); bmb = bmesh.new()
        reihe = []
        for i in range(anz + 1):
            s = min(acc[-1], i * teil); p = bei(s)
            q = bei(min(acc[-1], s + 0.001)) - bei(max(0.0, s - 0.001)); q = q.normalized() if q.length > 0 else t
            loc, nn, _, _ = bvh.find_nearest(p); nn = nn if nn.dot(n) > 0 else -nn
            # Richtung quer auf der Fläche, weg vom Schlitz
            quer = nn.cross(q).normalized()
            if quer.dot(u) * richtung < 0: quer = -quer
            reihe.append([p, q, nn, quer])
        for _ in range(4):
            nns = [r_[2] for r_ in reihe]
            for i in range(1, len(reihe) - 1): reihe[i][2] = (nns[i - 1] + nns[i] * 2 + nns[i + 1]).normalized()
        for r_ in reihe:
            r_[3] = r_[2].cross(r_[1]).normalized()
            if r_[3].dot(u) * richtung < 0: r_[3] = -r_[3]
        # Band: 5 mm breit, liegt außen auf, mit einer Steppnaht 3,8 mm vom Rand
        vs = []; naht = []
        BR = T.get('bandbreite', 0.005)
        for (p, q, nn, quer) in reihe:
            a1 = p + nn * 0.0004 - quer * 0.0008
            l2, n2, _, _ = bvh.find_nearest(p + quer * BR); n2 = n2 if n2.dot(n) > 0 else -n2
            a2 = l2 + n2 * 0.0004
            l3, n3, _, _ = bvh.find_nearest(p + quer * (BR + 0.0025)); n3 = n3 if n3.dot(n) > 0 else -n3
            naht.append((l3 + n3 * 0.0002, n3))
            vs.append((bmb.verts.new(a1), bmb.verts.new(a2)))
        for i in range(len(vs) - 1):
            f_ = bmb.faces.new((vs[i][0], vs[i + 1][0], vs[i + 1][1], vs[i][1])); f_.normal_update()
            if f_.normal.dot(reihe[i][2]) < 0: f_.normal_flip()
        bms = bmesh.new()
        for i in range(0, len(naht) - 2, 3):
            a_p, a_n = naht[i]; b_p, _ = naht[i + 2]
            ri_ = (b_p - a_p); lg = ri_.length
            if lg < 1e-5: continue
            ri_ = ri_ / lg; qq = a_n.cross(ri_).normalized()
            m = Matrix((ri_, qq, a_n)).transposed(); mi = (a_p + b_p) / 2
            r = bmesh.ops.create_cube(bms, size=1.0)
            for v in r['verts']: v.co = mi + m @ Vector((v.co.x * lg * 0.85, v.co.y * 0.0005, v.co.z * 0.0005))
        STICHE.append(bms)
        # Zähne: kleine abgerundete Quader, ragen 2,2 mm in die Öffnung
        for i, (p, q, nn, quer) in enumerate(reihe):
            m = Matrix((q, -quer, nn)).transposed()
            mitte = p + nn * 0.0007 - quer * 0.0005
            r = bmesh.ops.create_cube(bmz, size=1.0)
            for v in r['verts']:
                v.co = mitte + m @ Vector((v.co.x * 0.00125, v.co.y * 0.0024, v.co.z * 0.0011))
        return bmz, bmb
    for nm, idx, ri in (('zaehne_oben', kante_oben, 1), ('zaehne_unten', kante_unten, -1)):
        if len(idx) < 2: continue
        bz, bb_ = kante(idx, ri)
        for teilname, bmx, mat in ((nm, bz, zmat), (nm.replace('zaehne', 'band'), bb_, bmat)):
            mm_ = bpy.data.meshes.new(teilname); bmx.to_mesh(mm_); bmx.free()
            ob = bpy.data.objects.new(teilname, mm_); sc.collection.objects.link(ob); ob.data.materials.append(mat)
            ob.parent = halter
            if 'band' in teilname:
                s2 = ob.modifiers.new('d', 'SOLIDIFY'); s2.thickness = 0.0007; s2.offset = 1
            bv = ob.modifiers.new('b', 'BEVEL') if 'zaehne' in teilname else None
            if bv: bv.width = 0.0004; bv.segments = 3
    nmat = bpy.data.materials.new('naht'); nmat.use_nodes = True
    nb = nmat.node_tree.nodes['Principled BSDF']; nb.inputs['Base Color'].default_value = lin(E.get('nahtfarbe', '#2b375c')); nb.inputs['Roughness'].default_value = 0.8
    for i, bms in enumerate(STICHE):
        mm_ = bpy.data.meshes.new('naht'); bms.to_mesh(mm_); bms.free()
        ob = bpy.data.objects.new('naht%d' % i, mm_); sc.collection.objects.link(ob); ob.data.materials.append(nmat); ob.parent = halter
    # Schieber am inneren Ende
    ende = min((me.vertices[i].co for i in kante_unten), key=lambda p: tu(p)[0] * (1 if T['x'] > 0 else -1))
    # Teile in echten Maßen bauen (Fase in Metern, nicht über eine Skalierung verzerrt)
    def teil(name, bmx, ort, achsen, fase, stufen):
        mm_ = bpy.data.meshes.new(name); bmx.to_mesh(mm_); bmx.free(); mm_.shade_smooth()
        ob = bpy.data.objects.new(name, mm_); sc.collection.objects.link(ob)
        ob.matrix_world = Matrix.Translation(ort) @ achsen.to_4x4()
        ob.data.materials.append(zmat); ob.parent = halter; ob.matrix_parent_inverse = Matrix.Identity(4)
        bv = ob.modifiers.new('b', 'BEVEL'); bv.width = fase; bv.segments = stufen; bv.limit_method = 'ANGLE'
        ob.modifiers.new('w', 'WEIGHTED_NORMAL').keep_sharp = False
        return ob
    innen = -1 if T['x'] > 0 else 1                  # Richtung von der Öffnung weg (in t)
    # Schieber: flacher Körper, zur Öffnung hin schmaler (lokal: x entlang t, y quer = u, z = Höhe über dem Stoff)
    bs = bmesh.new(); bmesh.ops.create_cube(bs, size=1.0)
    for v in bs.verts:
        x, y, z = v.co
        schmal = 0.72 if x * innen < 0 else 1.0     # Spitze zeigt in den Schlitz
        v.co = Vector((x * 0.012, y * 0.0075 * schmal, (z + 0.5) * 0.0042 * (0.8 if z > 0 and x * innen < 0 else 1.0)))
    teil('schieber', bs, ende + n * 0.0004, Matrix((t, u, n)).transposed(), 0.0011, 4)
    # Zuglasche: Stadionform, unten etwas breiter, hängt vom Schieber nach unten und liegt leicht schräg auf dem Stoff
    bl = bmesh.new(); ring = []
    for i in range(48):
        a_ = 2 * math.pi * i / 48; x, y = math.cos(a_), math.sin(a_)
        hw = 0.0029 if y > 0 else 0.0036
        ring.append((x * hw, (y * hw) + (0.0 if y > 0 else -0.016)))
    for hz in (0.0, 0.0017):
        vs_ = [bl.verts.new((x, y, hz)) for (x, y) in ring]
        if hz == 0.0: unten_ = vs_
        else: oben_ = vs_
    bl.faces.new(unten_[::-1]); bl.faces.new(oben_)
    for i in range(48):
        j = (i + 1) % 48; bl.faces.new((unten_[i], unten_[j], oben_[j], oben_[i]))
    kipp_l = math.radians(10)
    ul = (u * math.cos(kipp_l) - n * math.sin(kipp_l)).normalized(); nl = t.cross(ul).normalized()
    if nl.dot(n) < 0: nl = -nl
    xl = ul.cross(nl).normalized()
    la = teil('lasche', bl, ende + n * 0.0032 - u * 0.0012, Matrix((xl, ul, nl)).transposed(), 0.0006, 3)
    # Griffmulde in der Lasche (wie bei einer gummierten Zuglasche), per Boolean vor der Fase
    bc_ = bmesh.new(); bmesh.ops.create_cube(bc_, size=1.0)
    for v in bc_.verts: v.co = Vector((v.co.x * 0.0026, -0.0105 + v.co.y * 0.0095, 0.0019 + v.co.z * 0.0011))
    mc_ = bpy.data.meshes.new('mulde'); bc_.to_mesh(mc_); bc_.free()
    mulde = bpy.data.objects.new('mulde', mc_); sc.collection.objects.link(mulde); mulde.parent = la; mulde.hide_render = True; mulde.display_type = 'WIRE'
    bo_ = la.modifiers.new('mulde', 'BOOLEAN'); bo_.operation = 'DIFFERENCE'; bo_.object = mulde; bo_.solver = 'EXACT'
    with bpy.context.temp_override(object=la): bpy.ops.object.modifier_move_to_index(modifier='mulde', index=0)
    # Innenseite der Tasche: dunkler Beutel hinter der Öffnung
    beutel = bpy.data.objects.new('beutel', beutel_me); sc.collection.objects.link(beutel); beutel_me.shade_smooth()
    bm_ = bpy.data.materials.new('beutel'); bm_.use_nodes = True
    bm_.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = lin('#0b0d12')
    bm_.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.9
    beutel.data.materials.append(bm_); beutel.parent = halter; beutel.matrix_parent_inverse = Matrix.Identity(4)

    # Chip setzen
    chip.matrix_world = Matrix.Translation(C) @ (R @ Z.GRUND).to_4x4() @ Matrix.Diagonal((MM, MM, MM, 1))
    chip.parent = halter; chip.matrix_parent_inverse = Matrix.Identity(4)
    S_TASCHE = dict(P=P, n=n, t=t, u=u)
else:
    for o in chip_objs: o.hide_render = True
    chip.hide_render = True

halter.rotation_euler = (0, 0, -DREH); bpy.context.view_layer.update()
# Innenleben wie bei der unsichtbaren Puppe: dunkler Kern im Rumpf, damit kleine Spalten (Bund, Achsel) nicht durchsichtig sind
if H.get('kern'):
    k_ = H['kern']   # [Mitte y, Halbachse x, Halbachse y, z unten, z oben] in Jackenkoordinaten
    bk = bmesh.new()
    r_ = bmesh.ops.create_cone(bk, cap_ends=True, segments=64, radius1=1.0, radius2=1.0, depth=1.0)
    for v in bk.verts: v.co = Vector((v.co.x * k_[1], k_[0] + v.co.y * k_[2], k_[3] + (v.co.z + 0.5) * (k_[4] - k_[3])))
    km = bpy.data.meshes.new('kern'); bk.to_mesh(km); bk.free()
    ko_ = bpy.data.objects.new('kern', km); sc.collection.objects.link(ko_); ko_.parent = halter
    mk = bpy.data.materials.new('kern'); mk.use_nodes = True
    mk.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = lin('#0c0f16')
    mk.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.9
    km.materials.append(mk)
# Nahaufnahme in hoher Auflösung: die übrigen Teile ebenfalls glätten, sonst sieht man Facetten an Ärmel und Steppung
for o in netze:
    if H.get('glatt') and o is not globals().get('aussen'):   # die Vorderseite mit der Tasche ist schon unterteilt
        m_ = o.modifiers.new('glatt', 'SUBSURF'); m_.levels = 0; m_.render_levels = H['glatt']
for o in bpy.data.objects:
    if any(o.name.startswith(p) for p in E.get('debug_aus', [])): o.hide_render = True
    if E.get('debug_nur') and o.type == 'MESH' and o.name.startswith('Object_') and o.name not in E['debug_nur']: o.hide_render = True

# ---------------------------------------------------------------- Licht, Welt, Boden, Kamera
def licht(name, ort, ziel, kraft, b, h, farbe=(1, 1, 1)):
    d = bpy.data.lights.new(name, 'AREA'); d.shape = 'RECTANGLE'; d.size = b; d.size_y = h; d.energy = kraft; d.color = farbe
    o = bpy.data.objects.new(name, d); sc.collection.objects.link(o)
    o.location = ort; o.rotation_euler = (Vector(ziel) - Vector(ort)).to_track_quat('-Z', 'Y').to_euler(); return o
mitte = Vector(((jmn[0] + jmx[0]) / 2, (jmn[1] + jmx[1]) / 2, (jmn[2] + jmx[2]) / 2))
L_ = E.get('licht', 1.0)
if HELD:
    # Produktfoto draußen: weiches, leicht kühles Tageslicht von links oben, zwei Kantenlichter von hinten (Steppung und
    # linke Silhouette lesen sich), bläulicher Aufheller von rechts vorn, Welt als schwacher Himmel
    HL = H.get('licht', 1.0)
    licht('haupt', mitte + Vector((-1.7, -1.9, 1.6)), mitte, 1500 * HL, 1.8, 1.8, (0.97, 0.985, 1.0))
    licht('kante_links', mitte + Vector((-1.5, 1.7, 0.9)), mitte, 1300 * HL * H.get('kante', 1.0) * H.get('kante_l', 1.0), 0.5, 1.8, (0.9, 0.95, 1.0))
    licht('kante_rechts', mitte + Vector((1.6, 1.5, 1.2)), mitte, 700 * HL * H.get('kante', 1.0), 0.5, 1.8, (0.92, 0.96, 1.0))
    licht('aufheller', mitte + Vector((1.9, -2.0, 0.2)), mitte, 420 * HL * H.get('aufheller', 0.5), 2.2, 2.2, (0.78, 0.86, 1.0))
    licht('streif', mitte + Vector((-0.4, -1.2, 2.2)), mitte, 260 * HL, 2.4, 0.6, (0.97, 0.98, 1.0))
else:
  licht('haupt', mitte + Vector((-1.9, -2.0, 1.7)), mitte, 1500 * L_, 1.6, 1.6, (1.0, 0.985, 0.96))
  licht('kante', mitte + Vector((1.7, 1.6, 1.1)), mitte, 1100 * L_, 0.5, 1.6, (0.92, 0.96, 1.0))
  licht('kante2', mitte + Vector((-1.6, 1.8, 0.6)), mitte, 380 * L_, 0.5, 1.4, (0.95, 0.97, 1.0))
  licht('aufheller', mitte + Vector((1.8, -2.2, 0.1)), mitte, E.get('aufheller', 0.5) * 420 * L_, 2.0, 2.0)
  licht('boden', mitte + Vector((0.0, -1.4, -1.4)), mitte, 120 * L_, 2.0, 1.0)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.74, 0.82, 0.95, 1) if H else (0.82, 0.85, 0.9, 1)
w.node_tree.nodes['Background'].inputs['Strength'].default_value = H.get('welt', E.get('welt', 0.12))
if H.get('hdri'):
    # mitgelieferte Umgebung aus Blender (datafiles/studiolights/world) für natürliche Spiegelungen, kühl getönt
    wt = w.node_tree; bg = wt.nodes['Background']
    hd = os.path.join(os.path.dirname(bpy.app.binary_path), '%d.%d' % bpy.app.version[:2], 'datafiles', 'studiolights', 'world', H['hdri'])
    env = wt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(hd)
    mp_ = wt.nodes.new('ShaderNodeMapping'); tc_ = wt.nodes.new('ShaderNodeTexCoord')
    mp_.inputs['Rotation'].default_value = (0, 0, math.radians(H.get('hdri_dreh', 0)))
    wt.links.new(tc_.outputs['Generated'], mp_.inputs['Vector']); wt.links.new(mp_.outputs[0], env.inputs['Vector'])
    sat = wt.nodes.new('ShaderNodeHueSaturation'); sat.inputs['Saturation'].default_value = H.get('hdri_saett', 0.35)
    wt.links.new(env.outputs['Color'], sat.inputs['Color'])
    mu_ = wt.nodes.new('ShaderNodeMix'); mu_.data_type = 'RGBA'; mu_.blend_type = 'MULTIPLY'; mu_.inputs['Factor'].default_value = 1.0
    wt.links.new(sat.outputs['Color'], mu_.inputs['A']); mu_.inputs['B'].default_value = (0.78, 0.88, 1.0, 1.0)
    wt.links.new(mu_.outputs['Result'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = H.get('hdri_kraft', 0.4)

if not HELD:
    bpy.ops.mesh.primitive_plane_add(size=8, location=(mitte.x, mitte.y, jmn[2] - E.get('boden_abstand', 0.012)))
    boden = bpy.context.active_object; boden.name = 'boden'; boden.is_shadow_catcher = True

cam = bpy.data.cameras.new('k'); ko = bpy.data.objects.new('kamera', cam); sc.collection.objects.link(ko); sc.camera = ko
cam.sensor_fit = 'VERTICAL'; cam.sensor_height = 24
if MODUS == 'nah':
    S = S_TASCHE; ziel = halter.matrix_world @ (S['P'] + S['n'] * 0.01)
    cam.lens = E.get('nah_brennweite', 100)
    richt = (halter.matrix_world.to_3x3() @ S['n']).normalized()
    richt = (richt + Vector((-0.35, 0, 0.35))).normalized() if False else (richt + Vector((0.0, 0, E.get('nah_hoehe', 0.32)))).normalized()
    ko.location = ziel + richt * E.get('nah_abstand', 0.8)
    ko.rotation_euler = (ziel - ko.location).to_track_quat('-Z', 'Y').to_euler()
    cam.dof.use_dof = True; cam.dof.focus_distance = (ziel - ko.location).length; cam.dof.aperture_fstop = E.get('nah_blende', 5.6)
    sc.render.resolution_x, sc.render.resolution_y = 1600, 2000
elif HELD:
    # Ziel ist die Chipmitte; Kamera waagrecht von vorn (die Jacke ist um 'dreh' gedreht), etwas über der Tasche.
    # Bildbreite auf Höhe des Chips = 'breite' m; der Chip landet per Shift bei ('links', 'oben') im Bild.
    ziel = chip.matrix_world.translation.copy()
    cam.lens = H.get('brennweite', 85)
    rx, ry = H.get('aufloesung', [2400, 3000])
    sc.render.resolution_x, sc.render.resolution_y = rx, ry
    hoehe_bild = H.get('breite', 0.36) * ry / rx
    d = hoehe_bild * cam.lens / cam.sensor_height
    seit = math.radians(H.get('seitlich', 0.0))
    ko.location = ziel + Vector((d * math.sin(seit), -d * math.cos(seit), d * math.tan(math.radians(H.get('erhoehung', 8)))))
    ko.rotation_euler = (ziel - ko.location).to_track_quat('-Z', 'Y').to_euler()
    # Shift zählt bei sensor_fit VERTICAL in Bildhöhen
    cam.shift_x = -(H.get('links', 0.55) - 0.5) * rx / ry
    cam.shift_y = (H.get('oben', 0.55) - 0.5)
    cam.dof.use_dof = True
    cam.dof.focus_distance = (ziel - ko.location).length + H.get('fokus_vor', 0.0)
    cam.dof.aperture_fstop = H.get('blende', 3.2); cam.dof.aperture_blades = 7; cam.dof.aperture_rotation = 0.3
    print('HELD Abstand', round(d, 3), 'Bildbreite', H.get('breite', 0.36))
else:
    cam.lens = E.get('brennweite', 85)
    ziel = Vector((mitte.x, mitte.y, mitte.z + E.get('kamera_ziel_z', 0.0)))
    hoehe = E.get('kamera_hoehe', 0.12)
    d = E.get('abstand', 3.0)
    ko.location = ziel + Vector((0, -d, d * hoehe))
    ko.rotation_euler = (ziel - ko.location).to_track_quat('-Z', 'Y').to_euler()
    ko.location += Vector((0, 0, 0))
    sc.render.resolution_x, sc.render.resolution_y = (1600, 2000) if MODUS == 'ganz' else (800, 1000)
    cam.shift_y = E.get('shift_y', 0.0); cam.shift_x = E.get('shift_x', 0.0)

sc.render.engine = 'CYCLES'
pr = bpy.context.preferences.addons['cycles'].preferences
try:
    pr.compute_device_type = 'OPTIX'; pr.get_devices()
    for dv in pr.devices: dv.use = dv.type == 'OPTIX'
    sc.cycles.device = 'GPU'
except Exception as e:
    print('GPU?', e)
sc.cycles.samples = PROBEN; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.01
sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPTIX' if sc.cycles.device == 'GPU' else 'OPENIMAGEDENOISE'
sc.cycles.max_bounces = 10
if HELD:
    sc.cycles.adaptive_threshold = H.get('schwelle', 0.005)
    sc.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; sc.cycles.denoising_prefilter = 'ACCURATE'
sc.render.film_transparent = True
sc.render.resolution_percentage = PROZENT
if len(argv) > 5:
    # Ausschnitt zum Prüfen in voller Größe: x0,y0,x1,y1 als Anteil des Bildes, von oben links
    x0, y0, x1, y1 = map(float, argv[5].split(','))
    sc.render.use_border = True; sc.render.use_crop_to_border = True
    sc.render.border_min_x, sc.render.border_max_x = x0, x1; sc.render.border_min_y, sc.render.border_max_y = 1 - y1, 1 - y0
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.image_settings.color_depth = '8'
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = E.get('look', 'AgX - Base Contrast')
sc.view_settings.exposure = E.get('belichtung', 0.0)
sc.render.filepath = AUS
if E.get('blend'): bpy.ops.wm.save_as_mainfile(filepath=E['blend'])
bpy.ops.render.render(write_still=True)
print('FERTIG', AUS)
if HELD:
    # Lage des Chips im Bild (für das Einpassen auf der Website)
    from bpy_extras.object_utils import world_to_camera_view
    rx = sc.render.resolution_x * PROZENT // 100; ry = sc.render.resolution_y * PROZENT // 100
    qs = [world_to_camera_view(sc, ko, o.matrix_world @ Vector(c)) for o in cm if not o.hide_render for c in o.bound_box]
    xs = [q.x * rx for q in qs]; ys = [(1 - q.y) * ry for q in qs]
    print('CHIP_PX', round(min(xs)), round(min(ys)), round(max(xs)), round(max(ys)), 'Bild', rx, ry)
