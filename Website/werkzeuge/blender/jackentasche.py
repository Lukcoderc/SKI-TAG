# Runde 170 (Luki: „oben wie bei Die App ein schönes Bild und rechts eine Jackentasche, wo der SkiTag drinnen ist“):
# Nahaufnahme einer Skijacke (Hardshell), der Chip steckt in der offenen Brusttasche und schaut zur Hälfte heraus.
# Die Jacke füllt das ganze Bild; die Seite zeigt es als Karte rechts neben dem Titel.
#
# python jackentasche.py -- <ordner mit szene.py> <chip.glb> <ausgabe.png> [breite] [hoehe] [proben]
# Umgebung: FARBE, SONNE, HIMMEL, SCHNEE, DREH, HOCH, ABST, LINSE, BLENDE, SCHRITT, CDREH, VOR, FALTEN
import sys, os, math, json
argv = sys.argv[sys.argv.index('--') + 1:]
sys.path.insert(0, argv[0])
import bpy, bmesh, szene as Z
import numpy as np
from mathutils import Vector, Matrix

glb, aus = argv[1], argv[2]
B = int(argv[3]) if len(argv) > 3 else 1000
H = int(argv[4]) if len(argv) > 4 else 1250
PROBEN = int(argv[5]) if len(argv) > 5 else 64
E = os.environ.get
lin = Z.lin
rng = np.random.default_rng(int(E('SAAT', '11')))

Z.aufbauen(glb, (B, H), PROBEN)
Z.ruhelage(); Z.oeffnen(0)
sc = Z.S['sc']; dreh = Z.S['dreh']
for n in ('haupt', 'streif', 'kante', 'kante2', 'softbox', 'streifen'):
    o = bpy.data.objects.get(n)
    if o: bpy.data.objects.remove(o, do_unlink=True)

# ------------------------------------------------------------------ Maße (mm)
R = 300.0                 # Rundung der Brust
L = 74.0                  # halbe Länge des Reißverschlusses der Tasche
SZ = 0.0                  # Mitte der Öffnung entlang der Brust
SM = -128.0               # Hauptreißverschluss der Jacke (links im Bild)
CW, CH, CT = 23.0, 33.0, 9.6
NEIG = math.radians(8)
ZC = 9.0                  # Mitte des Chips über der Öffnung
CS = -8.0                 # Chip etwas links der Mitte der Öffnung
DC = -CT - float(E('VOR', '-1.5'))
def glatt(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)

# ------------------------------------------------------------------ Materialien
def knoten(m): return m.node_tree.nodes, m.node_tree.links

def mathe(N, Lk):
    def mth(op, a, b=None):
        n = N.new('ShaderNodeMath'); n.operation = op
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: Lk.new(v, n.inputs[i])
        return n.outputs[0]
    return mth

