# Runde 170 (Luki: „eine krasse 3D-Aufnahme, wo es sich so dreht, nicht einfach ein 3D-Zoom“): der Flug des Chips
# vom Automaten hinunter zu „Probiere den Tag aus“ als Renderfolge. Der Chip dreht sich dabei einmal ganz um sich selbst
# und neigt sich, sodass man Rückseite, Seiten und Oberkante sieht. Die Kamera fährt dabei von der Blickrichtung und dem
# Abstand der Automaten-Kamera (blick.json aus `verkaufsautomat.py ... heben` mit HNUR=lage) zur Kamera der Drehfolge
# (270 mm, gerade von vorne); die Brennweite wächst mit dem Abstand, darum bleibt der Chip im Bild gleich groß.
# Bild 0 ist damit genau das letzte Bild des Herausnehmens, das letzte Bild genau Bild 16 der Drehfolge.
#
# python flug.py -- <dieser Ordner> chip.glb <blick.json> <ausgabe> [bilder] [proben] [nur]
# Danach: jedes PNG auf 900 × 900 verkleinern (Lanczos) und als WebP (Qualität 86, Alpha 90) nach
# site/assets/media/flug/000.webp … 095.webp legen. Auf 4 Kernen etwa 18 s je Bild (1000 px, 32 Proben).
import sys, os, json, math
argv = sys.argv[sys.argv.index('--') + 1:]
sys.path.insert(0, argv[0])
import bpy, szene as Z
from mathutils import Vector

glb, blickdatei, aus = argv[1], argv[2], argv[3]
N = int(argv[4]) if len(argv) > 4 else 96
PROBEN = int(argv[5]) if len(argv) > 5 else 32
NUR = [int(k) for k in argv[6].split(',')] if len(argv) > 6 else None
os.makedirs(aus, exist_ok=True)
B = json.load(open(blickdatei))
V0 = Vector(B['blick']).normalized(); V1 = Vector((0, 1, 0))
D0, D1 = B['abstand'], 270.0

Z.aufbauen(glb, (1000, 1000), PROBEN)
if os.environ.get('GERAET'):
    cp = bpy.context.preferences.addons['cycles'].preferences
    cp.compute_device_type = os.environ['GERAET']; cp.get_devices()
    for d in cp.devices: d.use = d.type != 'CPU'
    bpy.context.scene.cycles.device = 'GPU'
Z.ruhelage(); Z.oeffnen(0)
cam = Z.S['kamera']

def glatt5(t):
    t = max(0.0, min(1.0, t)); return t * t * t * (t * (6 * t - 15) + 10)

def stellung(s):
    e = glatt5(s)
    x = 0.08 + 0.5 * math.sin(math.pi * e)        # Neigung: in der Mitte kippt die Oberkante zu dir
    y = -0.08 + 2 * math.pi * e                    # einmal ganz herum
    z = 0.12 * math.sin(2 * math.pi * e)           # leichtes Rollen
    Z.pose(x, y, z)
    k = glatt5(s / 0.85)                           # die Kamera ist etwas früher am Ziel
    v = V0.slerp(V1, k) if hasattr(V0, 'slerp') else (V0 * (1 - k) + V1 * k).normalized()
    d = math.exp(math.log(D0) * (1 - k) + math.log(D1) * k)
    cam.location = -v.normalized() * d
    cam.rotation_euler = (Vector((0, 0, 0)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = 105.0 * d / 270.0
    cam.data.clip_start = d * 0.2; cam.data.clip_end = d * 4
    bpy.context.view_layer.update()

reihe = NUR if NUR is not None else range(N)
for i in reihe:
    stellung(i / (N - 1))
    pfad = f'{aus}/{i:03d}.png'
    if os.path.exists(pfad) and os.environ.get('WEITER') == '1': continue
    Z.rendern(pfad)
json.dump({'n': N, 'blick': B, 'quelle': 'Website/werkzeuge/blender/flug.py'}, open(f'{aus}/flug.json', 'w'), indent=1)
