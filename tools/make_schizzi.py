"""Schizzi delle onde sulla scogliera (vfx/schizzi.png, 4 celle 2x2): la schiuma e' ritagliata dal dipinto gallery/Avignon.jpg
(Claude-Joseph Vernet, Naufragio in un mare in tempesta, 1773 ca., pubblico dominio), sbiancata e modellata a pennacchio. Base dello schizzo = fondo della cella."""
import os, numpy as np, cv2
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); S = 256
im = cv2.imread(os.path.join(R, 'gallery/Avignon.jpg')).astype(np.float32) / 255
def patch(x0, y0, x1, y1):
    p = cv2.resize(im[y0:y1, x0:x1], None, fx=5, fy=5, interpolation=cv2.INTER_CUBIC); g = p @ np.array([.114, .587, .299], np.float32)
    g = cv2.bilateralFilter(g, 9, .06, 5); lo = cv2.GaussianBlur(g, (0, 0), 26)      # via i quadretti del jpeg; si tiene il rilievo delle volute, non le ombre grandi
    d = (g - lo); d = d / (np.sqrt(cv2.GaussianBlur(d * d, (0, 0), 30)) + .012); return np.clip(.5 + d * .24, 0, 1)
A = patch(478, 492, 562, 590); B = patch(615, 496, 668, 556)
def paste(dst, w, P, cx, cy, size, ang, flip):
    P = P[:, ::-1] if flip else P; h0, w0 = P.shape; k = size / max(h0, w0); M = cv2.getRotationMatrix2D((w0 / 2, h0 / 2), ang, k); M[:, 2] += (cx - w0 / 2, cy - h0 / 2)
    yy, xx = np.mgrid[0:h0, 0:w0]; m = np.clip(1.25 - 1.25 * np.sqrt(((xx - w0 / 2) / (w0 / 2)) ** 2 + ((yy - h0 / 2) / (h0 / 2)) ** 2), 0, 1).astype(np.float32)
    q = cv2.warpAffine(P.copy(), M, (S, S)); m = cv2.warpAffine(m, M, (S, S)); return dst * (1 - m) + q * m, np.maximum(w, m)
def cell(seed, jets):
    r = np.random.default_rng(seed); L = np.full((S, S), .5, np.float32); W = np.zeros((S, S), np.float32)
    for i in range(16): L, W = paste(L, W, A if i % 3 else B, r.uniform(20, S - 20), r.uniform(20, S), r.uniform(110, 175), r.uniform(-60, 60), r.random() < .5)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32); u = (xx - S / 2) / (S / 2); v = (S - yy) / S      # v: 0 base, 1 cima
    F = np.zeros((S, S), np.float32) - 1
    for x0, lean, h, wd in jets:      # getti: larghi alla base, piu' stretti e ricurvi in cima
        t = np.clip(v / h, 0, 1.4); c = x0 + lean * t ** 1.6; ww = wd * (.95 + .35 * t - 1.0 * np.clip(t - .55, 0, 1)) + .02; F = np.maximum(F, 1 - np.abs(u - c) / ww - np.clip(t - .72, 0, 1) * 3.0)
    F = np.maximum(F, 1.05 - np.abs(u) / .92 - v / .17)      # schiuma bassa sull'acqua
    F = np.clip(F, -1, 1); a = np.clip((F * 1.15 + (L - .5) * 1.25 + .02) / .42, 0, 1); a = a * a * (3 - 2 * a)
    a *= np.clip(.42 + .75 * L + .25 * F, 0, 1) * (1 - .45 * np.clip(v / .9, 0, 1) ** 1.5)      # in cima e' quasi vapore
    for _ in range(60):      # goccioline staccate attorno alla cima
        x0, lean, h, wd = jets[r.integers(len(jets))]; t = r.uniform(.75, 1.12); x = x0 + lean * t ** 1.6 + r.normal(0, wd * .8); y = min(.95, h * t + r.normal(0, .03)); rad = r.uniform(.6, 1.9); d = np.hypot(xx - (x + 1) * S / 2, (yy - (1 - y) * S) * .8); a = np.maximum(a, np.clip(rad - d + .7, 0, 1) * r.uniform(.45, .9))
    edge = np.minimum(np.minimum(xx, S - 1 - xx), yy) / 10; a *= np.clip(edge, 0, 1); bot = .015 + .13 * np.abs(u) ** 1.7 + (L - .5) * .07; a *= np.clip((v - bot) / .055, 0, 1)      # bordi della cella trasparenti; la schiuma in basso finisce ad arco irregolare, non dritta
    sh = np.clip(L * 1.25 + .1, 0, 1)[..., None]; dark = np.array([.70, .80, .85]); col = dark + (1 - dark) * sh ** .8      # ombre celesti chiare, luci bianche
    return np.dstack([col[..., ::-1], a[..., None]])
C = [cell(3, [(0, .06, .84, .36), (-.26, -.42, .50, .24), (.28, .40, .62, .24)]), cell(8, [(-.08, -.30, .90, .34), (.20, .42, .58, .28)]), cell(14, [(-.22, -.46, .44, .30), (.05, .10, .60, .36), (.30, .42, .36, .26)]), cell(21, [(.06, .34, .80, .36), (-.24, -.40, .52, .26), (-.02, -.05, .55, .30)])]
out = np.vstack([np.hstack(C[:2]), np.hstack(C[2:])]); cv2.imwrite(os.path.join(R, 'vfx/schizzi.png'), np.clip(out * 255 + .5, 0, 255).astype(np.uint8))