def stoff(name, farbe, rau=0.62, beschichtet=0.0, linie=False):
    """Hardshell-Oberstoff: feines Ripstop-Gitter, Knitter wie zerknülltes Papier, leichte Farbschwankung"""
    m = bpy.data.materials.new(name); m.use_nodes = True; N, Lk = knoten(m); I = Z.bsdf(m).inputs; mth = mathe(N, Lk)
    I['Roughness'].default_value = rau; I['Specular IOR Level'].default_value = 0.45
    I['Sheen Weight'].default_value = float(E('SHEEN', '0.15')); I['Sheen Roughness'].default_value = 0.5
    I['Coat Weight'].default_value = beschichtet; I['Coat Roughness'].default_value = 0.28
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'sz'
    sep = N.new('ShaderNodeSeparateXYZ'); Lk.new(at.outputs['Vector'], sep.inputs[0])
    # Knitterlinien: Kanten eines verzerrten Voronoi-Musters, wie bei getragenem Hardshell
    verz = N.new('ShaderNodeTexNoise'); verz.inputs['Scale'].default_value = 0.035; verz.inputs['Detail'].default_value = 3
    Lk.new(at.outputs['Vector'], verz.inputs['Vector'])
    vv = N.new('ShaderNodeVectorMath'); vv.operation = 'MULTIPLY_ADD'
    Lk.new(verz.outputs['Color'], vv.inputs[0]); vv.inputs[1].default_value = (9, 9, 9); Lk.new(at.outputs['Vector'], vv.inputs[2])
    vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 0.075
    Lk.new(vv.outputs[0], vo.inputs['Vector'])
    knick = N.new('ShaderNodeMapRange'); knick.inputs['From Min'].default_value = 0.0; knick.inputs['From Max'].default_value = 0.09
    Lk.new(vo.outputs['Distance'], knick.inputs['Value'])
    vo2 = N.new('ShaderNodeTexVoronoi'); vo2.feature = 'DISTANCE_TO_EDGE'; vo2.inputs['Scale'].default_value = 0.17
    Lk.new(vv.outputs[0], vo2.inputs['Vector'])
    knick2 = N.new('ShaderNodeMapRange'); knick2.inputs['From Min'].default_value = 0.0; knick2.inputs['From Max'].default_value = 0.12
    Lk.new(vo2.outputs['Distance'], knick2.inputs['Value'])
    # Ripstop: dünne Verstärkungsfäden alle 4,2 mm
    def rip(k):
        s = mth('SINE', mth('MULTIPLY', sep.outputs[k], 2 * math.pi / 4.2))
        r = N.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value = 0.93; r.inputs['From Max'].default_value = 1.0
        Lk.new(s, r.inputs['Value']); return r.outputs['Result']
    gitter = mth('MAXIMUM', rip('X'), rip('Y'))
    fein = N.new('ShaderNodeTexNoise'); fein.inputs['Scale'].default_value = 0.6; fein.inputs['Detail'].default_value = 6
    Lk.new(at.outputs['Vector'], fein.inputs['Vector'])
    hoehe = mth('ADD', mth('MULTIPLY', knick.outputs['Result'], 0.55), mth('MULTIPLY', knick2.outputs['Result'], 0.3))
    hoehe = mth('ADD', hoehe, mth('ADD', mth('MULTIPLY', gitter, 0.05), mth('MULTIPLY', fein.outputs['Fac'], 0.12)))
    # Steppnähte links und rechts vom Hauptreißverschluss: kurze Stiche, 3,4 mm lang
    abst_n = mth('ABSOLUTE', mth('SUBTRACT', mth('ABSOLUTE', mth('SUBTRACT', sep.outputs['X'], SM)), 12.5))
    stich = mth('MULTIPLY', mth('LESS_THAN', abst_n, 0.32), mth('GREATER_THAN', mth('SINE', mth('MULTIPLY', sep.outputs['Y'], 2 * math.pi / 3.4)), -0.35))
    hoehe = mth('ADD', hoehe, mth('MULTIPLY', stich, 0.5))
    bu = N.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = float(E('KNITTER', '0.14')); bu.inputs['Distance'].default_value = 0.5
    Lk.new(hoehe, bu.inputs['Height']); Lk.new(bu.outputs['Normal'], I['Normal'])
    if beschichtet: Lk.new(bu.outputs['Normal'], I['Coat Normal'])
    # Farbe: großflächig leicht wolkig, in den Knickstellen etwas heller (abgeriebene Beschichtung)
    grob = N.new('ShaderNodeTexNoise'); grob.inputs['Scale'].default_value = 0.012; Lk.new(at.outputs['Vector'], grob.inputs['Vector'])
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; Lk.new(mth('MULTIPLY', grob.outputs['Fac'], 0.7), mx.inputs['Factor'])
    mx.inputs['A'].default_value = lin(farbe); mx.inputs['B'].default_value = tuple(c * 0.82 for c in lin(farbe)[:3]) + (1,)
    hell = N.new('ShaderNodeMix'); hell.data_type = 'RGBA'
    Lk.new(mth('MULTIPLY', mth('SUBTRACT', 1.0, knick.outputs['Result']), 0.12), hell.inputs['Factor'])
    Lk.new(mx.outputs['Result'], hell.inputs['A']); hell.inputs['B'].default_value = tuple(min(1, c * 1.6 + 0.01) for c in lin(farbe)[:3]) + (1,)
    fs = N.new('ShaderNodeMix'); fs.data_type = 'RGBA'; Lk.new(mth('MULTIPLY', stich, 0.5), fs.inputs['Factor'])
    Lk.new(hell.outputs['Result'], fs.inputs['A']); fs.inputs['B'].default_value = tuple(min(1, c * 1.9 + 0.01) for c in lin(farbe)[:3]) + (1,)
    farb = fs.outputs['Result']
    if linie:
        # verschweißter Hauptreißverschluss: in der Mitte die feine Fuge zwischen den Zähnen
        fuge = mth('LESS_THAN', mth('ABSOLUTE', mth('SUBTRACT', sep.outputs['X'], SM)), 0.35)
        f2 = N.new('ShaderNodeMix'); f2.data_type = 'RGBA'; Lk.new(fuge, f2.inputs['Factor'])
        Lk.new(farb, f2.inputs['A']); f2.inputs['B'].default_value = lin('#05070c'); farb = f2.outputs['Result']
    Lk.new(farb, I['Base Color'])
    return m

