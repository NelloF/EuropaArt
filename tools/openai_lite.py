"""Sostituto minimo della libreria `openai` (solo immagini), per Termux/Android dove `pip install openai` spesso non si compila.
Usa solo `requests`. La chiave si legge da OPENAI_API_KEY."""
import os, requests
class _D:
    def __init__(self, d): self.__dict__.update(d)
class _R:
    def __init__(self, j): self.data = [_D(x) for x in j['data']]
class _Images:
    def __init__(self, key): self.key = key
    def _chk(self, r):
        if r.status_code >= 400: raise RuntimeError('OpenAI %d: %s' % (r.status_code, r.text[:400]))
        return _R(r.json())
    def generate(self, **kw):
        kw = {k: v for k, v in kw.items() if v is not None}
        return self._chk(requests.post('https://api.openai.com/v1/images/generations', headers={'Authorization': 'Bearer ' + self.key}, json=kw, timeout=600))
    def edit(self, image=None, **kw):
        data = {k: str(v) for k, v in kw.items() if v is not None}
        return self._chk(requests.post('https://api.openai.com/v1/images/edits', headers={'Authorization': 'Bearer ' + self.key}, data=data, files={'image': ('image.png', image, 'image/png')}, timeout=600))
class OpenAI:
    def __init__(self):
        k = os.environ.get('OPENAI_API_KEY')
        if not k: raise SystemExit('Manca OPENAI_API_KEY (export OPENAI_API_KEY="...")')
        self.images = _Images(k)
