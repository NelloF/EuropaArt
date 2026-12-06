# Generare le immagini dal telefono (Termux)
```
pkg update -y && pkg install -y python python-numpy python-pillow git
pip install requests
git clone https://github.com/NelloF/europaart && cd europaart/tools
export OPENAI_API_KEY="la-tua-chiave"      # solo sul telefono
python gen_battle_openai.py --cosa terreno --terreno fiume pianura --stagioni estate
python gen_battle_openai.py --cosa alberi --regione temperato --stagioni autunno
```
Cespugli e erba (4 stagioni, solo questi):
```
python gen_battle_openai.py --cosa oggetti --solo cespuglio erba
```
Opzioni: `--cosa terreno|alberi|case|oggetti`, `--terreno ...`, `--regione ...`, `--stagioni ...`. I file gia' fatti vengono saltati; si puo' interrompere e riprendere.
I risultati finiscono in `out_battle/` (terrain, objects, bhouses). Per copiarli nella galleria: `termux-setup-storage` poi `cp -r out_battle ~/storage/downloads/`.
