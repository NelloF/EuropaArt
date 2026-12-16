#!/usr/bin/env python3
"""Prepara un'immagine (es. generata da ChatGPT) per il gioco: toglie lo sfondo chiaro, ritaglia, scala e la
posiziona nella tela giusta (stessa geometria delle icone generate da make_city_icons.py).
Uso: art_process.py input.png tipo nome [cartella_repo_arte]
  tipo: capital | city | town | bhouse | bhouse2 (chiesa grande, tela doppia 512x900)
  nome: nome file senza .png (es. capital_Firenze, city_FR, town_FR, casa_Roma_0)
Scrive <cartella_repo_arte>/<icons|bhouses>/<nome>.png (default: ./out)."""
import sys, os
import math
from PIL import Image, ImageDraw, ImageFilter
import numpy as np

SPEC = {  # tela W,H ; centro esagono cx,cy ; raggio esagono R ; cartella
    'capital': (320, 384, 160, 230, 140, 'icons'),
    'city': (224, 256, 112, 154, 100, 'icons'),
    'town': (192, 224, 96, 134, 85, 'icons'),
    'bhouse': (256, 450, 128, 300, 140, 'bhouses'),
    'bhouse2': (512, 900, 256, 600, 280, 'bhouses'),
    'bblock': (256, 450, 128, 300, 140, 'bhouses'),   # isolato: blocco di case che riempie tutto l'esagono (base sul vertice basso)   # chiesa grande (occupa 3 esagoni in battaglia): stessa geometria, risoluzione doppia
}

def remove_bg(im, tol=34):
    im = im.convert('RGBA'); a = np.array(im)
    if a[..., 3].min() < 250:                      # gia' trasparente
        a[..., 3] = np.where(a[..., 3] < 16, 0, a[..., 3])   # toglie il rumore quasi invisibile che allarga il ritaglio (e rimpicciolisce l'oggetto)
        return Image.fromarray(a)
    rgb = a[..., :3].astype(int); h, w = rgb.shape[:2]
    bg = np.median(np.concatenate([rgb[0, :], rgb[-1, :], rgb[:, 0], rgb[:, -1]]), axis=0)
    near = (np.abs(rgb - bg).sum(axis=2) < tol * 3)
    # flood fill dai bordi sulle sole zone simili allo sfondo
    seen = np.zeros((h, w), bool); st = [(0, i) for i in range(w)] + [(h - 1, i) for i in range(w)] + [(i, 0) for i in range(h)] + [(i, w - 1) for i in range(h)]
    st = [p for p in st if near[p]]
    while st:
        y, x = st.pop()
        if seen[y, x] or not near[y, x]: continue
        seen[y, x] = True
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and not seen[ny, nx] and near[ny, nx]: st.append((ny, nx))
    alpha = np.where(seen, 0, 255).astype(np.uint8)
    al = Image.fromarray(alpha).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(.8))   # toglie l'alone chiaro sul bordo
    a[..., 3] = np.array(al); return Image.fromarray(a)

def process(src, kind, name, out='out', bb=None):
    """bb: ritaglio da usare al posto di quello automatico (serve per le varianti stagionali: stessa posizione/scala della versione base)."""
    W, H, cx, cy, R, folder = SPEC[kind]
    im = remove_bg(Image.open(src)); bb = bb or im.getbbox(); im = im.crop(bb)
    if kind == 'bblock':   # isolato: l'IA disegna in isometria 2:1 (lati a 26,6 gradi), la tessera ha i lati a 30 gradi: allungo in verticale di tan30/tan26,6 = 1,155 perche' le facciate siano parallele ai lati dell'esagono
        im = im.resize((im.width, round(im.height * 1.1547)), Image.LANCZOS)
    hexw = 2 * R * .866
    s = hexw / im.width
    if kind in ('bhouse', 'bhouse2', 'bblock'):
        # case delle battaglie: NESSUN taglio a esagono. La casa resta intera, scalata alla larghezza dell'esagono (o meno se troppo alta),
        # centrata e con la base appoggiata nella parte bassa dell'esagono (a cy + 0.55 R, dove l'esagono e' ancora largo quanto la casa).
        base_y = round(cy + R * (.97 if kind == 'bblock' else .55)); maxh = base_y - 4
        if im.height * s > maxh: s = maxh / im.height
        im = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)
        c = Image.new('RGBA', (W, H), (0, 0, 0, 0)); c.alpha_composite(im, (round(cx - im.width / 2), base_y - im.height))
        d = os.path.join(out, folder); os.makedirs(d, exist_ok=True); p = os.path.join(d, name + '.png'); c.save(p); return p
    maxh = cy + R - 4                                  # dalla cima della tela alla punta bassa dell'esagono
    if im.height * s > maxh: s = maxh / im.height
    im = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)
    c = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    c.alpha_composite(im, (round(cx - im.width / 2), round(cy + R - im.height)))
    # taglia sul bordo dell'esagono (come le icone delle citta'): sopra il centro resta solo la striscia alla larghezza dell'esagono
    m = Image.new('L', (W * 4, H * 4), 0); md = ImageDraw.Draw(m)
    md.rectangle([int((cx - R * .866) * 4), 0, int((cx + R * .866) * 4), cy * 4], fill=255)
    md.polygon([((cx + R * math.cos(math.radians(30 + 60 * k))) * 4, (cy + R * math.sin(math.radians(30 + 60 * k))) * 4) for k in range(6)], fill=255)
    from PIL import ImageChops
    c.putalpha(ImageChops.multiply(c.split()[3], m.resize((W, H), Image.LANCZOS)))
    d = os.path.join(out, folder); os.makedirs(d, exist_ok=True); p = os.path.join(d, name + '.png'); c.save(p); return p

if __name__ == '__main__':
    if len(sys.argv) < 4: print(__doc__); sys.exit(1)
    print(process(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else 'out'))