def glatt_mat(name, farbe, rau, metall=0.0, spek=0.5, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; I = Z.bsdf(m).inputs
    I['Base Color'].default_value = lin(farbe); I['Roughness'].default_value = rau; I['Metallic'].default_value = metall
    I['Specular IOR Level'].default_value = spek; I['Coat Weight'].default_value = coat; I['Coat Roughness'].default_value = 0.2
    return m

FARBE = E('FARBE', '#131c35')
def dunkler(h, f):
    c = [int(h.lstrip('#')[i:i+2], 16) for i in (0, 2, 4)]; return '#%02x%02x%02x' % tuple(int(x * f) for x in c)
JACKE = stoff('stoff', FARBE)
BAND = stoff('band', dunkler(FARBE, 0.9), 0.38, 0.55)         # laminierter, wasserdichter Reißverschluss
HAUPT = stoff('haupt_rv', dunkler(FARBE, 0.88), 0.36, 0.6, True)
KANTE = glatt_mat('kante', dunkler(FARBE, 0.55), 0.7, 0, 0.3)
SPIRALE = glatt_mat('spirale', '#14171d', 0.32, 0, 0.6, 0.3)
FUTTER = stoff('futter', '#0c0e13', 0.9)
SCHIEBER = glatt_mat('schieber', '#2b3038', 0.3, 0.9)
GUMMI = glatt_mat('gummi', '#121722', 0.55, 0, 0.4)
KORDEL = glatt_mat('kordel', '#1a1f2b', 0.8, 0, 0.3)

# ------------------------------------------------------------------ Fläche der Jacke
S0, S1, Z0, Z1, ST = -175.0, 150.0, -170.0, 150.0, float(E('SCHRITT', '0.6'))
ss = np.arange(S0, S1 + 0.01, ST); zs = np.arange(Z0, Z1 + 0.01, ST)
nx, nz = len(ss), len(zs); j0 = int(round(-Z0 / ST))
SS, ZZ = np.meshgrid(ss, zs)
s_, z_ = SS.ravel(), ZZ.ravel()
zip_spalte = np.abs(ss - SZ) <= L
dup = {}; extra = []
for i in np.where(zip_spalte)[0]:
    dup[i] = nx * nz + len(extra); extra.append(j0 * nx + i)
def idx(j, i, oben):
    if j == j0 and oben and i in dup: return dup[i]
    return j * nx + i
faces = []; fm = []
for j in range(nz - 1):
    mz = zs[j] + ST / 2
    for i in range(nx - 1):
        oben = j >= j0
        faces.append((idx(j, i, oben), idx(j, i + 1, oben), idx(j + 1, i + 1, oben), idx(j + 1, i, oben)))
        ms = ss[i] + ST / 2
        if abs(mz) < 5.0 and abs(ms - SZ) < L + 2.5: fm.append(1)
        elif abs(ms - SM) < 6.0: fm.append(2)
        else: fm.append(0)
S_all = np.concatenate([s_, s_[extra]]); Z_all = np.concatenate([z_, z_[extra]])
OBEN = np.zeros(len(S_all), bool); OBEN[nx * nz:] = True
OBEN[:nx * nz] = z_ > 0

def falte(s, z, ps, pz, w, lang, breit, tief, scharf=2.0):
    dx, dz2 = math.cos(w), math.sin(w)
    rs, rz = s - ps, z - pz; ent = rs * dx + rz * dz2; quer = -rs * dz2 + rz * dx
    return tief * np.exp(-np.abs(quer / breit) ** scharf) * (1 - glatt(np.abs(ent) / lang))

def tiefe():
    """Tiefe d (+ = in den Körper) und Verschiebung dz für jeden Punkt"""
    s, z = S_all, Z_all
    d = z * z / (2 * 700.0)
    # der Hauptreißverschluss: zwei Stoffbahnen stoßen aneinander, der Streifen liegt etwas tiefer und ist steifer
    d += 1.1 * np.exp(-((s - SM) / 7.0) ** 2) - 0.5 * np.exp(-((s - SM) / 2.2) ** 2)
    d += 0.9 * np.exp(-((s - SM - 9) / 2.0) ** 2) + 0.9 * np.exp(-((s - SM + 9) / 2.0) ** 2)   # Nahtkanten
    d += np.exp(-((s - SM) / 16.0) ** 2) * 0.8 * np.sin(z / 23.0 + 0.7)
    # große, weiche Falten des getragenen Stoffs (Hardshell knickt eher, als dass er wellt)
    kf = float(E('FALTEN', '1.0'))
    for ps, pz, w, lang, breit, tief in [(-70, 95, 0.35, 110, 9, 2.2), (60, 105, -0.25, 120, 11, -1.6), (95, 60, 0.9, 70, 7, 1.4),
                                          (-95, -80, -0.5, 90, 10, 1.8), (75, -95, 0.4, 110, 12, -1.5), (-30, -130, 0.1, 100, 8, 1.2),
                                          (120, -20, 1.35, 60, 8, 1.1), (-105, 30, 1.2, 55, 6, 0.9), (20, 135, 0.05, 90, 7, -1.0)]:
        d += kf * falte(s, z, ps, pz, w, lang, breit, tief, 1.6)
    for _ in range(18):
        a = rng.uniform(0, math.pi); lam = rng.uniform(14, 45); ph = rng.uniform(0, 6.3)
        d += float(E('WELLEN', '0.45')) * rng.uniform(0.04, 0.12) * np.sin(2 * math.pi * (s * math.cos(a) + z * math.sin(a)) / lam + ph)
    # am Reißverschluss bleibt der Stoff glatt und gespannt
    glatt_zip = glatt((np.abs(z) - 6) / 18) + (1 - glatt((np.abs(z) - 6) / 18)) * glatt((np.abs(s - SZ) - L - 4) / 14)
    d = d * (0.35 + 0.65 * glatt_zip)
    dz = np.zeros_like(d)
    # ---- Chip in der Tasche
    sr = s - SZ - CS
    zu, zo = ZC - CH, ZC + CH
    hinten = DC + CT - (z - ZC) * math.tan(NEIG)
    vorne = DC - CT - (z - ZC) * math.tan(NEIG)
    unten = ~OBEN
    # unten liegt der Stoff vor dem Chip und zeichnet seine Form weich nach
    dxr = np.maximum(np.abs(sr) - (CW - 5), 0); dzr = np.maximum(np.maximum(zu + 6 - z, z - 0), 0)
    ab = np.hypot(dxr / float(E('SEITE', '30')), dzr / float(E('UNTEN', '42')))
    hub = np.exp(-2.6 * ab * ab) * (1 - glatt(ab - 1.2))
    ziel = vorne - 1.1 + 0.2 * d
    d = np.where(unten, d * (1 - hub) + np.minimum(d, ziel) * hub, d)
    # das Gewicht des Chips zieht den Stoff: Falten von den Enden der Öffnung schräg hinunter zum Chip
    for sg in (-1, 1):
        ex, ez = SZ + sg * (L - 6), -3.0
        cx, cz = SZ + CS + sg * (CW - 2), zu + 4
        w = math.atan2(cz - ez, cx - ex); lang = math.hypot(cx - ex, cz - ez) / 2
        d += np.where(unten, -0.9 * falte(s, z, (ex + cx) / 2, (ez + cz) / 2, w, lang, 3.2, 1.0, 2.0), 0)
        d += np.where(unten, 0.5 * falte(s, z, (ex + cx) / 2 + sg * 2, (ez + cz) / 2 - 6, w, lang * 0.8, 3.0, 1.0, 2.0), 0)
    # unter dem Chip läuft eine weiche Falte quer
    d += np.where(unten, falte(s, z, SZ + CS, zu - 7, 0.0, CW + 10, 4.0, 0.9, 2.0), 0)
    # die untere Lippe hängt neben dem Chip etwas durch, die Öffnung klafft ein wenig
    quer = 1 - glatt((np.abs(sr) - CW) / 30)
    endnah = glatt((L - np.abs(s - SZ)) / 18)
    dz -= np.where(unten, (1.4 * quer + 0.5 * endnah) * np.exp(z / 5.0), 0)
    d = np.where(unten, d - (1.3 * quer) * np.exp(z / 5.0), d)
    # oben: der Chip lehnt an der oberen Lippe und drückt sie zurück
    dxo = np.maximum(np.abs(sr) - (CW - 3), 0); dzo = np.maximum(np.maximum(0 - z, z - (zo - 6)), 0)
    abo = np.hypot(dxo / 18.0, dzo / 16.0)
    ho = glatt(1 - abo); ho = ho * ho * (3 - 2 * ho)
    d = np.where(OBEN, d * (1 - ho) + np.maximum(d, hinten + 1.6) * ho, d)
    dz += np.where(OBEN, (0.9 * quer + 0.3 * endnah) * np.exp(-z / 5.0), 0)
    return d, dz

def bauen():
    d, dz = tiefe()
    phi = S_all / R
    x = R * np.sin(phi) + d * -np.sin(phi)
    y = R * (1 - np.cos(phi)) + d * np.cos(phi)
    z = Z_all + dz
    co = np.stack([x, y, z], 1)
    me = bpy.data.meshes.new('jacke'); me.from_pydata(co.tolist(), [], faces); me.update()
    me.polygons.foreach_set('material_index', fm)
    a = me.attributes.new('sz', 'FLOAT_VECTOR', 'POINT')
    a.data.foreach_set('vector', np.stack([S_all, Z_all, np.zeros_like(S_all)], 1).ravel())
    for mt in (JACKE, BAND, HAUPT, KANTE): me.materials.append(mt)
    o = bpy.data.objects.new('jacke', me); sc.collection.objects.link(o)
    me.shade_smooth()
    so = o.modifiers.new('dicke', 'SOLIDIFY'); so.thickness = 1.3; so.offset = 1.0; so.use_even_offset = True
    so.material_offset_rim = 3; so.use_rim = True
    return o, co, d

JO, CO, DD = bauen()

def auf_flaeche(s, dd, z):
    phi = s / R
    return Vector((R * math.sin(phi) - dd * math.sin(phi), R * (1 - math.cos(phi)) + dd * math.cos(phi), z))

# Futter hinter der Öffnung
me = bpy.data.meshes.new('futter')
ecken = [auf_flaeche(SZ - L, 6, -40), auf_flaeche(SZ + L, 6, -40), auf_flaeche(SZ + L, 6, 30), auf_flaeche(SZ - L, 6, 30)]
me.from_pydata([tuple(e) for e in ecken], [], [(0, 1, 2, 3)])
fo = bpy.data.objects.new('futter', me); sc.collection.objects.link(fo); me.materials.append(FUTTER)
me.attributes.new('sz', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', [SZ - L, -40, 0, SZ + L, -40, 0, SZ + L, 30, 0, SZ - L, 30, 0])

# Zähne an beiden Lippen (sichtbar nur, wo die Öffnung aufklafft)
def lippe(oben):
    ids = [dup[i] for i in sorted(dup)] if oben else [j0 * nx + i for i in sorted(dup)]
    return CO[ids], S_all[ids]
bm = bmesh.new()
for oben in (False, True):
    pts, sv = lippe(oben)
    for p, s in zip(pts, sv):
        if abs(s - SZ) > L - 1: continue
        if (s - SZ + (0.0 if oben else 0.45)) % 0.9 > 0.3: continue
        phi = s / R; nrm = Vector((-math.sin(phi), math.cos(phi), 0))
        r = bmesh.ops.create_cube(bm, size=1.0)
        c = Vector(p) + nrm * 1.2 + Vector((0, 0, 0.15 if not oben else -0.15))
        for v in r['verts']:
            v.co = c + Vector((v.co.x * 0.45, v.co.y * 1.1, v.co.z * 0.9))
me = bpy.data.meshes.new('zaehne'); bm.to_mesh(me); bm.free()
zo_ = bpy.data.objects.new('zaehne', me); sc.collection.objects.link(zo_); me.materials.append(SPIRALE)
bv = zo_.modifiers.new('rund', 'BEVEL'); bv.width = 0.15; bv.segments = 2

def klotz(name, gr, mat, fase):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * gr[0], v.co.y * gr[1], v.co.z * gr[2]))
    bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=fase, segments=5, affect='EDGES')
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.shade_smooth()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); me.materials.append(mat); return o

