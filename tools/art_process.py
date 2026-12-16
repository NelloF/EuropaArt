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
    'bblock': (256, 450, 128, 300, 140, 'bhouses'),
    'bblockg': (256, 450, 128, 300, 140, 'bhouses'),   # isolato rifatto sulla guida: proporzioni gia' giuste, solo l'aggiustamento dell'angolo   # isolato: blocco di case che riempie tutto l'esagono (base sul vertice basso)   # chiesa grande (occupa 3 esagoni in battaglia): stessa geometria, risoluzione doppia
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

WALL_K = 2.0   # isolato: i muri (stessi piani e finestre) diventano alti WALL_K volte; i tetti restano uguali e salgono

def tall_walls(c, k):
    """Allunga solo la fascia dei muri: per ogni colonna, dalla base fino all'altezza dei muri della facciata davanti (stimata sulla colonna centrale
    come il 42% della sagoma), la fascia viene stirata di k in verticale; tutto quello che sta sopra (tetti) sale della stessa quantita' in ogni colonna, quindi non si deforma."""
    a = np.array(c); al = a[..., 3] > 100; Hc, Wd = al.shape
    cols = [x for x in range(Wd) if al[:, x].any()]
    if not cols: return c
    yb = {x: int(np.where(al[:, x])[0].max()) for x in cols}; yt = {x: int(np.where(al[:, x])[0].min()) for x in cols}
    mid = cols[len(cols) // 2]; hw = int(round((yb[mid] - yt[mid]) * .42)); add = int(round(hw * (k - 1)))
    out = np.zeros_like(a)
    for x in cols:
        b = yb[x]; top = max(0, b - hw); nt = top - add          # fascia dei muri: [top, b] -> [nt, b]
        if nt > 0: out[0:nt, x] = a[add:top, x]                 # tetti e tutto il resto sopra: spostati su di 'add'
        band = a[top:b + 1, x]; s0 = max(0, nt); nh = b + 1 - s0
        if len(band) > 1 and nh > 1:
            idx = np.clip(np.round(np.arange(nh) * (len(band) - 1) / (nh - 1)).astype(int), 0, len(band) - 1)
            out[s0:b + 1, x] = band[idx]
    return Image.fromarray(out)

def base_slope(im):
    """Pendenza media (dy/dx) dei due lati bassi del blocco: bordo inferiore della sagoma tra il 5% e il 25% della larghezza da ciascun lato."""
    a = np.array(im)[..., 3] > 100; xs = [x for x in range(a.shape[1]) if a[:, x].any()]
    if len(xs) < 20: return math.tan(math.radians(30))
    x0, x1 = xs[0], xs[-1]; w = x1 - x0; ys = {x: np.where(a[:, x])[0].max() for x in xs}
    L = [x for x in xs if x0 + .05 * w < x < x0 + .25 * w]; Rr = [x for x in xs if x1 - .25 * w < x < x1 - .05 * w]
    kl = np.polyfit(L, [ys[x] for x in L], 1)[0]; kr = -np.polyfit(Rr, [ys[x] for x in Rr], 1)[0]
    k = (kl + kr) / 2
    return k if k > .2 else math.tan(math.radians(30))

def fit_base(c, cx, cy, R, lift=None):
    """Isolato: l'IA non rispetta l'angolo dei lati (disegna le facciate piu' ripide o piu' piatte dei 30 gradi della tessera).
    Sposto ogni colonna di pixel in verticale (i muri restano verticali) in modo che la base del blocco segua esattamente i due lati bassi
    dell'esagono; la parte piatta davanti (la casa che taglia la punta) resta piatta e larga come l'ha disegnata l'IA."""
    a = np.array(c); al = a[..., 3] > 100; Wd = a.shape[1]
    cols = [x for x in range(Wd) if al[:, x].any()]
    if not cols: return c
    yb = np.full(Wd, -1.0)
    for x in cols: yb[x] = np.where(al[:, x])[0].max()
    ymax = yb.max(); flat = [x for x in cols if yb[x] >= ymax - 2]
    half = max(abs(min(flat) - cx), abs(max(flat) - cx)) if flat else 0
    t30 = math.tan(math.radians(30)); ycut = cy + R - half * t30
    if lift is None: lift = R * .08   # striscia d'erba visibile sotto il blocco
    out = np.zeros_like(a)
    for x in cols:
        yt = min(cy + R - abs(x - cx) * t30, ycut) - lift   # base voluta: lati bassi dell'esagono (alzata di 'lift' per lasciare un po' d'erba sotto), punta tagliata in piano
        dy = int(round(yt - yb[x]))
        if dy >= 0: out[dy:, x] = a[:a.shape[0] - dy, x]
        else: out[:dy, x] = a[-dy:, x]
    return Image.fromarray(out)

_SHEAR = {}
def shear_sides(im, key=None):
    """Isolato sulla guida: le due facciate laterali escono piu' ripide dei 30 gradi della tessera. Inclino (taglio verticale lineare)
    solo le due fasce laterali, a sinistra e a destra degli spigoli della casa davanti: le verticali restano verticali,
    le linee di gronda e di base diventano parallele ai lati bassi dell'esagono; la casa davanti non si tocca."""
    a = np.array(im); al = a[..., 3] > 100; Wd, Hd = a.shape[1], a.shape[0]
    if key is not None and key in _SHEAR: x0, x1, xl, xr, dl, dr = _SHEAR[key]   # variante stagionale (stesso ritaglio): stesso taglio della versione base
    else:
        cols = [x for x in range(Wd) if al[:, x].any()]
        if len(cols) < 20: return im
        yb = {x: np.where(al[:, x])[0].max() for x in cols}; x0, x1 = cols[0], cols[-1]; w = x1 - x0
        ymax = max(yb.values()); flat = [x for x in cols if yb[x] >= ymax - 3 and x0 + .25 * w < x < x1 - .25 * w]
        if not flat: return im
        xl, xr = min(flat), max(flat); t = math.tan(math.radians(30))
        def fit(xs):   # retta robusta: scarto le colonne fuori linea (gronde dei tetti piu' larghe dei muri, ai bordi)
            xs = list(xs)
            for _ in range(4):
                if len(xs) < 6: return None
                m, q = np.polyfit(xs, [yb[x] for x in xs], 1); r = [abs(yb[x] - (m * x + q)) for x in xs]
                keep = [x for x, e in zip(xs, r) if e < 6]
                if len(keep) == len(xs): break
                xs = keep
            return m
        L = [x for x in cols if xl - .6 * (xl - x0) < x < xl - .08 * (xl - x0)]; Rr = [x for x in cols if xr + .08 * (x1 - xr) < x < xr + .6 * (x1 - xr)]
        kl = fit(L); kr = fit(Rr); kl = t if kl is None else kl; kr = t if kr is None else -kr
        dl, dr = max(0, kl - t), max(0, kr - t)
        if key is not None: _SHEAR[key] = (x0, x1, xl, xr, dl, dr)
    pad = int(max(dl * (xl - x0), dr * (x1 - xr))) + 2
    out = np.zeros((Hd + pad, Wd, 4), a.dtype)
    from PIL import Image as _I
    for x in range(Wd):
        xc = min(max(x, x0), x1)   # fuori dalla sagoma non si sposta oltre i bordi
        dy = min((xl - xc) * dl if xc < xl else (xc - xr) * dr if xc > xr else 0, pad - 1)
        i = int(dy); fr = dy - i; c0 = a[:, x].astype(np.float32)
        sh = np.zeros((Hd + pad, 4), np.float32); sh[i:i + Hd] += c0 * (1 - fr); sh[i + 1:i + 1 + Hd] += c0 * fr
        out[:, x] = np.clip(sh, 0, 255).astype(a.dtype)
    return _I.fromarray(out)

def process(src, kind, name, out='out', bb=None):
    """bb: ritaglio da usare al posto di quello automatico (serve per le varianti stagionali: stessa posizione/scala della versione base)."""
    W, H, cx, cy, R, folder = SPEC[kind]
    im = remove_bg(Image.open(src)); bb = bb or im.getbbox(); im = im.crop(bb)
    if kind == 'bblock':   # isolato: schiaccio (o allungo) in verticale tutta l'immagine finche' i lati bassi non hanno l'inclinazione della tessera (30 gradi); i tetti restano dritti
        k = base_slope(im); im = im.resize((im.width, max(1, round(im.height * math.tan(math.radians(30)) / k))), Image.LANCZOS)
    if kind == 'bblockg': im = shear_sides(im, tuple(bb) if bb else None); im = im.crop(im.getbbox())
    hexw = 2 * R * .866 * (1.05 if kind == 'bblockg' else 1)   # isolato sulla guida: raw intatto, solo scalato (5% piu' largo dell'esagono)
    s = hexw / im.width
    if kind in ('bhouse', 'bhouse2', 'bblock', 'bblockg'):
        # case delle battaglie: NESSUN taglio a esagono. La casa resta intera, scalata alla larghezza dell'esagono (o meno se troppo alta),
        # centrata e con la base appoggiata nella parte bassa dell'esagono (a cy + 0.55 R, dove l'esagono e' ancora largo quanto la casa).
        base_y = round(cy + R * (.72 if kind == 'bblockg' else .89 if kind == 'bblock' else .55)); maxh = base_y - 4   # isolato: base un po' sopra la punta, un filo d'erba sotto
        if im.height * s > maxh: s = maxh / im.height
        im = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)
        c = Image.new('RGBA', (W, H), (0, 0, 0, 0)); c.alpha_composite(im, (round(cx - im.width / 2), base_y - im.height))
        if kind == 'bblock': c = tall_walls(c, WALL_K)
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
