# Runde 170: setzt den gerenderten Chip (chip_im_foto.py) in die Brusttasche des Kopffotos der Chip-Seite
# (Unsplash kN2HazMml_w, Cenk Basbolat). Der Chip steckt hinter der Taschenklappe und schaut oben heraus; die Klappe
# verdeckt seine untere Hälfte. Dazu werden das Zeichen auf dem Brillenband und der Aufnäher am Ärmel entfernt.
#
# python3 chip_einsetzen.py <foto.jpg> <chip.png> <aus.png>   (Umgebung: X, Y = Mitte des Chips im Foto, MASS = Pixel je mm)
import sys, os, math
import numpy as np
import cv2
from PIL import Image, ImageFilter

foto, chip, aus = sys.argv[1:4]
E = os.environ.get
F = np.asarray(Image.open(foto).convert('RGB')).astype(np.float32) / 255
H, W, _ = F.shape

# ---- Zeichen auf dem Brillenband: flache graue Lasche, einfach ausfüllen
m = np.zeros((H, W), np.uint8)
cv2.rectangle(m, (2496, 850), (2564, 914), 255, -1)
F8 = (F * 255).astype(np.uint8)
F8 = cv2.inpaint(F8, m, 9, cv2.INPAINT_TELEA)

# ---- Aufnäher am Ärmel: Stoff von weiter oben am Ärmel darüberlegen, Rand weich
def flicken(ziel, quelle, groesse, weich):
    (x, y), (qx, qy), (b, h) = ziel, quelle, groesse
    stueck = F8[qy:qy + h, qx:qx + b].astype(np.float32)
    maske = np.zeros((h, b), np.float32); r = weich
    maske[r:h - r, r:b - r] = 1
    maske = cv2.GaussianBlur(maske, (0, 0), r / 2.2)[..., None]
    alt = F8[y:y + h, x:x + b].astype(np.float32)
    F8[y:y + h, x:x + b] = (alt * (1 - maske) + stueck * maske).astype(np.uint8)
flicken((3128, 2110), (3128, 1840), (230, 300), 26)
F = F8.astype(np.float32) / 255

# ---- Chip
C = Image.open(chip).convert('RGBA')
mass = float(E('MASS', '3.3'))                       # Pixel je mm im Foto
s = mass * 120 / C.width                             # das Renderbild zeigt 120 mm über die Breite
C = C.resize((round(C.width * s), round(C.height * s)), Image.LANCZOS)
c = np.asarray(C).astype(np.float32) / 255
# an das Foto anpassen: etwas weicher, eine Spur kühler, leichtes Korn wie im Foto
c[..., :3] = cv2.GaussianBlur(c[..., :3], (0, 0), float(E('WEICH', '0.7')))
c[..., :3] = c[..., :3] * np.array([0.96, 0.98, 1.04])
rng = np.random.default_rng(3)
c[..., :3] = np.clip(c[..., :3] + rng.normal(0, 0.012, c[..., :3].shape), 0, 1)
cx, cy = float(E('X', '2413')), float(E('Y', '2228'))
x0, y0 = round(cx - C.width / 2), round(cy - C.height / 2)
h, w = c.shape[:2]
# Naht der Klappe: Linie von (2183, 2193) nach (2593, 2278); darunter verdeckt die Klappe den Chip
ax, ay, bx, by = 2183, 2193, 2593, 2278
yy, xx = np.mgrid[y0:y0 + h, x0:x0 + w].astype(np.float32)
naht = ay + (xx - ax) * (by - ay) / (bx - ax) + float(E('NAHT', '4'))
sicht = np.clip((naht - yy) / 2.0 + 0.5, 0, 1)        # 1 über der Naht, 0 darunter, 2 px weicher Rand
a = c[..., 3] * sicht
bereich = F[y0:y0 + h, x0:x0 + w]
# Schlagschatten auf der Jacke: Sonne von links oben, der Schatten fällt nach rechts unten (wie beim Druckknopf im Foto)
dx, dy = round(float(E('SDX', '16')) * mass / 3.3), round(float(E('SDY', '9')) * mass / 3.3)
sch = np.zeros_like(c[..., 3]); sch[dy:, dx:] = c[:h - dy, :w - dx, 3]
sch = cv2.GaussianBlur(sch, (0, 0), float(E('SWEICH', '4')))
bereich[:] = bereich * (1 - float(E('SSTARK', '0.5')) * (sch * sicht)[..., None])
bereich[:] = bereich * (1 - a[..., None]) + c[..., :3] * a[..., None]
# die Klappe wird vom Chip dahinter ein wenig nach vorne gedrückt: unter der Naht ein weicher Schatten
schatten = np.clip((yy - naht) / 14, 0, 1) * np.exp(-np.clip(yy - naht, 0, None) / 26)
breit = c[..., 3].max(axis=0)[None, :]               # nur so breit wie der Chip
breit = cv2.GaussianBlur(breit.repeat(h, 0), (0, 0), 6)
bereich[:] = bereich * (1 - 0.32 * (schatten * breit)[..., None])
F[y0:y0 + h, x0:x0 + w] = bereich
Image.fromarray((np.clip(F, 0, 1) * 255 + 0.5).astype(np.uint8)).save(aus)
print('fertig', aus, (x0, y0, w, h))