# Schieber am rechten Ende, daran eine Kordel mit Gummigriff (wie an Skijacken üblich)
xs_ = SZ + L - 4
i_s = int(round((xs_ - S0) / ST)); d_s = float(DD[j0 * nx + i_s])
rot = Matrix.Rotation(xs_ / R, 4, 'Z')
sch = klotz('schieber', (9, 3.6, 8), SCHIEBER, 1.5)
sch.matrix_world = Matrix.Translation(auf_flaeche(xs_, d_s - 2.0, 0)) @ rot
kurve = bpy.data.curves.new('kordel', 'CURVE'); kurve.dimensions = '3D'; kurve.bevel_depth = 0.85; kurve.bevel_resolution = 3
sp = kurve.splines.new('BEZIER'); pk = [(-1.6, -3.0, -2), (-2.4, -5.5, -14), (0.6, -6.0, -22), (2.6, -5.0, -12), (1.6, -3.0, -2)]
sp.bezier_points.add(len(pk) - 1)
for bp, q in zip(sp.bezier_points, pk):
    bp.co = q; bp.handle_left_type = bp.handle_right_type = 'AUTO'
ko = bpy.data.objects.new('kordel', kurve); sc.collection.objects.link(ko); kurve.materials.append(KORDEL)
ko.matrix_world = Matrix.Translation(auf_flaeche(xs_, d_s, 0)) @ rot @ Matrix.Rotation(0.1, 4, 'Y')
griff = klotz('griff', (5.2, 4.6, 13), GUMMI, 2.1)
griff.matrix_world = Matrix.Translation(auf_flaeche(xs_ + 1.2, d_s - 6.2, -24)) @ rot @ Matrix.Rotation(0.1, 4, 'Y') @ Matrix.Rotation(-0.25, 4, 'X')

