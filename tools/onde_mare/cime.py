"""Cima di ogni pezzo di onda (frazione della larghezza dove sta il punto piu' alto): centro del gradiente ellittico dei colori del mare.
Da rilanciare dopo onde.py:  python3 cime.py <BattleScreen.Waves.Data.cs> <BattleScreen.Waves.Tops.cs>"""
import os, re, sys
import numpy as np
from PIL import Image
art = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'terrain')
s = open(sys.argv[1]).read(); arr = s[s.index('WavePieces ='):]; names = ['inverno', 'primavera', 'estate', 'autunno']; rows = []
for k, b in enumerate(re.split(r'\n      new\[\] \{', arr)[1:]):
    a = np.asarray(Image.open(f"{art}/{names[k % 4]}_onde{'_costa' if k > 3 else ''}.png").convert('RGBA'))[..., 3]; r = []
    for l in re.findall(r'new\[\] \{ ([^}]*)\}', b):
        x, y, w, h = [int(float(v)) for v in re.findall(r'-?[\d.]+(?=f)', l)[:4]]
        c = a[y:y + h, x:x + w] > 128; t = np.where(c.any(1))[0][0]; n = c[t:t + max(2, round(h * .12))].sum(0)
        r.append((np.average(np.arange(w), weights=n) + .5) / w)
    rows.append('      new[] { ' + ', '.join(f'{v:.2f}f' for v in r) + ' }')
open(sys.argv[2], 'w').write("""// Generato da EuropaArt/tools/onde_mare/cime.py: non modificare a mano.
namespace Europa.View {
  public partial class BattleScreen {
    // cima di ogni pezzo di onda, frazione della larghezza (stesso ordine di WavePieces)
    static readonly float[][] WaveTops = {
""" + ',\n'.join(rows) + """
    };
  }
}
""")
