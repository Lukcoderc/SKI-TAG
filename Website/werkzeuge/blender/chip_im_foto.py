# Runde 170 (Luki: „das muss man mehr als Jacke erkennen“): der Chip für ein echtes Foto. Gerendert wird nur der Chip mit
# seinem Schatten auf der Jacke (Schattenfänger), freigestellt, im Licht des Fotos: Sonne von links vorne oben, blauer Himmel,
# Schnee von unten. chip_einsetzen.py setzt ihn danach in die Brusttasche des Fotos.
#
# python chip_im_foto.py -- <ordner mit szene.py> <chip.glb> <ausgabe.png> [groesse] [proben]
# Umgebung: GIER (Drehung nach links, Bogenmaß), NEIG (Oberkante nach vorne), ROLL, SX/SY/SZ (Richtung zur Sonne), SONNE, HIMMEL
import sys, os, math
argv = sys.argv[sys.argv.index('--') + 1:]
sys.path.insert(0, argv[0])
import bpy, szene as Z
from mathutils import Vector

glb, aus = argv[1], argv[2]
G = int(argv[3]) if len(argv) > 3 else 800
PROBEN = int(argv[4]) if len(argv) > 4 else 64
E = os.environ.get

Z.aufbauen(glb, (G, G), PROBEN)
Z.ruhelage(); Z.oeffnen(0)
sc = Z.S['sc']; dreh = Z.S['dreh']
for n in ('haupt', 'streif', 'kante', 'kante2', 'softbox', 'streifen'):
    o = bpy.data.objects.get(n)
    if o: bpy.data.objects.remove(o, do_unlink=True)

Z.pose(float(E('NEIG', '0.12')), float(E('GIER', '-0.5')), float(E('ROLL', '-0.1')))
bpy.context.view_layer.update()
CT = 9.6
# Jacke hinter dem Chip: eine Ebene parallel zur Rückseite, nur für den Schatten
rueck = dreh.matrix_world.to_3x3() @ Vector((0, 1, 0))      # Richtung von vorne nach hinten
me = bpy.data.meshes.new('jacke'); s = 140
me.from_pydata([(-s, 0, -s), (s, 0, -s), (s, 0, s), (-s, 0, s)], [], [(0, 1, 2, 3)])
ja = bpy.data.objects.new('jacke', me); sc.collection.objects.link(ja)
ja.rotation_euler = rueck.to_track_quat('Y', 'Z').to_euler()
ja.location = rueck * (CT + 0.6)
ja.is_shadow_catcher = True
m = bpy.data.materials.new('j'); m.use_nodes = True; Z.bsdf(m).inputs['Base Color'].default_value = (0.25, 0.27, 0.32, 1); me.materials.append(m)

# Licht wie im Foto
w = bpy.data.worlds.new('himmel'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.32, 0.5, 0.95, 1); bg.inputs[1].default_value = float(E('HIMMEL', '0.55'))
sd = bpy.data.lights.new('sonne', 'SUN'); sd.energy = float(E('SONNE', '7')); sd.angle = math.radians(0.6); sd.color = (1.0, 0.96, 0.9)
so = bpy.data.objects.new('sonne', sd); sc.collection.objects.link(so)
r = Vector((float(E('SX', '-0.75')), float(E('SY', '-0.6')), float(E('SZ', '0.55'))))
so.rotation_euler = (-r).to_track_quat('-Z', 'Y').to_euler()
d = bpy.data.lights.new('schnee', 'AREA'); d.size = 600; d.energy = float(E('SCHNEE', '1.2e6')); d.color = (0.85, 0.9, 1.0)
o = bpy.data.objects.new('schnee', d); sc.collection.objects.link(o); o.location = (0, -300, -400)
o.rotation_euler = (Vector((0, 0, 0)) - o.location).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False

cam = Z.S['kamera']; cam.location = (0, -2000, 0)
cam.rotation_euler = (Vector((0, 0, 0)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
cam.data.type = 'ORTHO'; cam.data.ortho_scale = 120
sc.render.film_transparent = True
sc.view_settings.look = 'AgX - Base Contrast' if False else sc.view_settings.look
Z.rendern(aus)
# Mitte des Chips im Bild (0..1) und Maßstab: 120 mm über die Bildbreite
print('fertig', Z.projizieren(tuple(Vector((0, 0, 0)))), 'plus_x', Z.projizieren((40, 0, 0)), 'front', tuple(round(v, 2) for v in dreh.matrix_world.to_3x3() @ Vector((0, -1, 0))))