# Gummizieher oben am Hauptreißverschluss
i_m = int(round((SM - S0) / ST)); jz = int(round((118 - Z0) / ST)); d_m = float(DD[jz * nx + i_m])
rot_m = Matrix.Rotation(SM / R, 4, 'Z')
sm = klotz('schieber_m', (9, 3.6, 10), SCHIEBER, 1.6)
sm.matrix_world = Matrix.Translation(auf_flaeche(SM, d_m - 2.2, 118)) @ rot_m
zm = klotz('zieher_m', (7, 2.6, 26), GUMMI, 1.3)
zm.matrix_world = Matrix.Translation(auf_flaeche(SM + 0.5, d_m - 4.6, 101)) @ rot_m @ Matrix.Rotation(-0.08, 4, 'Y') @ Matrix.Rotation(-0.2, 4, 'X')

# ------------------------------------------------------------------ Wassertropfen (geschmolzener Schnee perlt ab)
WASSER = bpy.data.materials.new('wasser'); WASSER.use_nodes = True; I = Z.bsdf(WASSER).inputs
I['Base Color'].default_value = (1, 1, 1, 1); I['Roughness'].default_value = 0.0; I['IOR'].default_value = 1.33
I['Transmission Weight'].default_value = 1.0
def punkt(s, z):
    i = int(round((s - S0) / ST)); j = int(round((z - Z0) / ST))
    i = min(max(i, 1), nx - 2); j = min(max(j, 1), nz - 2)
    p = Vector(CO[j * nx + i]); a = Vector(CO[j * nx + i + 1]) - Vector(CO[j * nx + i - 1]); b = Vector(CO[(j + 1) * nx + i]) - Vector(CO[(j - 1) * nx + i])
    n = b.cross(a).normalized()
    if n.y > 0: n = -n
    return p, n
