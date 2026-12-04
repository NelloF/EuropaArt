"""Ricompone i layer di una stagione in map<N>.png. Uso: compose.py <cartella layers> <stagione> <out.png> [layer da escludere ...]"""
import sys,os,glob
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
d,s,out=sys.argv[1],sys.argv[2],sys.argv[3]; skip=sys.argv[4:]
fs=sorted(glob.glob(os.path.join(d,'season'+s,'*.png')))
im=None
for f in fs:
    if any(k in os.path.basename(f) for k in skip): continue
    l=Image.open(f).convert('RGBA')
    im=l if im is None else Image.alpha_composite(im,l)
im.save(out)
