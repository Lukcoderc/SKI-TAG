# Runde 170: aus den Bildern von `verkaufsautomat.py ... heben` (h00.png …, Chip vor dem Automaten, Automat als
# Schattenfänger) und `HSTUDIO=1 ... heben` (g00.png …, derselbe Weg im Studiolicht der Drehfolge) eine Folge machen:
# am Anfang genau wie der Chip im Fach, am Ende wie Bild 16 der Drehfolge. Jedes Bild wird auf seinen Inhalt
# zugeschnitten und als WebP gespeichert; die Rahmen (Pixel im 800 × 1000-Bild) kommen in rahmen.json.
#
# python3 heben_wandeln.py <render-ordner> <ziel-ordner>
import sys, json, os
import numpy as np
from PIL import Image

quelle, ziel = sys.argv[1], sys.argv[2]
os.makedirs(ziel, exist_ok=True)
lage = json.load(open(os.path.join(quelle, 'heben.json')))
n = len(lage['bilder'])

def glatt(t):
    t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)

rahmen = []
for i in range(n):
    s = i / (n - 1)
    w = glatt((s - 0.22) / 0.6)                 # Anteil Studiolicht
    a = np.asarray(Image.open(os.path.join(quelle, f'h{i:02d}.png')).convert('RGBA')).astype(np.float32) / 255
    b = np.asarray(Image.open(os.path.join(quelle, f'g{i:02d}.png')).convert('RGBA')).astype(np.float32) / 255
    # vormultipliziert mischen, damit die Kanten sauber bleiben
    pa, pb = a[..., :3] * a[..., 3:], b[..., :3] * b[..., 3:]
    al = a[..., 3:] * (1 - w) + b[..., 3:] * w
    farbe = (pa * (1 - w) + pb * w) / np.maximum(al, 1e-6)
    bild = np.concatenate([np.clip(farbe, 0, 1), al], axis=2)
    im = Image.fromarray((bild * 255 + 0.5).astype(np.uint8), 'RGBA')
    # ganz schwache Reste des Schattenfängers weg (unter 2 % Deckung), dann zuschneiden
    al8 = np.asarray(im)[..., 3]
    ys, xs = np.where(al8 > 5)
    x0, y0, x1, y1 = int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1
    x0, y0 = max(0, x0 - 2), max(0, y0 - 2); x1, y1 = min(im.width, x1 + 2), min(im.height, y1 + 2)
    im.crop((x0, y0, x1, y1)).save(os.path.join(ziel, f'{i:02d}.webp'), 'WEBP', quality=86, method=6, alpha_quality=90)
    rahmen.append([x0, y0, x1 - x0, y1 - y0])
json.dump({'groesse': [800, 1000], 'rahmen': rahmen, 'chip_ende': lage['bilder'][-1]['rahmen'],
           'quelle': 'Website/werkzeuge/blender/verkaufsautomat.py (heben) und heben_wandeln.py, Runde 170'},
          open(os.path.join(ziel, 'rahmen.json'), 'w'))
print(n, 'Bilder', rahmen[0], rahmen[-1])