bm = bmesh.new(); anz = 0
for _ in range(int(E('TROPFEN', '260'))):
    s = rng.uniform(S0 + 5, S1 - 5); z = rng.uniform(Z0 + 5, Z1 - 5)
    if abs(s - SZ - CS) < CW + 10 and -CH - 10 + ZC < z < ZC + CH + 6: continue      # nicht auf dem Chip-Buckel
    if abs(z) < 7 and abs(s - SZ) < L + 6: continue
    r = math.exp(rng.uniform(math.log(0.22), math.log(1.5)))
    p, n = punkt(s, z)
    g = bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=8, radius=1.0)
    q = n.to_track_quat('Z', 'Y').to_matrix()
    for v in g['verts']:
        lo = Vector((v.co.x * r * rng.uniform(0.9, 1.1), v.co.y * r, max(v.co.z, -0.2) * r * 0.62))
        v.co = p + q @ lo + n * 1.25   # Solidify legt den Stoff 1,3 mm nach außen
    anz += 1
me = bpy.data.meshes.new('tropfen'); bm.to_mesh(me); bm.free(); me.shade_smooth()
tr = bpy.data.objects.new('tropfen', me); sc.collection.objects.link(tr); me.materials.append(WASSER)
print('tropfen', anz)

# ------------------------------------------------------------------ Chip
Z.pose(NEIG, float(E('CDREH', '-0.10')), 0.02)
m = dreh.matrix_world.copy()
m.translation = auf_flaeche(SZ + CS, DC, ZC)
dreh.matrix_world = m
bpy.context.view_layer.update()

