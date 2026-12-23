# EuropaArt
Grafiche sostitutive di Europa Empire. La struttura rispecchia `Art/` del gioco: `icons/`, `units/`, `terrain/`, `flags/`, `objects/`, `bhouses/`, `map0..3.png`.
Dal gioco: Impostazioni -> "Aggiorna grafiche" scarica i PNG nuovi o cambiati (poi riaprire l'app).

## app_icon
- `icona_originale.png`: mappa dell'Impero francese (2048x2048), originale senza modifiche.
- `app_icon_512.png`, `app_icon_1024.png`: icona del gioco (stessa mappa, angoli arrotondati e bordo in rilievo). La 512 e' quella usata dal gioco (`unity/Assets/Icons/app_icon.png`).

## bmesh
Mesh degli edifici (non ancora usate dal gioco): un file di testo per stile, `@nome` apre un edificio (`_inverno` = versione invernale).
Ogni riga e' una faccia: terne `x y h` in pixel dell'immagine 256x450 (h = altezza da terra; a 50 gradi il punto cade sul pixel x,y).
Le righe `s du dv ...` sono statue e croci su un rettangolo, con lo scarto del ritaglio nell'immagine ritoccata (`img`).
Si rigenerano con `tools/case3d` (snap.py, esporta.py, in_art.py).
