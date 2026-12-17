"""Rigenera unity/Assets/Resources/Art/gallery/bundled.txt: sha git dei quadri e di opere.txt gia' dentro la build.
ArtSync non riscarica dal repo pubblico i file con lo stesso sha. Va rilanciato ogni volta che si cambiano le opere della build.
Uso (dalla radice del repo EuropaEmpire):  python tools/galleria_bundled.py"""
import hashlib, os
d = os.path.join('unity', 'Assets', 'Resources', 'Art', 'gallery')
out = []
for f in sorted(os.listdir(d)):
    if not (f.lower().endswith('.jpg') or f == 'opere.txt'): continue
    b = open(os.path.join(d, f), 'rb').read()
    out.append('gallery/' + f + '|' + hashlib.sha1(b'blob %d\0' % len(b) + b).hexdigest())
open(os.path.join(d, 'bundled.txt'), 'w', encoding='utf-8', newline='\n').write('\n'.join(out) + '\n')
print(len(out), 'file')