# ------------------------------------------------------------------ Licht: Sonne von links oben, Himmel, Schnee
w = bpy.data.worlds.new('himmel'); sc.world = w; w.use_nodes = True; N = w.node_tree.nodes; Lk = w.node_tree.links; N.clear()
out = N.new('ShaderNodeOutputWorld'); bg = N.new('ShaderNodeBackground'); sky = N.new('ShaderNodeTexSky')
try:
    sky.sky_type = 'MULTIPLE_SCATTERING'
except Exception: pass
try:
    sky.sun_elevation = math.radians(26); sky.sun_rotation = math.radians(215); sky.altitude = 2000; sky.sun_disc = False
except Exception: pass
Lk.new(sky.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = float(E('HIMMEL', '0.3'))
Lk.new(bg.outputs[0], out.inputs[0])
sd = bpy.data.lights.new('sonne', 'SUN'); sd.energy = float(E('SONNE', '6')); sd.angle = math.radians(float(E('SONNWINKEL', '3')))
sd.color = (1.0, 0.94, 0.86)
so_ = bpy.data.objects.new('sonne', sd); sc.collection.objects.link(so_)
richt_s = Vector((float(E('SX', '-0.8')), float(E('SY', '-0.75')), float(E('SZH', '0.7'))))
so_.rotation_euler = (-richt_s).to_track_quat('-Z', 'Y').to_euler()
def flaeche(name, ort, ziel, kraft, b, h, farbe):
    d = bpy.data.lights.new(name, 'AREA'); d.shape = 'RECTANGLE'; d.size = b; d.size_y = h; d.energy = kraft; d.color = farbe
    o = bpy.data.objects.new(name, d); sc.collection.objects.link(o); o.location = ort
    o.rotation_euler = (Vector(ziel) - Vector(ort)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False
    return o
flaeche('schnee', (60, -500, -520), (0, 0, 0), float(E('SCHNEE', '5e6')), 1200, 800, (0.9, 0.94, 1.0))
flaeche('aufhell', (700, -450, 200), (0, 0, 0), float(E('AUFHELL', '1.5e6')), 600, 600, (0.92, 0.95, 1.0))

# ------------------------------------------------------------------ Kamera
cam = Z.S['kamera']
ziel = auf_flaeche(SZ + CS + float(E('ZS', '-8')), DC - CT, ZC + float(E('ZZ', '-10')))
dreh_k, hoch_k = math.radians(float(E('DREH', '14'))), math.radians(float(E('HOCH', '12')))
abst, linse = float(E('ABST', '420')), float(E('LINSE', '70'))
richt = Vector((math.sin(dreh_k) * math.cos(hoch_k), -math.cos(dreh_k) * math.cos(hoch_k), math.sin(hoch_k)))
cam.location = ziel + richt * abst
cam.rotation_euler = (ziel - cam.location).to_track_quat('-Z', 'Y').to_euler()
cam.data.lens = linse; cam.data.sensor_width = 36; cam.data.sensor_fit = 'AUTO'
cam.data.clip_start = 10; cam.data.clip_end = 5000
fokus = auf_flaeche(SZ + CS, DC - CT, ZC + 10)
cam.data.dof.use_dof = True; cam.data.dof.focus_distance = (fokus - cam.location).length; cam.data.dof.aperture_fstop = float(E('BLENDE', '4'))
sc.render.film_transparent = False
try:
    sc.view_settings.look = E('LOOK', 'AgX - Medium High Contrast')
except Exception: pass
bpy.context.view_layer.update()
pk = Z.projizieren(tuple(auf_flaeche(SZ + CS, DC - CT, ZC)))
json.dump({'chip': [round(pk[0], 4), round(pk[1], 4)], 'groesse': [B, H]}, open(os.path.splitext(aus)[0] + '.json', 'w'))
Z.rendern(aus)
print('fertig', pk)
