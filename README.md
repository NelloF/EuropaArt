# EuropaArt
Grafiche sostitutive di Europa Empire. La struttura rispecchia `Art/` del gioco: `icons/`, `units/`, `terrain/`, `flags/`, `objects/`, `bhouses/`, `map0..3.png`.
Dal gioco: Impostazioni -> "Aggiorna grafiche" scarica i PNG nuovi o cambiati (poi riaprire l'app).

## app_icon
- `icona_originale.png`: mappa dell'Impero francese (2048x2048), originale senza modifiche.
- `app_icon_512.png`, `app_icon_1024.png`: icona del gioco (stessa mappa, angoli arrotondati e bordo in rilievo). La 512 e' quella usata dal gioco (`unity/Assets/Icons/app_icon.png`).

## bmesh
Mesh degli edifici usate dal gioco nelle battaglie (alpha 0.0.013 in poi): un file di testo per stile, `@nome` apre un edificio (`_inverno` = versione invernale).
Ogni riga e' una faccia: terne `x y h` in pixel dell'immagine 256x450 (h = altezza da terra; a 50 gradi il punto cade sul pixel x,y).
Le righe `s du dv ...` sono statue e croci su un rettangolo, con lo scarto del ritaglio nell'immagine ritoccata (`img`).
Si rigenerano con `tools/case3d` (snap.py, snap2.py, esporta.py, in_art.py); `aggiunte.txt` = volumi ricalcati a mano.

Intestazione `@nome img A Z`: l'edificio usa l'immagine `bmesh/<nome>.png` (statue e croci ritagliate a parte) invece di quella in `bhouses/`; A e Z = bordi sinistro e destro del disegno originale, in frazione della larghezza. Se cambia il disegno in `bhouses/` va rifatta anche la mesh (tools/case3d).

Statue e fontana delle piazze: `bmesh/statua_*.txt` (tools/case3d/piazza.py); l'immagine larga 100 pixel della tela, centrata, bordo basso a y 300. Le statue usano `objects/statua_*_3d.png` (base e figura separate).
`bmesh/rovine_casa.txt`: montagnola delle case crollate, vale per l'immagine normale e per quella innevata.

Fortezza: `objects/fortezza_fiore*_3d.png` = immagini per la mesh (botti ritagliate a parte in alto a destra), il gioco le usa al posto di quelle senza `_3d`. Campanili delle chiese grandi: `tools/case3d/torri.txt`.
