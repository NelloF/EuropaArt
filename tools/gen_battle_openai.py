#!/usr/bin/env python3
"""Genera con l'API di OpenAI TUTTI gli elementi grafici del campo di battaglia (non la mappa d'Europa), nello stesso stile a olio delle unita':
  * tessere del terreno (pianura, collina, bosco, mare, costa, fiume, guado, ponte, scoglio) x 4 stagioni      -> out_battle/terrain/
  * case e palazzi isometrici per ogni stile di citta' (18 capitali + generico + medio-oriente): versione base + versione invernale con neve    -> out_battle/bhouses/
    (la versione invernale e' ricavata dalla STESSA casa: stesse case nella stessa posizione, con neve; si usa solo quando nevica, negli altri casi la base)
  * alberi singoli per REGIONE (temperato, freddo/conifere, mediterraneo, arido/palme) x 3 specie x 4 stagioni; stesso albero in ogni stagione  -> out_battle/objects/albero_<regione>_<n>_<stagione>.png
    e il bosco delle tessere per regione (bosco, bosco_freddo, bosco_mediterraneo, bosco_arido)
  * oggetti: mura (vert, diagonali, torretta: integro, crepe, rotto, +neve), macerie, palizzata, grano          -> out_battle/objects/
ATTENZIONE: queste grafiche sono SOLO per la battaglia; la mappa d'Europa ha uno stile del terreno piu' stilizzato (tipo mappa) e non le usa.
Le cartelle sono DIVERSE da quelle delle unita' (out/units): out_battle/terrain, out_battle/bhouses, out_battle/objects, coi nomi gia' giusti per il repo EuropaArt
(cartelle terrain/, bhouses/, objects/). Le immagini grezze sono in raw_battle/.

Prerequisiti: Python, `pip install openai pillow numpy`, chiave in $env:OPENAI_API_KEY, art_process.py nella stessa cartella.
Uso:
  python gen_battle_openai.py                          # tutto (circa 500 immagini; i file gia' fatti vengono saltati, si puo' interrompere e riprendere)
  python gen_battle_openai.py --cosa terreno           # solo tessere   (terreno | alberi | case | oggetti, anche piu' d'uno)
  python gen_battle_openai.py --cosa alberi --regione freddo --stagioni inverno
  python gen_battle_openai.py --cosa alberi --regione mediterraneo --stagioni inverno --rifai   # SOLO i 3 alberi mediterranei innevati (stesso albero estivo + neve sulla chioma): 3 immagini
  python gen_battle_openai.py --cosa case --stile Roma Paris --stagioni estate inverno
  python gen_battle_openai.py --cosa case --tipi isolato --stile gen --stagioni estate   # PROVA: isolato (blocco di case che riempie l'esagono) per lo stile generico
  python gen_battle_openai.py --cosa case --tipi isolato --stagioni estate inverno            # isolati di tutti gli stili, con la neve
  python gen_battle_openai.py --cosa case --stile gen Roma --stagioni estate inverno   # include anche chiesa_piccola/chiesa_grande (stesse varianti delle case)
  python gen_battle_openai.py --cosa case --tipi chiesa_piccola chiesa_grande --stagioni estate inverno   # SOLO le chiese, tutti gli stili
  python gen_battle_openai.py --cosa case --stile Firenze Konstantiniyye --tipi chiesa_grande --stagioni estate inverno --rifai   # rigenera (a pagamento) le chiese grandi con l'angolo isometrico corretto
  python gen_battle_openai.py --cosa case --tipi chiesa_grande --stagioni estate inverno --riprocessa   # rifa' le chiese grandi a risoluzione doppia dai file grezzi gia' scaricati (senza chiamare l'API se ci sono)
  python gen_battle_openai.py --cosa case --tipi chiesa_piccola chiesa_grande --stile gen --stagioni estate inverno   # solo le chiese di un singolo stile
  python gen_battle_openai.py --cosa case --stile Konstantiniyye --tipi case palazzo isolato --stagioni estate inverno --rifai   # Istanbul: case alte e attaccate (disposizione presa da Madrid, vedi DENSE_REF)
  python gen_battle_openai.py --cosa oggetti --solo muretto tronchi staccionata barricata   # solo i nuovi elementi decorativi (muretto, pila di tronchi, staccionata, barricata)
  python gen_battle_openai.py --cosa oggetti --solo statua                                   # solo le statue/fontane di piazza
  python gen_battle_openai.py --cosa terreno --terreno bosco pianura --stagioni autunno
  python gen_battle_openai.py --cosa terreno --terreno pianura_deserto collina_deserto --stagioni primavera estate autunno   # terreno desertico
  python gen_battle_openai.py --cosa terreno --terreno pavimento      # selciato delle citta' (4 stagioni) -> out_battle/terrain/<stagione>_pavimento.png
  python gen_battle_openai.py --rifai ...              # rigenera anche i file gia' esistenti (chiama l'API)
  python gen_battle_openai.py --cosa oggetti --solo rovine_casa   # macerie della casa crollata (base + neve)
  python gen_battle_openai.py --cosa oggetti --solo mercato   # mercato con le bancarelle sui lati dell'esagono (base + neve)
  python gen_battle_openai.py --riprocessa --cosa oggetti   # rifa solo il ritaglio dalle immagini gia' scaricate in raw_battle/ (GRATIS, nessuna chiamata)
Variabili opzionali: IMG_MODEL (default gpt-image-2.5-sunburst), QUALITY (low|medium|high, default medium)."""
import os, math, random, sys, base64, argparse, zlib, shutil
import numpy as np
from PIL import Image, ImageDraw, ImageChops, ImageOps
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from art_process import remove_bg, process

MODEL = os.environ.get('IMG_MODEL', 'gpt-image-2.5-sunburst'); QUALITY = os.environ.get('QUALITY', 'medium')
OUT = 'out_battle'; RAW = 'raw_battle'
STAG = ['primavera', 'estate', 'autunno', 'inverno']

STYLE = """Stile: dipinto a olio di epoca napoleonica, pennellate organiche, colori storici caldi e moderatamente desaturati, ombre morbide e pittoriche, contorni morbidi senza linee nere artificiali, nessun aspetto da immagine generata dall'IA, niente cartoon, niente vettoriale, niente rendering 3D, niente testo."""

# ---------------------------------------------------------------- TESSERE DEL TERRENO (esagono con la punta in alto, 99x114 -> qui 198x228)
TW, TH = 198, 228
DESERT_LOOK = {   # niente inverno: nelle zone desertiche si usa l'autunno
    'primavera': "spring: pale warm ochre sand, a few tiny dry sprigs, soft clear light",
    'estate': "summer: bleached pale sand and sun-baked stone, harsh bright golden light, strong dry look",
    'autunno': "autumn: warm ochre, tan and reddish-brown earth and stone, soft low golden light",
}
SEASON_LOOK = {
    'primavera': "spring: fresh light green, small wildflowers, soft bright morning light",
    'estate': "summer: lush full green and yellow-green, warm golden light",
    'autunno': "autumn: ochre, russet and orange tones, dry grass, scattered fallen leaves",
    'inverno': "winter: covered by white snow with pale blue shadows, cold light",
}
TERR = {  # nome -> descrizione del soggetto ({s} = look stagionale); le chiavi con '*' non sono nell'elenco predefinito (sostituite da case/palazzi)
    'pianura': "open flat meadow ground, gentle grass texture with a few tufts. {s}",
    'campo': "a ploughed farmland field seen from above filling the whole tile: neat straight parallel furrows of tilled earth, all running in the same diagonal direction, bare soil only, absolutely NO crops, NO wheat ears, NO standing plants (the ears of grain are added separately in the game). {s} (spring: dark moist soil with the faintest green sprouts in the furrows; summer: dry warm brown soil; autumn: golden-brown stubble and dry earth; winter: furrows with snow in the grooves and dusted ridges).",
    'palude': "a flooded marsh / swamp seen from above filling the whole tile: MOSTLY WATER (about 65% of the tile is shallow dark murky water with reflections of the sky), with only small scattered islets of tussocky grass, reeds, sedge and a few cattails, patches of green duckweed and algae on the water, wet dark mud edges. A real waterlogged bog, clearly wet everywhere, not meadow with puddles. No deep open lake, no trees, no buildings. {s} (spring: fresh green reeds, bright water; summer: lush reeds, warm greenish-brown water; autumn: rusty brown reeds, dull grey-brown water; winter: mostly frozen water with pale ice and snow on the tussocks).",
    'collina': "a gently rolling hill with soft ridge shading and short grass, slightly drier earth showing. {s}",
    'pianura_deserto': "arid rocky desert plain seen from above filling the whole tile: packed sandy-ochre earth with cracked dry soil, scattered small stones and gravel, flat and open, with very few tiny dry tufts, NO green grass, NO dunes, NO large rocks. {s}",
    'collina_deserto': "a desert dune hill seen from above filling the whole tile: soft rounded sand dunes with wind-rippled crests and gentle shading, a few exposed pale rocky outcrops and stones, almost no vegetation, NO green grass. {s}",
    'bosco': "{g}. {s} {w}",   # il bosco dipende anche dalla REGIONE (vedi REG)
    'mare': "calm open sea water, deep blue, with a few very subtle brush-stroke ripples, absolutely no land, no foam, no boats. {s} (in winter: cold grey-blue sea, NO ice).",
    'mare_battaglia': "plain open sea water seen from above, deep blue, perfectly smooth and uniform, no waves drawn, no land, no foam. {s} (in winter: cold grey-blue sea, NO ice).",
    'costa': "a sandy beach ground: warm pale sand with small pebbles and dry sea-grass tufts. {s} (in winter: sand with light patches of snow).",
    'costa_terra': "a coastal dune ground: pale sand mixed with sparse grass and small stones. {s} (in winter: sand with light patches of snow).",
    'fiume': "river water seen from above, flowing horizontally from the left edge to the right edge of the picture, blue-green with a few soft light ripple strokes. The water fills the whole middle and reaches the left and right edges; ONLY along the TOP edge and the BOTTOM edge of the picture there is a narrow natural river bank (a thin strip of pebbles, small stones and bare earth with a few tufts of grass), nothing on the left and right edges. {s} (in winter: cold grey-blue water with thin sheets of pale ice and small ice floes along the edges, patches of white frost, the dark flowing water still visible in the middle).",
    'guado': "a shallow river ford: the river flows horizontally from the left edge to the right edge of the picture; blue river water, deeper at the left and right sides, with a pale shoal of gravel and flat stones crossing it in the middle, running from the TOP edge to the BOTTOM edge of the picture. A narrow natural river bank (pebbles, stones, bare earth, a few grass tufts) ONLY along the top edge and the bottom edge of the picture, where the shoal meets the banks. {s} (in winter: cold grey-blue water with thin sheets of pale ice and small ice floes around the shoal and along the edges, patches of white frost, the dark flowing water still visible in the middle).",
    'ponte': "river water filling the tile with a wide wooden plank bridge crossing it straight from the top edge to the bottom edge of the picture, the bridge deck is VERY WIDE: it covers almost the whole width of the tile (about 4/5 of the width, 80%), with only a thin strip of water visible on each side, planks laid side by side across it, seen from above, low wooden side rails at the very edges. {s} (in winter: snow on the planks, and thin ice with small ice floes on the thin strips of water beside the bridge).",
    'scoglio': "sea water filling the tile with a cluster of grey rocks and reefs emerging in the centre, small foam at their base. {s} (in winter: cold sea, snow on the rock tops, NO ice).",
    'pavimento': "the cobblestone paving of an 18th century European town square seen from above filling the whole tile: small irregular hand-cut granite and limestone setts (about 40 to 60 setts across the picture), tightly fitted, in warm grey and beige with slightly different tones, dark narrow mortar joints, worn and weathered, a few chips and tiny weeds in the joints, no buildings, no people, no puddles, no large objects. Uniform texture all the way to the edges so that many tiles can be placed side by side. {s} (spring/summer/autumn: dry clean stone, in autumn a few fallen leaves; winter: the stone is mostly bare and wet-dark with thin snow only in the joints and a few light patches of snow, NOT fully covered).",
    '*villaggio': "meadow ground with three small old farm houses with red roofs on it, isometric. {s}",
    '*palazzi': "meadow ground with a stately palace and a small church with a bell tower, isometric. {s}",
}
TPROMPT = """Tessera di terreno per un gioco da tavolo storico di ambientazione napoleonica.
Soggetto: {sogg}
Composizione:
* Vista dall'alto (leggermente inclinata), l'immagine QUADRATA e' interamente riempita dal terreno fino ai bordi, a tutto campo, senza cornice, senza bordo, senza vignettatura, senza ombra ai margini: devono poterne essere accostate tante una di fianco all'altra.
* Luce uniforme e morbida, nessun elemento tagliato in modo brusco, nessun oggetto isolato attaccato al bordo.
* Dettagli semplici e leggibili anche se la tessera viene rimpicciolita molto.
""" + STYLE

def hex_mask(w, h, ss=4):
    m = Image.new('L', (w * ss, h * ss), 0)
    ImageDraw.Draw(m).polygon([(w / 2 * ss, 0), (w * ss, h / 4 * ss), (w * ss, 3 * h / 4 * ss), (w / 2 * ss, h * ss), (0, 3 * h / 4 * ss), (0, h / 4 * ss)], fill=255)
    return m.resize((w, h), Image.LANCZOS)

def fit_tile(raw, out_png):
    im = Image.open(raw).convert('RGBA'); w, h = im.size
    cw = round(h * TW / TH); x0 = (w - cw) // 2                      # striscia centrale con le proporzioni dell'esagono
    im = im.crop((x0, 0, x0 + cw, h)).resize((TW, TH), Image.LANCZOS)
    a = ImageChops.multiply(Image.new('L', (TW, TH), 255), hex_mask(TW, TH)); im.putalpha(a)
    os.makedirs(os.path.dirname(out_png), exist_ok=True); im.save(out_png)

# ---------------------------------------------------------------- REGIONI (alberi coerenti con luogo e stagione)
# nome -> (suffisso file bosco, bosco della tessera, 3 alberi singoli, note stagionali per le versioni dello STESSO albero)
REG = {
    'temperato': ('', "a dense grove of broadleaf deciduous trees (oak, beech) of central/western Europe seen from above at a slight angle, rounded crowns with shadows between them, grass at the edges",
        ["a single mature oak tree with a thick trunk and broad rounded crown", "a single tall beech tree with a smooth trunk and a dense oval crown", "a single poplar-like slender tall tree with a narrow crown"],
        {'primavera': "spring: fresh light green young leaves, a few white blossoms", 'estate': "summer: full deep green leaves", 'autunno': "autumn: leaves orange, red, gold and brown, a few already bare branches", 'inverno': "winter: completely bare branches with a little snow on the boughs and a snow patch at the foot"}),
    'freddo': ('_freddo', "a dense forest of tall spruces, firs and pines with a few white birches, northern Europe / Russia / Scandinavia, seen from above at a slight angle, dark conical crowns, grass and moss at the edges",
        ["a single tall Norway spruce, dark green, conical, drooping branches", "a single Scots pine with a reddish trunk and a flat irregular crown", "a single white birch tree with white bark and light small leaves"],
        {'primavera': "spring: conifers fresh with light-green new tips, birch with tiny fresh leaves", 'estate': "summer: full deep green, birch full leaves", 'autunno': "autumn: conifers unchanged dark green, birch leaves bright yellow", 'inverno': "winter: conifers heavily laden with thick white snow on all the branches, birch bare and covered with frost, snow at the foot"}),
    'mediterraneo': ('_mediterraneo', "a grove of Mediterranean trees: umbrella pines, cypresses and silvery olive trees, southern Europe, seen from above at a slight angle, dry golden-brown grass and rocky ground at the edges",
        ["a single umbrella (stone) pine with a tall bare trunk and a flat wide dark-green canopy", "a single old gnarled olive tree with silver-green leaves", "a single tall narrow dark-green Italian cypress"],
        {'primavera': "spring: fresh, the olive with tiny white flowers, brighter greens", 'estate': "summer: deep green, dry and sunny", 'autunno': "autumn: evergreens unchanged, slightly warmer tones, a few fallen leaves", 'inverno': "winter: mild Mediterranean winter, evergreens unchanged, NO snow at all, slightly cooler and greyer light"}),
    'arido': ('_arido', "a palm grove oasis: date palms and a few acacias and olive trees, North Africa / Middle East, seen from above at a slight angle, dry sandy ground with sparse grass at the edges",
        ["a single tall date palm with a slim curved trunk and a crown of long feathery fronds, with date clusters", "a single shorter fan palm with a thick trunk and a round crown of fronds", "a single flat-topped acacia tree with a thin dark twisted trunk"],
        {'primavera': "spring: fresh green fronds and leaves", 'estate': "summer: green, dry and sunny", 'autunno': "autumn: nearly unchanged, slightly yellow-golden tips", 'inverno': "winter: mild, evergreen, absolutely NO snow, slightly paler light"}),
}
# inverno degli alberi singoli dove nel gioco servono innevati (la versione "inverno" si usa SOLO sulle caselle con la neve): una descrizione per ogni albero di REG
TREE_SNOW = {
    'mediterraneo': [
        "winter after a snowfall: the flat umbrella canopy stays green, with soft natural cushions of white snow resting on TOP of the foliage clumps and dark green needles clearly visible below and between them; a little snow in the forks of the bare branches",
        "winter after a snowfall: the silver-green olive foliage stays, with small irregular patches of white snow resting on the upper side of the leaf clumps and on the thick gnarled boughs; green leaves clearly visible everywhere below the snow",
        "winter after a snowfall: the narrow cypress stays dark green, with small irregular dabs of white snow caught on the tufts of foliage, more on the upper part and on the side facing the light, scattered INSIDE the crown and not along its outline; most of the crown remains dark green"],
}
SNOW_RULES = (" La neve segue i volumi della chioma, con ombre azzurrine morbide, dipinta come il resto. VIETATO: contorno o bordo bianco attorno alla sagoma, alone chiaro, brina uniforme su tutto il profilo,"
              " chiazza, disco o mucchio di neve alla base, neve per terra. Il tronco finisce netto in basso, sullo sfondo trasparente. ")
TREE = (128, 192, (4, 4, 124, 188))   # tela, riquadro occupato (base del tronco in basso al centro)
TRPROMPT = """Albero singolo per un gioco da tavolo storico di ambientazione napoleonica.
Soggetto: {sogg}.
* Un solo albero, intero, non tagliato, isolato e centrato, visto di lato con una leggera vista dall'alto, tronco con la base in basso, su sfondo completamente trasparente, senza terreno, senza erba, senza ombra a terra, senza cornice, senza testo.
* Deve rimanere leggibile anche se rimpicciolito: chioma dalla forma chiara, volumi semplici.
""" + STYLE
TREE_EDIT = "Ridisegna ESATTAMENTE lo stesso albero, identico per forma, dimensione, posizione e tronco, ma cambia la stagione: {n}. Sfondo trasparente, nessun terreno. " 

# ---------------------------------------------------------------- CASE E PALAZZI (stessa geometria di tools/make_city_icons.py, tela 256x450)
STILI = {  # stile = nome della citta' (come nei file bhouses/) -> architettura tipica
    'Paris': "Parisian 18th century stone townhouses in cream limestone with grey slate mansard roofs and tall chimneys",
    'London': "Georgian London brick townhouses, brown-yellow brick, white sash windows, slate roofs, chimney pots",
    'Madrid': "Bourbon Madrid houses in ochre and terracotta-red plaster with brick trim, shallow clay tile roofs, iron balconies",
    'Lisboa': "Pombaline Lisbon houses in white and pale yellow with blue-white tile accents, orange clay tile roofs",
    'Wien': "Viennese baroque townhouses in yellow and cream plaster, steep tile roofs, white window frames",
    'Venezia': "Venetian houses in pink, ochre and terracotta plaster, pointed Gothic windows, red tile roofs, wooden chimney tops",
    'Berlin': "Prussian houses in pale yellow and grey plaster, steep red tile roofs, sober neoclassical windows",
    'Warszawa': "Polish baroque townhouses in pastel plaster, high tiled roofs with decorative gables",
    'Sankt-Peterburg': "Saint Petersburg neoclassical houses in pastel yellow, green and white plaster, with white columns, green iron roofs",
    'Roma': "Roman houses in ochre, terracotta and faded orange plaster, shallow terracotta tile roofs, shutters",
    'Napoli': "Neapolitan houses in pastel pink, ochre and white plaster, flat terraces, clay tile roofs",
    'Firenze': "Florentine houses in warm stone and plaster, deep overhanging terracotta tile eaves, shuttered windows",
    'Torino': "Piedmontese Savoy houses in ochre and orange plaster with arcades, slate-grey roofs",
    'Kobenhavn': "Copenhagen houses in yellow and red-brown brick plaster, steep red tile roofs, some copper-green roofs",
    'Stockholm': "Stockholm Old Town houses in ochre, red and cream plaster with dark steep roofs",
    'Konstantiniyye': "realistic 18th century Istanbul town houses (Fener / Balat / Galata), NOT cartoonish, NOT a village: TALL narrow houses of THREE floors, built wall to wall in a continuous street front like a European old town, sharing their side walls with NO gaps and NO space between them. Walls: cut-stone or brick ground floor with an arched stone doorway; upper floors of smooth plaster or painted timber boards in WARM LIVELY HISTORICAL COLOURS like the other cities of the game (ochre yellow, oxblood red, terracotta pink, pale sky blue, cream, sage green), each house a different colour, clean crisp painted surfaces with light weathering only. Each upper floor projects a little over the street on carved wooden brackets (S-shaped consoles); closed bay windows (cumba) with neat white or dark wooden frames, small panes and wooden lattice shutters (kafes); rows of tall windows with white frames and wooden shutters, simple iron grilles on the small ground-floor windows, heavy wooden doors with iron studs, a small marble street fountain (cesme) set into a wall here and there, decorative carved eave boards under the roofs; NO balconies, NO flower pots, NO flowers (period-correct for about 1800). Roofs: red-brown Turkish clay tile hipped roofs, moderately pitched, whose eaves touch and join those of the neighbouring houses into one continuous, slightly stepped roofscape (NOT a cluster of separate small pyramid roofs), a few short plastered chimneys with small tiled caps. Rich, pleasant small details and the same level of finish and colour richness as Madrid or Lisbon houses; NO domes, NO minarets, NO towers on the houses",
    'Amsterdam': "Amsterdam tall narrow gabled canal houses in dark brown and red brick with white window frames and stepped gables",
    'El-Djazair': "Algiers Ottoman-Mediterranean white-washed cube houses with flat terrace roofs, small blue windows, an arched doorway",
    'gen': "central European village houses: timber-framed and plaster walls, steep tiled roofs, small chimneys",
    'bal': "Balkan and Greek 18th century town houses (NOT Ottoman, NO minarets, NO domes, NO wooden jettied upper floors): whitewashed and pale ochre stone-and-plaster walls, low-pitched terracotta clay tile roofs with wide eaves, small shuttered windows with wooden shutters in blue-grey or green, stone ground floors, a few two-storey houses with a simple wooden balcony, an arched doorway, rustic whitewashed chimneys; a Byzantine-style small church with a red tile roof and a short bell tower may stand among them",
    'me': "Middle Eastern and North African mud-brick and whitewashed flat-roofed houses in sand and ochre colours, small arched windows, a dome here and there",
    'Tbilisi': "Georgian Caucasus houses in golden-brown and ochre tufa stone and plaster, carved wooden balconies overhanging the street, pitched roofs of weathered reddish tile",
}
KINDS = {  # tipo -> (descrizione, varianti)
    'casa': ("TWO small separate houses of different sizes, one slightly in front of the other, with little space between them", 2),
    'case': ("a dense group of FIVE or SIX houses of different sizes and heights, closely packed like a small city block, one or two with an extra floor", 2),
    'isolato': ("ONE complete compact CITY BLOCK of only 5 to 7 attached townhouses (fewer and larger houses, each one wide), TALL houses of three or four floors, walls and roofs touching each other with NO gaps, forming one single dense mass. It follows EXACTLY the grey massing model of the reference image. Layout: at the front-bottom ONE house with its facade facing the viewer (the small front face of the model); at the LEFT one house whose long facade lies on the face parallel to the lower-left edge; at the RIGHT one house whose long facade lies on the face parallel to the lower-right edge; the remaining houses fill the top face behind them, their roofs rising a little above it. ROOFS: each house has its own pitched roof whose eaves and ridge run exactly PARALLEL to the facade below it (the left house's roof lines slant like the lower-left edge, the right house's like the lower-right edge, the front house's are horizontal); all slanted lines of walls, windows, cornices and roofs on the left and right sides follow the SAME angle as the lower edges of the hexagon (about 30 degrees), consistent everywhere, no twisted or skewed roofs. ROOF DETAILS EXAGGERATED (the image will be compressed vertically afterwards): very TALL chimneys (twice the usual height), LARGE deeply projecting dormers, wide overhanging eaves and cornices that stick out clearly from the walls. A small inner courtyard is hidden behind the roofs. Do NOT draw the grey hexagon itself; NO street, NO square, NO tree, NOTHING outside the hexagon at ground level", 1),
    'palazzo': ("ONE large imposing stately building (a town palace of three floors, with a small cupola or pediment) and one small house in front of it", 1),
    'chiesa_piccola': ("ONE small parish church or village church: a simple single-nave church with a modest facade and ONE small bell tower or bellcote, no surrounding houses", 2),
    'chiesa_grande': ("ONE large imposing cathedral or city church: a grand facade, a tall prominent bell tower or dome standing clearly above and behind the roofline (NOT sunken into or merged with the roof, its full rounded or drum shape clearly visible against the sky), richer architectural detail than the parish church, no surrounding houses", 1),
}
# nelle citta' ottomane e nordafricane il luogo di culto e' una moschea, non una chiesa (stesso ruolo nel gioco: edificio-simbolo unico della citta')
CHIESA_VARIANT = {   # chiesa_piccola: le due varianti si distinguono per la posizione del campanile
    ('chiesa_piccola', 0): " The bell tower (or bellcote) stands on the RIGHT side of the facade, as seen in the picture.",
    ('chiesa_piccola', 1): " The bell tower (or bellcote) stands on the LEFT side of the facade, or centred above/behind it, clearly different in position from a tower on the right.",
}
CHIESA_OVERRIDE_V = {   # per variante: (stile, tipo, n)
    ('Firenze', 'chiesa_piccola', 1): "ONE small Florentine church with an UNFINISHED facade, like many churches in Florence (San Lorenzo, Santa Croce before 1863): the front is bare rough brick and stone, never clad in marble, with ONLY a carved white marble portal with a small pediment and a single round rose window above it; side walls in the same bare Florentine masonry (pietraforte stone and brick, a few small round-arched windows, NO pilasters, NO coloured plaster), apse at the back; a simple gabled terracotta tile roof whose RIDGE is perfectly straight and runs exactly parallel to the side walls, centred on the facade gable, both roof slopes equal; a small plain stone bell tower at the side, a few steps in front",
}
CHIESA_OVERRIDE = {
    ('Venezia', 'chiesa_piccola'): "ONE small Venetian church, in the style of San Giorgio Maggiore or Santa Maria della Salute in Venice: the FRONT FACADE ONLY is built of gleaming white marble (Palladian/Venetian classical style, pilasters and statues), the side walls and rear of the church are plain exposed brick, NOT marble; ONE small bell tower or small dome with a slender spire, its roof covered in oxidised copper with a weathered blue-green verdigris patina, no surrounding houses",
    ('Venezia', 'chiesa_grande'): "ONE large Venetian basilica, in the style of Santa Maria della Salute or San Marco in Venice: the FRONT FACADE ONLY is built of gleaming white marble (Palladian/Venetian classical or Byzantine style, pilasters, statues and a grand portal), the side walls and rear of the building are plain exposed brick, NOT marble; one or more tall bell towers and domes with slender spires, standing clearly above and behind the roofline (NOT sunken into or merged with the roof, their full rounded shape clearly visible against the sky), their roofs covered in oxidised copper with a weathered blue-green verdigris patina, richer architectural detail than the parish church, no surrounding houses",
    ('Firenze', 'chiesa_piccola'): "ONE small Florentine Romanesque parish church, in the style of San Miniato al Monte in Florence: the FRONT FACADE ONLY has a MODEST, simple geometric pattern of just a few plain horizontal bands and panels of white and soft green marble (no rose window, no pointed-arch niches, no ornate inlay, nowhere near as ornate as a cathedral facade - keep it plain and restrained), a simple triangular gable top; the side walls and rear of the church are plain exposed brick/stone, NOT marble, ONE small bell tower or bellcote, no surrounding houses",
    ('Firenze', 'chiesa_grande'): "ONE large Florentine Gothic cathedral, in the style of Santa Croce or the Duomo of Florence, shown at the SAME 30-degree isometric three-quarter angle as every other building (do NOT flatten it into a frontal elevation/postcard view just because the facade is described below - the body of the building, its roof and its dome must still be seen receding away at an angle, with visible depth and a clear side wall). STRICT ISOMETRIC CONSTRUCTION - this is the single most common mistake to avoid: the roof ridge lines, the eaves, and every horizontal edge of the side walls and apse must be drawn perfectly PARALLEL to the building's own base/foundation edges (true isometric projection, no converging perspective lines, no tilted or sagging roof); the roof must sit held UP HIGH at the correct wall height directly on top of the side walls, its ridge running level and parallel to the ground-floor base line below it, NOT drawn lower/crooked/sloping down as if collapsing onto the walls: the FRONT FACADE ONLY is entirely covered in a grand geometric inlay pattern of polychrome marble panels in white, dark green and soft pink, with tall Gothic pointed-arch niches, pinnacles and a large rose window; the side walls and rear of the building are plain exposed brick/stone, NOT marble, a tall prominent dome standing clearly above and behind the roofline (NOT sunken into or merged with the roof, its full rounded shape clearly visible against the sky, in the manner of Brunelleschi's dome), richer architectural detail than the parish church, no surrounding houses CAMERA ANGLE (MANDATORY, same as all other buildings of the set): classic 2:1 isometric view from above, the camera looking DOWN at the building from about 30 degrees above the horizon; the corner of the building nearest to the viewer points straight DOWN at the bottom centre of the picture, and BOTH long base edges recede from that corner at a SHALLOW angle of about 26-30 degrees from horizontal (one going up-left, one going up-right), so that the front facade and one side wall are BOTH clearly visible and roughly balanced; NOT a low eye-level side view, NOT a steep diagonal at 40-60 degrees, NOT a frontal elevation: the base outline must look like a wide flat diamond, wider than it is tall. FACADE-TO-ROOF JOINT (must be geometrically correct and simple): the marble front facade is a flat wall standing exactly on the front end of the church body, with the same width as the body; behind it there is ONE central nave with ONE straight gable roof whose ridge starts exactly at the apex of the facade's central triangular gable and runs straight back, level, along the axis of the building to the dome; on each side ONE lower aisle with a single lean-to roof sloping down from the nave wall, each starting exactly behind the top edge of the facade's side section. No extra, duplicated, stepped or misaligned roofs, no roof ridge starting above or beside the facade, no gap between facade and roofs: the outline of the facade seen from the side must match the cross-section of nave and aisles.",
    ('Konstantiniyye', 'isolato'): "ONE compact city block of attached Ottoman wooden townhouses (konak) of Istanbul: stone ground floor, upper floors in painted timber (ochre, red, pale blue) projecting on wooden brackets with closed bay windows (cumba), wide overhanging eaves, red clay tile hipped roofs with tall chimneys; NO domes, NO minaret",
    ('Konstantiniyye', 'chiesa_piccola'): "ONE small Ottoman neighbourhood mosque: modest stone/plaster building with a single slender minaret and a small dome, no surrounding houses",
    ('Konstantiniyye', 'chiesa_grande'): "ONE large imperial Ottoman mosque: grand facade, one or two tall slender minarets and a large central dome with smaller domes around it, the main dome standing clearly above and behind the roofline (NOT sunken into or merged with the roof, its full rounded shape clearly visible against the sky), richer architectural detail, no surrounding houses CAMERA ANGLE (MANDATORY, same as all other buildings of the set): classic 2:1 isometric view from above, the camera looking DOWN at the building from about 30 degrees above the horizon; the corner of the building nearest to the viewer points straight DOWN at the bottom centre of the picture, and BOTH long base edges recede from that corner at a SHALLOW angle of about 26-30 degrees from horizontal (one going up-left, one going up-right), so that the front facade and one side wall are BOTH clearly visible and roughly balanced; NOT a low eye-level side view, NOT a steep diagonal at 40-60 degrees, NOT a frontal elevation: the base outline must look like a wide flat diamond, wider than it is tall. The domes and semi-domes are drawn in the SAME parallel isometric projection as the walls (their bases are ellipses aligned with the building's isometric axes, not circles seen from the front), the minarets are perfectly vertical and stand at the corners of the building's own footprint. The mosque stands ALONE: NO houses, NO red-tiled roofs, NO other buildings attached or around it.",
    ('me', 'chiesa_piccola'): "ONE small North African / Middle Eastern neighbourhood mosque: simple whitewashed building with a modest square minaret and a small dome, no surrounding houses",
    ('me', 'chiesa_grande'): "ONE large North African / Middle Eastern Friday mosque: grand whitewashed facade, a tall square minaret and a larger dome standing clearly above and behind the roofline (NOT sunken into or merged with the roof, its full rounded shape clearly visible against the sky), richer architectural detail, no surrounding houses",
    ('El-Djazair', 'chiesa_piccola'): "ONE small Barbary-coast Ottoman-Algerian neighbourhood mosque (NOT a church, NO bell tower, NO campanile, NO cross): simple whitewashed cube-shaped building with a modest square minaret and a small whitewashed dome, no surrounding houses",
    ('El-Djazair', 'chiesa_grande'): "ONE large Barbary-coast Ottoman-Algerian Friday mosque, in the style of the Ketchaoua Mosque or Djamaa el Kebir in Algiers (NOT a church, NO bell tower, NO campanile, NO cross): grand whitewashed facade with horseshoe arches, a tall octagonal minaret and a larger whitewashed dome standing clearly above and behind the roofline (NOT sunken into or merged with the roof, its full rounded shape clearly visible against the sky), richer architectural detail, no surrounding houses",
    ('Sankt-Peterburg', 'chiesa_piccola'): "ONE small Russian Orthodox parish church, in the style of a village church near Saint Petersburg (NOT a Western-style church, NO pointed Western bell tower/campanile, NO cross-topped spire like a Protestant or Catholic church): a simple white or pale-plastered cross-shaped building topped with ONE modest gilded or blue-and-gold ONION DOME on a short drum, a small matching onion-domed bell tower beside or above the entrance, Orthodox three-bar cross on top of the dome, no surrounding houses",
    ('Tbilisi', 'chiesa_piccola'): "ONE small Georgian Orthodox parish church, in the style of a rural Georgian Caucasus church such as Jvari or a village church near Tbilisi (NOT Russian, NO onion dome, NO Western pointed bell tower/campanile): a modest cross-in-square building of plain golden-brown tufa stone with a blind stone arcade on the facade, topped with ONE small conical or pyramidal stone dome on a narrow drum pierced by slit windows, a simple carved stone Georgian cross on top, no surrounding houses",
    ('Tbilisi', 'chiesa_grande'): "ONE large Georgian Orthodox cathedral, in the style of Svetitskhoveli Cathedral or Sioni Cathedral in Tbilisi (NOT Russian, NO onion domes, NO Western pointed bell tower/campanile): a grand cross-in-square building of golden-brown and ochre tufa stone, with tall blind stone arcades and carved stone relief crosses on the facade, ONE large conical or pyramidal stone dome on a tall drum pierced by narrow slit windows, standing clearly above and behind the roofline (NOT sunken into or merged with the roof, its full shape clearly visible against the sky), a simple carved stone Georgian cross on top, richer architectural detail than the parish church, no surrounding houses",
}
# riferimento di angolazione: l'immagine grezza di un'altra chiesa riuscita, usata SOLO per camera e proiezione (non per l'architettura)
# stili le cui case uscivano sparse (casette basse separate): si ridisegnano sulla STESSA disposizione di uno stile riuscito (massa, altezze, case attaccate), cambiando solo l'architettura
DENSE_REF = {'Konstantiniyye': 'Madrid'}
DENSE_NOTE = ("REFERENCE IMAGE = LAYOUT AND DENSITY TO COPY. The attached image is a finished group of town houses of this game with the correct compact urban fabric. "
              "Redraw it as NEW houses in the architectural style described below, keeping the same number of houses, the same arrangement, footprint, size and position on the canvas, the same camera angle, "
              "the same TALL wall heights and number of floors, and the same COMPACT massing: the houses are attached to each other, wall to wall, with no gaps and no empty space between them, like one piece of a dense old town. "
              "Change only the architecture, the materials, the windows and the shape of the roofs to the requested style (no dormers if the style has none). Plain transparent/white background.\n")
def dense_ref(st, kind, v):   # immagine di riferimento per DENSE_REF: grezza se c'e', altrimenti quella finita del repo
    if kind not in ('casa', 'case', 'palazzo') or st not in DENSE_REF: return None
    nm = f'{kind}_{DENSE_REF[st]}_{v}'; here = os.path.dirname(os.path.abspath(__file__))
    for p in (os.path.join(RAW, 'house_' + nm + '.png'), os.path.join(OUT, 'bhouses', nm + '.png'), os.path.join(here, '..', 'bhouses', nm + '.png')):
        if os.path.exists(p): return p
    return None
CHIESA_REF = {('Konstantiniyye', 'chiesa_grande'): 'house_chiesa_grande_Firenze_0',
              ('Firenze', 'chiesa_grande'): 'house_palazzo_gen_0',
              ('Firenze', 'chiesa_piccola', 1): 'house_chiesa_piccola_Roma_1'}   # anche per variante: (stile, tipo, n); la chiesetta di Firenze 1 era quasi frontale, prende l'angolo da quella di Roma   # Firenze: angolo preso da un palazzo (lati che salgono a ~26 gradi, 2:1)
MARKET_REF = 'house_casa_gen_0'   # angolazione delle case per le bancarelle del mercato
RUIN_REF = 'obj_muro_macerie'   # mucchio di macerie gia' riuscito: stesso stile e materiali, solo visto piu' dall'alto e piu' grande
RUIN_EDIT = ("Redraw THIS SAME kind of rubble heap - same painting style, same materials (grey-beige cut stone blocks, red bricks, a short broken stub of brick wall), same light and colours - "
             "but seen a little MORE FROM ABOVE, in the classic isometric view of the other buildings of the game (camera about 35-40 degrees above the horizon instead of almost eye-level, "
             "strictly parallel lines, no perspective), so that the top of the heap and its ground footprint are clearly visible: the footprint is a wide, irregular, natural-looking oval patch "
             "about 1.6 times as wide as it is deep, with loose stones and bricks scattered unevenly at its edges (no straight border, no geometric shape). "
             "It is the rubble of a whole small collapsed house, so make the heap a bit larger and fuller than the reference, with one or two short broken stumps of wall and a fallen wooden beam. "
             "No fire, no smoke, no people, no grass, no ground texture beyond the debris, transparent background.")
def hex_ref(path):   # riferimento per l'isolato: plastico grigio del blocco (esagono della tessera 198x228 con la punta bassa tagliata, muri estrusi verso l'alto)
    from PIL import ImageDraw
    if os.path.exists(path): return path
    im = Image.new('RGB', (1024, 1024), (255, 255, 255)); d = ImageDraw.Draw(im); R = 360; cx, cy = 512, 640; Hh = R * .62   # altezza dei muri sullo schermo
    v = [(cx + R * math.cos(math.radians(60 * k - 90)) * .99, cy + R * math.sin(math.radians(60 * k - 90)) * .985) for k in range(6)]   # 0 alto, 1 alto-dx, 2 basso-dx, 3 basso, 4 basso-sx, 5 alto-sx
    t = .36; b1 = (v[3][0] + (v[2][0] - v[3][0]) * t, v[3][1] + (v[2][1] - v[3][1]) * t); b0 = (v[3][0] + (v[4][0] - v[3][0]) * t, v[3][1] + (v[4][1] - v[3][1]) * t)   # punta bassa tagliata piatta
    base = [v[0], v[1], v[2], b1, b0, v[4], v[5]]; up = lambda p: (p[0], p[1] - Hh)
    d.polygon([up(p) for p in base], fill=(205, 205, 205))                       # tetti (faccia in alto)
    d.polygon([v[4], b0, up(b0), up(v[4])], fill=(185, 185, 185))                # facciata parallela al lato basso-sinistro
    d.polygon([b0, b1, up(b1), up(b0)], fill=(160, 160, 160))                    # facciata davanti (taglia la punta)
    d.polygon([b1, v[2], up(v[2]), up(b1)], fill=(130, 130, 130))                # facciata parallela al lato basso-destro
    d.line([v[5], v[4], b0, b1, v[2], v[1]], fill=(90, 90, 90), width=3)         # impronta a terra
    for p in (v[4], b0, b1, v[2]): d.line([p, up(p)], fill=(90, 90, 90), width=2)
    im.save(path); return path
GUIDA_ISOLATO = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'guida_isolato.png')   # isolato gia' riuscito e corretto (lati a 30 gradi, muri alti): forma da copiare
GUIDE_NOTE = ("REFERENCE IMAGE = EXACT SHAPE TO COPY. The attached image is a finished city block of this game with the correct shape. Redraw it as a NEW block in the architectural style described below, "
              "keeping EXACTLY the same outline, footprint, angles of every edge (the lower facades slant at the same angle), wall heights, number of floors and window rows, size and position on the canvas, and the same camera. "
              "Change only the architecture and materials to the requested style, and make the roof details stronger: TALLER chimneys, LARGER and more projecting dormers, eaves and cornices that clearly overhang. ONLY ordinary townhouses: NO domes, NO minarets, NO towers, NO church or mosque, even if the style below mentions them. The two side facades must slant exactly like the lower edges of the reference (about 30 degrees), NOT frontal. Plain transparent/white background.\n")
GUIDE_ROOF = {   # stili senza tetti europei: della guida si copia solo la pianta e i muri, i tetti seguono lo stile
    'me': "flat roof terraces with low parapets at different levels, a few small domes, wooden roof beams sticking out of the walls, NO pitched roofs, NO roof tiles, NO dormers, NO chimneys",
    'El-Djazair': "flat whitewashed roof terraces with low parapets at different levels, NO pitched roofs, NO roof tiles, NO dormers, NO chimneys",
    'bal': "low-pitched terracotta tile hipped roofs with wide eaves, NO dormers, only a few short chimneys",
}
GUIDE_EXTRA = {   # stili che copiano tutta la guida (forma e tetti alti) ma con dettagli propri
    'Konstantiniyye': "STYLE OVERRIDE (realistic, NOT cartoonish): same level of realism, detail, irregularity and weathering as the reference. Keep the same arrangement of SEPARATE houses with their own roofs at slightly different heights, as in the reference (NOT one single big tent roof). "
                      "Roofs: red-brown Turkish clay tile hipped roofs, moderately pitched, wide plain wooden eaves, NO dormers. Chimneys: only two or three, SHORT and discreet (barely above the roof), thin plastered shafts with a small tiled cap; they must NOT look like towers or minarets. "
                      "Walls: like real 18th century Istanbul town houses: stone or brick ground floor with arched doorways, upper floors of plaster or painted timber in WARM LIVELY colours (ochre yellow, oxblood red, terracotta pink, pale blue, cream, sage green), each house a different colour, projecting on carved wooden brackets, closed bay windows (cumba) with neat frames and wooden lattice shutters, rows of white-framed windows with wooden shutters, iron grilles on the ground-floor windows, carved eave boards, NO balconies, NO flower pots (period-correct for about 1800); clean painted surfaces with only light weathering, same richness of colour and detail as the other cities.\n",
    'Tbilisi': "STYLE OVERRIDE (realistic, NOT cartoonish): same level of realism, detail, irregularity and weathering as the reference. Keep the same arrangement of SEPARATE houses with their own roofs at slightly different heights, as in the reference (NOT one single big tent roof). "
               "Roofs: weathered reddish clay tile and rusty metal-sheet hipped roofs, moderately pitched, wide plain eaves, NO dormers. Chimneys: only two or three, SHORT and discreet, plain brick or plastered. "
               "Walls: 18th century old Tbilisi: ground floor of golden-brown tufa stone and brick with arched doorways, upper floors in ochre and pale plaster with long carved wooden balconies and loggias (open galleries with thin posts and fretwork railings) running along the facades, painted in faded green, brown and blue; muted, dusty colours.\n",
}
GUIDE_ROOF_NOTE = ("REFERENCE IMAGE = SHAPE OF THE WALLS ONLY. Copy from the attached image ONLY the footprint, the angles of the lower facades (about 30 degrees), the wall heights, number of floors, size and position on the canvas and the camera. CAMERA EXACTLY AS IN THE REFERENCE: high view looking DOWN at about 30 degrees, the whole roof surface clearly seen from ABOVE and filling the upper part of the picture as in the reference, NOT a low side view; the block must be as TALL as the reference (same wall height in pixels, same number of floors) and the roofs as large on the canvas as the reference's roofs. "
                   "IGNORE the shape of its roofs, dormers and chimneys completely: the roofs must be typical of the style described below: {roof}. "
                   "ONLY ordinary townhouses: NO minarets, NO towers, NO church or mosque. Plain transparent/white background.\n")
BLOCK_NOTE = ("REFERENCE IMAGE = MASSING MODEL. The attached grey shape is a plain clay model of the city block seen from the game camera: the light top face is where the roofs go, "
              "the three shaded faces are the street facades (one parallel to the lower-left edge, one small one facing the viewer, one parallel to the lower-right edge), and the dark line at the bottom is the ground footprint. "
              "Turn this model into houses KEEPING EXACTLY ITS SHAPE, ANGLES, PROPORTIONS AND POSITION: every facade stays in the plane of its grey face, wall bottoms on the footprint line; roofs, chimneys and dormers may rise a little above the top face. Do not draw the grey model itself.\n")
REF_NOTE = ("REFERENCE IMAGE = CAMERA ONLY. Use the attached image ONLY as a guide for the camera angle, the isometric projection and the size on the canvas: "
            "draw a COMPLETELY DIFFERENT building (described below) with EXACTLY the same isometric camera angle, the same orientation of the base (nearest corner at the bottom centre, "
            "both base edges receding at the same shallow angle as in the reference - in true 2:1 isometric the long side walls rise only about 26 degrees from horizontal, NOT 35-45 degrees), the same strictly parallel lines (no perspective convergence) and the same overall footprint size. "
            "Do NOT copy the reference building's architecture, shape, materials, colours or roofs.\n")
HPROMPT = """Edifici isometrici per un gioco da tavolo storico di ambientazione napoleonica (1785-1815), da appoggiare su una tessera esagonale di terreno.
Soggetto: {sogg}. Architettura: {arch}.
Composizione:
* Prospettiva isometrica a 30 gradi, vista dall'alto, luce dall'alto a sinistra.
* Gli edifici stanno interamente dentro un'area approssimativamente esagonale, larga quanto alta, senza uscirne.
* SOLO gli edifici: nessun terreno, nessun prato, nessun albero, nessuna strada, nessun basamento, nessuna ombra lunga, nessun cielo.
* Sfondo completamente trasparente, nessun testo.
* Proporzioni naturali ma semplificate per essere leggibili anche molto piccoli.
""" + STYLE
# ---------------------------------------------------------------- MOLI: triangolini di porticciolo che riempiono l'incavo tra due esagoni di citta' sopra un esagono di mare
# vertici del triangolo in unita' esagono (centro 0,0, raggio 1, y in su); la tessera 198x228 copre 1.768 x 2.036 unita'
MOLI = {'molo_piatto': [(-.866, .5), (0, 1), (.866, .5)],     # terra sopra (NO e NE): bordo dritto orizzontale
        'molo_dx': [(0, 1), (.866, .5), (.866, -.5)],          # terra in alto a destra (NE ed E): bordo dritto inclinato
        'molo_sx': [(0, 1), (-.866, .5), (-.866, -.5)]}        # terra in alto a sinistra (NO e O)
MOLO_PROMPT = ("Reference image = exact layout. It shows ONE hexagonal sea tile of a strategy game seen from above at a 3/4 angle (blue water), with the paved town ground "
               "of the neighbouring tiles at the top. The LIGHT GREY TRIANGLE is a small harbour quay that must be painted exactly inside that triangle, filling it completely, "
               "with the same edges: cobblestone paving (small grey-beige setts), a stone quay wall along the long straight side that faces the water, and on the paving a few "
               "small harbour details: wooden barrels, crates, coiled ropes, a stone or iron bollard with a rope to the water, maybe a small wooden landing step. "
               "Keep everything inside the triangle; the water around stays plain blue sea. Same painted style of the game: " + "{style}")
def molo_px(x, y): return (TW / 2 + x * TW / 1.768, TH / 2 - y * TH / 2.036)   # unita' esagono -> pixel della tessera
def molo_ref(name, path):
    S = 1024; cw = round(S * TW / TH); x0 = (S - cw) / 2; k = cw / TW
    im = Image.new('RGB', (S, S), (58, 127, 168)); d = ImageDraw.Draw(im)
    tp = lambda x, y: (x0 + molo_px(x, y)[0] * k, molo_px(x, y)[1] * k)
    hexv = [(0, 1), (.866, .5), (.866, -.5), (0, -1), (-.866, -.5), (-.866, .5)]
    for cx, cy in ((-.866, 1.5), (.866, 1.5), (1.732, 0), (-1.732, 0)):   # esagoni di citta' accanto (selciato), poi si ridisegna il mare sopra
        land = (name == 'molo_piatto' and cy > 1) or (name == 'molo_dx' and cx > 0) or (name == 'molo_sx' and cx < 0)
        if land: d.polygon([tp(cx + vx, cy + vy) for vx, vy in hexv], fill=(176, 160, 132))
    d.polygon([tp(x, y) for x, y in hexv], fill=(58, 127, 168), outline=(220, 235, 245))
    d.polygon([tp(x, y) for x, y in MOLI[name]], fill=(205, 205, 205))
    im.save(path); return path
def molo_cut(raw, name, out_png):
    im = Image.open(raw).convert('RGBA'); w, h = im.size
    cw = round(h * TW / TH); x0 = (w - cw) // 2; im = im.crop((x0, 0, x0 + cw, h)).resize((TW, TH), Image.LANCZOS)
    ss = 4; m = Image.new('L', (TW * ss, TH * ss), 0); dm = ImageDraw.Draw(m)
    pts = [molo_px(x, y) for x, y in MOLI[name]]
    for up in range(0, 19, 2): dm.polygon([(px * ss, (py - up) * ss) for px, py in pts], fill=255)   # il triangolo, piu' una fascia verso l'alto per botti e casse che sporgono
    m = m.resize((TW, TH), Image.LANCZOS); m = ImageChops.multiply(m, hex_mask(TW, TH)); im.putalpha(m)
    os.makedirs(os.path.dirname(out_png), exist_ok=True); im.save(out_png)

SEASON_EDIT = {
    'inverno': "Ridisegna ESATTAMENTE questi stessi edifici, identici per forma, numero, dimensione e posizione, ma in pieno inverno: spesso strato di neve bianca su tutti i tetti, sui camini e sui bordi dei cornicioni, piccoli cumuli di neve alla base dei muri, qualche finestra con luce calda. Muri e colori sotto la neve invariati.",
}

# ---------------------------------------------------------------- OGGETTI (stesse misure degli sprite del gioco: il codice li disegna a dimensione fissa)
# nome -> (larghezza, altezza, riquadro occupato x0,y0,x1,y1, descrizione)
OBJ = {
    'muro_vert': (16, 86, (0, 3, 15, 86), "a straight 18th-century bastion fortress wall segment running VERTICALLY (from bottom to top of the image), long and narrow, seen from slightly above and from the side. Vauban-style, NOT medieval: reddish-brown fired brick with a thin pale stone cordon band near the top, NO crenellations, NO battlements, flat rounded coping on top, slightly sloped battered face, mortar lines, weathered"),
    'muro_diag_dx': (57, 58, (0, 3, 56, 58), "a straight 18th-century bastion fortress wall segment running diagonally, rising from the bottom-left to the top-right, seen from slightly above in isometric view. Vauban-style, NOT medieval: reddish-brown fired brick with a thin pale stone cordon band near the top, NO crenellations, NO battlements, flat rounded coping, slightly sloped battered face, weathered"),
    'muro_torretta': (14, 36, (0, 1, 14, 35), "a small 18th-century brick sentry turret (guerite) at the corner of a bastion wall, seen from slightly above. Vauban-style, NOT medieval: reddish-brown fired brick, small round pepper-pot turret with a conical slate roof and a tiny slit window, pale stone cordon at its base, NO crenellations, NO battlements, narrow"),
    'muro_macerie': (56, 24, (0, 4, 56, 21), "a low heap of broken stone and brick rubble, wide and flat, generic rubble from any collapsed building or wall, mixed grey-beige stone blocks, a few reddish brick fragments and dust"),
    'palizzata_palo': (10, 32, (0, 2, 10, 32), "one sharpened wooden palisade stake with a short horizontal binding crossbar, brown weathered wood, standing upright, seen slightly from above, narrow"),
    'palizzata_macerie': (56, 24, (0, 4, 56, 21), "a low heap of broken splintered wooden stakes and planks from a collapsed palisade, wide and flat, brown wood"),
    'mercato': (256, 256, (2, 2, 254, 254), "an open-air 18th-century town market on a cobbled square: FOUR simple wooden market stalls with striped or plain canvas awnings (muted red, ochre, cream and faded green), with crates, baskets of vegetables and fruit, barrels, sacks, a few hanging cloths and pots. The stalls are arranged in a ring that FOLLOWS THE OUTLINE OF A POINTY-TOP HEXAGON (a hexagonal board-game tile standing on one of its points), one stall along each of FOUR of the six sides of the hexagon, with the other two opposite sides left open as entrances to the square (no stall there), leaving a small empty space in the middle; every stall is aligned with its side of the hexagon. Seen from above in the SAME classic 2:1 isometric view as the other buildings of the game (strictly parallel lines, no perspective), so the whole arrangement looks like a hexagon seen in isometric. Only the stalls and their goods: NO cobblestones or ground drawn, NO people, NO animals, NO buildings, transparent background"),
    'rovine_casa': (256, 200, (4, 4, 252, 196), "rovine di una casa crollata (vedi RUIN_EDIT: si ottiene ridisegnando una casa gia' riuscita)"),



    # elementi decorativi di contorno (NON ostacolano ancora le truppe): stessa geometria dei muri (vert/diag_dx, la diag_sx e' lo specchio),
    # cosi' si compongono lungo i lati degli esagoni allo stesso modo; niente crepe/rotto per ora, solo base + neve.
    'muretto_vert': (16, 86, (0, 3, 15, 86), "a low rustic dry-stone field wall, roughly waist-high, running VERTICALLY (from bottom to top of the image), long and narrow, seen from slightly above and from the side. Rough uneven mixed grey and ochre fieldstones, NOT a military fortification, no crenellations, flat uneven mossy top, weathered. Orthographic/isometric projection, NO perspective narrowing: the two sides stay parallel and the width constant from bottom to top."),
    'muretto_diag_dx': (57, 58, (0, 3, 56, 58), "a low rustic dry-stone field wall, roughly waist-high, running diagonally, rising from the bottom-left to the top-right, seen from slightly above in isometric view. Rough uneven mixed grey and ochre fieldstones, NOT a military fortification, no crenellations, flat uneven mossy top, weathered."),
    'tronchi_vert': (16, 86, (0, 3, 15, 86), "a woodpile of cut logs seen strictly from DIRECTLY ABOVE (flat bird's-eye top-down view, exactly like the 'ponte' bridge tile), with the logs' LENGTH running from the TOP edge to the BOTTOM edge of the picture. CRITICAL - the outline of the whole woodpile must be a perfectly straight-sided RECTANGLE: a hard straight edge right at the top of the picture and straight parallel long sides running all the way down, like the logs are simply cut off flush by the picture's frame. Absolutely NO arch, NO dome, NO bulge, NO rounded or peaked top, NO tapering or narrowing near the top or bottom edges - do not draw this like a photograph of a stacked woodpile seen from the front (that always bulges outward in the middle), draw it like a flat map/game-icon texture swatch. For roughly the top four-fifths of the band: flat parallel strips of rough bark running the full length, lengthwise, with no shading that makes a log look like a cylinder rolling away from the viewer - flat painterly texture, not a rendered 3D tube. Only in the bottom one-fifth, near the BOTTOM edge, show a small cluster of a few log ends (round cut faces with bark growth-rings) capping the pile, with a straight flush border, not a scalloped or bulging row of circles poking above the frame. Orthographic top-down projection, absolutely NO isometric or side perspective, NO photographic vanishing point: the two long edges stay perfectly parallel and the width constant from top to bottom."),
    'tronchi_diag_dx': (57, 58, (0, 3, 56, 58), "a neat stack of cut timber logs piled roughly waist-high, forming a long low woodpile, running diagonally, rising from the bottom-left to the top-right, seen from slightly above in isometric view. Rough brown-grey bark, round cut log ends visible at the stacked ends, rustic farm/forest woodpile."),
    'staccionata_vert': (16, 86, (0, 3, 15, 86), "a simple rustic wooden picket fence, seen strictly from DIRECTLY ABOVE (top-down bird's-eye view, the same kind of flat overhead shot as a bridge tile): a line of fence posts and a horizontal rail seen from above, running from the TOP edge to the BOTTOM edge of the picture, filling a narrow band of constant width, weathered grey-brown wood. Orthographic top-down projection, absolutely NO isometric or side perspective: the two long edges stay perfectly parallel and the width constant from top to bottom, like looking straight down at a fence."),
    'staccionata_diag_dx': (57, 58, (0, 3, 56, 58), "a simple rustic wooden picket fence, roughly waist-high, running diagonally, rising from the bottom-left to the top-right, seen from slightly above in isometric view. Weathered grey-brown wooden stakes with horizontal rails, gaps between the pickets, simple farm fence."),
    'barricata_vert': (16, 86, (0, 3, 15, 86), "a makeshift improvised street barricade, roughly chest-high, running VERTICALLY (from bottom to top of the image), long and narrow, seen from slightly above and from the side. A chaotic pile of overturned cart, barrels, cobblestones, broken furniture, wooden planks and a cartwheel, in the style of a 19th-century popular-uprising street barricade (like the Cinque Giornate di Milano or a Paris revolution barricade). Orthographic/isometric projection, NO perspective narrowing: the two sides stay parallel and the width constant from bottom to top."),
    'barricata_diag_dx': (57, 58, (0, 3, 56, 58), "a makeshift improvised street barricade, roughly chest-high, running diagonally, rising from the bottom-left to the top-right, seen from slightly above in isometric view. A chaotic pile of overturned cart, barrels, cobblestones, broken furniture, wooden planks and a cartwheel, in the style of a 19th-century popular-uprising street barricade (like the Cinque Giornate di Milano or a Paris revolution barricade)."),
    # statue/fontane: da mettere al centro delle piazze (esagoni di pavimentazione circondati da 4+ lati di case)
    'statua_cavallo': (110, 170, (5, 10, 105, 165), "ONE weathered CARVED STONE equestrian statue on a stone pedestal, in the style of a classical Roman emperor on horseback (like Marcus Aurelius): the rider wears a Roman cuirass/toga and a laurel wreath, seated calmly on a walking horse with one foreleg raised, carved entirely from pale grey-beige stone (NOT bronze, NOT dark metal, a stone statue with weathered/lichen-stained texture), modest town-square monument scale. Use EXACTLY the same isometric camera angle, viewing height and framing as a standalone standing-figure statue on its pedestal in this same set (seen from slightly above and slightly from the front-side, NOT a flat side profile and NOT a frontal photograph): the pedestal's near corner and two visible side faces of the base must be shown, consistent isometric angle matching the rest of the scene."),
    'statua_piedi': (100, 170, (5, 10, 95, 165), "ONE weathered CARVED STONE statue of a standing classical Roman emperor on a stone pedestal: toga or military cuirass, laurel wreath, one arm raised in an orator's gesture, carved entirely from pale grey-beige stone (NOT bronze, NOT dark metal, a stone statue with weathered/lichen-stained texture), modest town-square monument scale. Seen from slightly above in the same isometric view as the rest of the scene, NOT a frontal photograph: the pedestal's near corner and two visible side faces of the base must be shown, consistent isometric angle."),
    'statua_fontana': (110, 130, (5, 15, 105, 125), "ONE small stone town-square fountain: a round or polygonal carved stone basin with a central low spout or small pedestal, water, NO human or animal figures, modest size, weathered grey-beige stone. Seen from slightly above in the same isometric view as the rest of the scene, NOT a frontal photograph: the basin's near rim and side must be visible, consistent isometric angle."),
    'spiga_estate': (32, 96, (6, 0, 24, 95), "one single tall wheat plant with a ripe golden ear at the top and a slim yellow-green stalk with two thin leaves, straight, standing upright"),
    'spiga_primavera': (32, 96, (6, 0, 24, 95), "one single tall young wheat plant, green, with a young green ear at the top and a slim fresh-green stalk with two thin leaves, standing upright"),
}
for _s, _l in {'primavera': "spring: fresh light green leaves, a few tiny white or pink blossoms", 'estate': "summer: lush full dark-green leaves", 'autunno': "autumn: orange, ochre and russet leaves, some bare twigs showing", 'inverno': "winter: bare brown twigs with snow on top and a few dry leaves"}.items():
    OBJ['cespuglio_' + _s] = (48, 40, (0, 0, 48, 40), "a single small generic bush (shrub), rounded and compact, low to the ground, with a few visible branches at the base. " + _l)
for _s, _l in {'primavera': "spring: fresh bright green blades with a couple of tiny wildflowers", 'estate': "summer: lush green and yellow-green blades", 'autunno': "autumn: dry golden-brown and ochre blades", 'inverno': "winter: pale dry yellowish blades half covered with snow"}.items():
    OBJ['erba_' + _s] = (40, 32, (0, 0, 40, 32), "a single small tuft of wild grass: a clump of tall thin curved blades growing from one point, wider at the top, seen from slightly above. " + _l)
OPROMPT = """Oggetto da gioco per un gioco da tavolo storico di ambientazione napoleonica.
Soggetto: {sogg}.
* Un solo oggetto, intero, isolato e centrato, non tagliato, su sfondo completamente trasparente, senza terreno, senza ombra a terra, senza cornice, senza testo.
* Deve rimanere leggibile anche se rimpicciolito a pochi pixel: forme semplici, volumi chiari.
""" + STYLE

VERT_EDIT = ("Ridisegna lo STESSO muro di mattoni di una fortezza settecentesca (stessi mattoni rossi, stessa fascia di pietra chiara, stessa pittura, stessa luce), "
             "ma ruotato in modo che corra in linea retta VERTICALMENTE nell'immagine, dal basso verso l'alto. Proiezione isometrica/ortografica, SENZA prospettiva: "
             "i due lati del muro devono restare PARALLELI e la larghezza COSTANTE dal basso all'alto (non deve restringersi verso l'alto). "
             "Visto da leggermente sopra: si vede il coronamento come una lunga striscia verticale e, in basso, la testata di mattoni del muro. "
             "Un solo muro alto e stretto, circa 5 volte piu' alto che largo. Sfondo trasparente, nessun terreno, nessuna ombra a terra, nessun testo. ")


def fit_obj(raw, spec, out_png, bb=None):
    w, h, (x0, y0, x1, y1) = spec[:3]; ss = 4   # bb: ritaglio della versione base (le varianti stagionali restano allineate)
    im = remove_bg(Image.open(raw)).convert('RGBA'); im = im.crop(bb or im.getbbox())   # remove_bg toglie gia' il rumore quasi invisibile
    bw, bh = (x1 - x0) * ss, (y1 - y0) * ss; s = min(bw / im.width, bh / im.height)
    im = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)
    c = Image.new('RGBA', (w * ss, h * ss), (0, 0, 0, 0))
    c.alpha_composite(im, (round(x0 * ss + (bw - im.width) / 2), round(y1 * ss - im.height)))
    c = c.resize((w, h), Image.LANCZOS); os.makedirs(os.path.dirname(out_png), exist_ok=True); c.save(out_png); return c

def game_tree(base):
    """albero estivo gia' nel gioco (128x192), cercato nelle cartelle dei due repo; None se non c'e'."""
    here = os.path.dirname(os.path.abspath(__file__)); f = base + '_estate.png'
    for d in (os.path.join(here, '..', 'objects'), os.path.join(here, '..', '..', 'EuropaArt', 'objects'), os.path.join(here, '..', 'unity', 'Assets', 'Resources', 'Art', 'objects'), os.path.join(OUT, 'objects')):
        if os.path.exists(os.path.join(d, f)): return os.path.normpath(os.path.join(d, f))
    return None

def tree_ref(base, rawb):
    """disegno di partenza ricavato dall'albero del gioco, ingrandito su una tela 1024x1024: serve se raw_battle/ non c'e' piu'."""
    g = game_tree(base)
    if not g: print('   ATTENZIONE: manca', base + '_estate.png', "- la base verra' ridisegnata da zero (albero diverso da quello del gioco)", flush=True); return
    im = Image.open(g).convert('RGBA'); im = im.resize((im.width * 5, im.height * 5), Image.LANCZOS)
    c = Image.new('RGBA', (1024, 1024), (0, 0, 0, 0)); c.alpha_composite(im, ((1024 - im.width) // 2, (1024 - im.height) // 2)); os.makedirs(RAW, exist_ok=True); c.save(rawb)
    print('   base presa da', g, flush=True)

def fit_like(raw, like, out_png):
    """rimpicciolisce il disegno e lo mette esattamente dove sta l'albero di riferimento (stessa altezza, stessa base, stesso centro): cambiando stagione l'albero non si sposta."""
    R = Image.open(like).convert('RGBA'); x0, y0, x1, y1 = R.getbbox(); ss = 4
    im = remove_bg(Image.open(raw)).convert('RGBA'); im = im.crop(im.getbbox()); k = (y1 - y0) * ss / im.height
    im = im.resize((max(1, round(im.width * k)), (y1 - y0) * ss), Image.LANCZOS); c = Image.new('RGBA', (R.width * ss, R.height * ss), (0, 0, 0, 0))
    t = Image.new('RGBA', c.size, (0, 0, 0, 0)); t.paste(im, (round((x0 + x1) * ss / 2 - im.width / 2), y0 * ss)); c.alpha_composite(t)
    c = c.resize(R.size, Image.LANCZOS); os.makedirs(os.path.dirname(out_png), exist_ok=True); c.save(out_png); return c

def _rng(name): return random.Random(zlib.crc32(name.encode()))

def snow(im):
    """neve sulle superfici in alto: in ogni colonna il tratto piu' alto diventa bianco-azzurrino."""
    a = np.array(im).astype(float); h = a.shape[0]
    for x in range(a.shape[1]):
        ys = np.nonzero(a[:, x, 3] > 40)[0]
        if len(ys) == 0: continue
        t = ys[0]; band = max(2, round(.2 * len(ys)))
        for k in range(band):
            y = t + k
            if y < h and a[y, x, 3] > 0:
                f = .9 * (1 - k / (band + 1)); a[y, x, :3] = a[y, x, :3] * (1 - f) + np.array([244, 248, 252]) * f
    return Image.fromarray(a.astype(np.uint8))

def cut_top(im, frac, seed, jag=1):
    """abbassa la cima di una frazione dell'altezza, con bordo irregolare (parte crollata)."""
    a = np.array(im); h = a.shape[0]; r = _rng(seed); ys0 = np.nonzero(a[..., 3].max(axis=1) > 40)[0]
    top, bot = ys0[0], ys0[-1]; cut = round(frac * (bot - top + 1)); off = 0
    for x in range(a.shape[1]):
        off = max(-jag, min(jag, off + r.choice((-1, 0, 1)))); lim = top + cut + off
        a[:max(0, lim), x, 3] = 0
    return Image.fromarray(a)

def cracks(im, seed, n=3):
    r = _rng(seed); a = im.copy(); d = ImageDraw.Draw(a); al = np.array(im)[..., 3] > 40; w, h = im.size; ys, xs = np.nonzero(al)
    cr = Image.new('RGBA', im.size, (0, 0, 0, 0)); cd = ImageDraw.Draw(cr)
    for _ in range(n):
        i = r.randrange(len(ys)); x, y = xs[i], ys[i]; pts = [(x, y)]
        for _ in range(4): x += r.choice((-2, -1, 0, 1, 2)); y += r.choice((1, 2, 3)); pts.append((x, y))
        cd.line(pts, fill=(45, 36, 30, 220), width=1)
    cr.putalpha(ImageChops.multiply(cr.split()[3], im.split()[3])); a.alpha_composite(cr); return a


def draw_vert():
    """Muro verticale (lungo l'asse verticale dello schermo): in proiezione isometrica le facce lunghe sono di taglio, quindi si vede solo
    il coronamento (striscia a lati paralleli) e la testata di mattoni in basso. Disegnato a mano per evitare l'effetto 'si stringe' dell'IA."""
    W, H = 16, 86; im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); r = random.Random(7)
    x0, x1 = 2, 13; cap0 = 62
    for y in range(3, cap0):   # coronamento: pietra chiara con bordi piu' scuri
        for x in range(x0, x1 + 1):
            e = x in (x0, x1); v = r.randint(-6, 6)
            c = (112, 96, 72) if e else (146 + v, 126 + v, 96 + v)
            d.point((x, y), fill=c + (255,))
    for y in range(cap0, H):   # testata di mattoni
        row = (y - cap0) // 4
        for x in range(x0, x1 + 1):
            mortar = (y - cap0) % 4 == 3 or (x - x0 + (3 if row % 2 else 0)) % 6 == 5
            v = r.randint(-9, 9)
            c = (176, 156, 126) if mortar else (156 + v, 92 + v // 2, 62 + v // 2)
            if x in (x0, x1): c = tuple(int(q * .8) for q in c)
            d.point((x, y), fill=c + (255,))
    for x in range(x0, x1 + 1): d.point((x, cap0), fill=(190, 172, 140, 255)); d.point((x, cap0 + 1), fill=(120, 100, 78, 255))   # cordone
    return im

FR = {'muro_vert': (.07, .17), 'muro_diag_dx': (.1, .22), 'muro_diag_sx': (.1, .22), 'muro_torretta': (.2, .45), 'palizzata_palo': (0, .5)}

# elementi decorativi nuovi (muretto, tronchi, staccionata, barricata): niente crepe/rotto per ora (non ostacolano le truppe), solo lo specchio diagonale e la neve.
DECOR_DIAG_DX = ['muretto_diag_dx', 'tronchi_diag_dx', 'staccionata_diag_dx', 'barricata_diag_dx']
DECOR_NEVE = ['rovine_casa', 'mercato', 'muretto_vert', 'tronchi_vert', 'staccionata_vert', 'barricata_vert', 'statua_cavallo', 'statua_piedi', 'statua_fontana',
              'muretto_diag_dx', 'tronchi_diag_dx', 'staccionata_diag_dx', 'barricata_diag_dx']   # i diag_sx neve sono poi solo lo specchio del diag_dx neve (vedi sotto)

def variants(name, base, out):
    """da una base integra ricava: _crepe, _rotto e le versioni _neve (come i file del gioco)."""
    fc, fr = FR[name]; V = {'': base}
    if fc: V['_crepe'] = cracks(cut_top(base, fc, name + 'c'), name + 'k')
    V['_rotto'] = cut_top(base, fr, name + 'r', 2)
    for k, im in list(V.items()):
        p = os.path.join(out, 'objects', name + k + '_neve.png'); snow(im).save(p)
    for k, im in V.items():
        p = os.path.join(out, 'objects', name + k + '.png'); im.save(p)

# ---------------------------------------------------------------- chiamate API
def call(client, prompt, ref=None, size='1024x1024'):
    r = None
    for bg in ('transparent', 'opaque'):
        p = prompt + ("" if bg == 'transparent' else "\nSfondo: tinta unita grigio medio uniforme (#808080), senza ombre sullo sfondo.")
        try:
            if ref:
                with open(ref, 'rb') as fh: r = client.images.edit(model=MODEL, image=fh, prompt=p, size=size, quality=QUALITY, background=bg)
            else: r = client.images.generate(model=MODEL, prompt=p, size=size, quality=QUALITY, background=bg)
            return base64.b64decode(r.data[0].b64_json)
        except Exception as ex: print('   ', bg, 'non riuscito:', str(ex)[:160])
    return None

def save_raw(data, name):
    os.makedirs(RAW, exist_ok=True); p = os.path.join(RAW, name + '.png'); open(p, 'wb').write(data); return p

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--solo', nargs='*', help='con --cosa oggetti: solo questi oggetti (nome intero o prefisso, es. cespuglio erba)'); ap.add_argument('--cosa', nargs='*', choices=['terreno', 'alberi', 'case', 'oggetti', 'moli'], help='default: tutto (i moli solo se chiesti)'); ap.add_argument('--stagioni', nargs='*', choices=STAG)
    ap.add_argument('--terreno', nargs='*'); ap.add_argument('--regione', nargs='*', choices=list(REG)); ap.add_argument('--stile', nargs='*'); ap.add_argument('--tipi', nargs='*', choices=list(KINDS), help="con --cosa case: solo questi tipi (es. --tipi chiesa_piccola chiesa_grande)"); ap.add_argument('--rifai', action='store_true'); ap.add_argument('--riprocessa', action='store_true', help='rifa il ritaglio dalle immagini gia\' scaricate in raw_battle/ SENZA chiamare l\'API (gratis)')
    a = ap.parse_args(); cosa = a.cosa or ['terreno', 'alberi', 'case', 'oggetti']; stagioni = a.stagioni or STAG
    try: from openai import OpenAI
    except ImportError: from openai_lite import OpenAI   # Termux: nessuna libreria openai necessaria
    client = OpenAI(); ex = lambda p: os.path.exists(p) and not a.rifai and not a.riprocessa
    def obtain(rawname, prompt, ref=None):   # con --riprocessa usa il file grezzo se c'e', altrimenti chiama l'API
        p = os.path.join(RAW, rawname + '.png')
        if a.riprocessa and os.path.exists(p): return open(p, 'rb').read()
        return call(client, prompt, ref)

    if 'terreno' in cosa:
        jobs = []   # (nome file, chiave, regione)
        for t in (a.terreno or [k for k in TERR if not k.startswith('*') and k != 'bosco']):   # il bosco di default non serve: nel gioco sotto gli alberi c'e' la tessera di pianura (si puo' chiedere con --terreno bosco)
            if t == 'bosco': jobs += [('bosco' + REG[r][0], 'bosco', r) for r in (a.regione or REG)]   # temperato: 'bosco' (nome storico); le altre: bosco_freddo ecc.
            else: jobs.append((t, t if t in TERR else '*' + t, None))
        for t, key, rg in jobs:
            for s in stagioni:
                if t.endswith('_deserto') and s == 'inverno': continue   # l'inverno desertico usa l'autunno
                out = os.path.join(OUT, 'terrain', f'{s}_{t}.png')
                if ex(out): continue
                print('-> terreno', s, t, flush=True)
                if rg: txt = TERR[key].format(g=REG[rg][1], s=SEASON_LOOK[s] if rg != 'arido' and rg != 'mediterraneo' else REG[rg][3][s], w='' if rg != 'temperato' else "In winter the trees are bare or snow-laden, in autumn crowns are orange, red and gold.")
                elif t.endswith('_deserto'): txt = TERR[key].format(s=DESERT_LOOK[s])
                else: txt = TERR[key].format(s=SEASON_LOOK[s])
                d = obtain(f'terr_{s}_{t}', TPROMPT.format(sogg=txt))
                if d:
                    try: fit_tile(save_raw(d, f'terr_{s}_{t}'), out)
                    except Exception as e: print('    errore:', e)

    if 'case' in cosa:
        for st in (a.stile or list(STILI)):
            for kind, (desc, nv) in ((k, KINDS[k]) for k in (a.tipi or list(KINDS))):
                for v in range(nv):
                    base = f'{kind}_{st}_{v}'; rawb = os.path.join(RAW, 'house_' + base + '.png')
                    if 'estate' in stagioni or not os.path.exists(rawb) or a.rifai:
                        if not (os.path.exists(rawb) and ex(os.path.join(OUT, 'bhouses', base + '.png'))):
                            print('-> casa', base, flush=True)
                            desc0 = CHIESA_OVERRIDE_V.get((st, kind, v)) or CHIESA_OVERRIDE.get((st, kind), desc)
                            extra = (f" Variante {v + 1}: disposizione e altezze diverse dalle altre varianti." if nv > 1 else "") + CHIESA_VARIANT.get((kind, v), "")
                            rf = CHIESA_REF.get((st, kind, v)) or CHIESA_REF.get((st, kind)); rfp = os.path.join(RAW, rf + '.png') if rf else None
                            if kind == 'isolato' and os.path.exists(GUIDA_ISOLATO): d = obtain('house_' + base, (GUIDE_ROOF_NOTE.format(roof=GUIDE_ROOF[st]) if st in GUIDE_ROOF else GUIDE_NOTE + GUIDE_EXTRA.get(st, '')) + HPROMPT.format(sogg=desc0, arch=STILI[st]) + extra, ref=GUIDA_ISOLATO)   # isolato: ridisegnato sulla guida (forma gia' giusta)
                            elif kind == 'isolato': d = obtain('house_' + base, BLOCK_NOTE + HPROMPT.format(sogg=desc0, arch=STILI[st]) + extra, ref=hex_ref(os.path.join(RAW, 'ref_isolato.png')))   # isolato: l'esagono come impronta
                            elif dense_ref(st, kind, v): d = obtain('house_' + base, DENSE_NOTE + HPROMPT.format(sogg=desc0, arch=STILI[st]) + extra, ref=dense_ref(st, kind, v))   # case sparse: disposizione compatta presa da uno stile riuscito
                            elif rfp and os.path.exists(rfp): d = obtain('house_' + base, REF_NOTE + HPROMPT.format(sogg=desc0, arch=STILI[st]) + extra, ref=rfp)   # angolazione presa da una chiesa riuscita
                            else: d = obtain('house_' + base, HPROMPT.format(sogg=desc0, arch=STILI[st]) + extra)
                            if not d: continue
                            rawb = save_raw(d, 'house_' + base)
                    if not os.path.exists(rawb): continue
                    bb = remove_bg(Image.open(rawb)).getbbox()
                    hk = 'bhouse2' if kind == 'chiesa_grande' else ('bblockg' if os.path.exists(GUIDA_ISOLATO) else 'bblock') if kind == 'isolato' else 'bhouse'   # isolato: riempie tutto l'esagono, base sul vertice basso   # la chiesa grande occupa 3 esagoni: tela a risoluzione doppia
                    if 'estate' in stagioni and not ex(os.path.join(OUT, 'bhouses', base + '.png')): process(rawb, hk, base, OUT, bb)
                    for s in [x for x in stagioni if x == 'inverno']:   # case: solo la base (usata in tutte le stagioni) e l'inverno (usata solo con la neve)
                        name = f'{base}_{s}'
                        if ex(os.path.join(OUT, 'bhouses', name + '.png')): continue
                        print('-> casa', name, flush=True)
                        d = obtain('house_' + name, SEASON_EDIT[s] + "\n" + STYLE + "\nSfondo trasparente, nessun terreno.", ref=rawb)
                        if not d: continue
                        rawi = save_raw(d, 'house_' + name)
                        # ritaglio comune = unione dei due ingombri: stessa posizione e scala nelle due versioni, e niente viene tagliato
                        # (la versione con la neve puo' uscire un po' spostata o piu' larga della base)
                        bi = remove_bg(Image.open(rawi)).getbbox()
                        bbu = (min(bb[0], bi[0]), min(bb[1], bi[1]), max(bb[2], bi[2]), max(bb[3], bi[3]))
                        process(rawb, hk, base, OUT, bbu); process(rawi, hk, name, OUT, bbu)

    if 'alberi' in cosa:
        for rg in (a.regione or REG):
            for n, desc in enumerate(REG[rg][2]):
                base = f'albero_{rg}_{n}'; rawb = os.path.join(RAW, 'tree_' + base + '.png'); outb = os.path.join(OUT, 'objects', base + '_estate.png')
                if not os.path.exists(rawb) and 'estate' not in stagioni: tree_ref(base, rawb)   # manca il disegno grezzo: si riparte da quello che c'e' gia' nel gioco
                if not os.path.exists(rawb) or (a.rifai and 'estate' in stagioni):   # l'albero di partenza si ridisegna solo se si chiede l'estate: altrimenti le altre stagioni sarebbero di un albero diverso
                    print('-> albero', base, flush=True)
                    d = obtain('tree_' + base, TRPROMPT.format(sogg=desc + ". " + REG[rg][3]['estate']))
                    if not d: continue
                    rawb = save_raw(d, 'tree_' + base)
                bb = remove_bg(Image.open(rawb)).getbbox()
                if 'estate' in stagioni and not ex(outb): fit_obj(rawb, TREE, outb, bb)
                for s_ in [x for x in stagioni if x != 'estate']:
                    name = f'{base}_{s_}'; outp = os.path.join(OUT, 'objects', name + '.png')
                    if ex(outp): continue
                    print('-> albero', name, flush=True)
                    snow_ = TREE_SNOW.get(rg) if s_ == 'inverno' else None
                    d = obtain('tree_' + name, TREE_EDIT.format(n=snow_[n] if snow_ else REG[rg][3][s_]) + (SNOW_RULES if snow_ else '') + STYLE, ref=rawb)
                    if d:
                        rw = save_raw(d, 'tree_' + name); g = game_tree(base) if snow_ else None
                        fit_like(rw, g, outp) if g else fit_obj(rw, TREE, outp, bb)

    if 'moli' in cosa:   # triangolini di porticciolo (tessere di terreno molo_piatto / molo_dx / molo_sx, sopra il mare accanto alla citta')
        for name in MOLI:
            outE = os.path.join(OUT, 'terrain', f'estate_{name}.png'); rawE = os.path.join(RAW, f'terr_estate_{name}.png')
            if not ex(outE) or a.rifai or a.riprocessa:
                print('-> molo', name, flush=True)
                d = obtain(f'terr_estate_{name}', MOLO_PROMPT.format(style=STYLE), ref=molo_ref(name, os.path.join(RAW, f'ref_{name}.png')))
                if d: molo_cut(save_raw(d, f'terr_estate_{name}'), name, outE)
            for s_ in ('primavera', 'autunno'):   # stesso porticciolo
                if ex(outE): shutil.copy(outE, os.path.join(OUT, 'terrain', f'{s_}_{name}.png'))
            outI = os.path.join(OUT, 'terrain', f'inverno_{name}.png')
            if 'inverno' in stagioni and os.path.exists(rawE) and (not ex(outI) or a.rifai or a.riprocessa):
                print('-> molo inverno', name, flush=True)
                d = obtain(f'terr_inverno_{name}', SEASON_EDIT['inverno'] + "\n" + STYLE + "\nKeep the blue water and the exact triangle shape unchanged; snow only on the paving, barrels, crates and quay.", ref=rawE)
                if d: molo_cut(save_raw(d, f'terr_inverno_{name}'), name, outI)

    if 'oggetti' in cosa:
        for name, spec in OBJ.items():
            if name == 'muro_vert': continue   # fatto sotto, dal muro diagonale
            if a.solo and not any(name.startswith(x) for x in a.solo): continue
            outp = os.path.join(OUT, 'objects', name + '.png')
            if ex(outp): continue
            print('-> oggetto', name, flush=True)
            rref = os.path.join(RAW, RUIN_REF + '.png')
            mref = os.path.join(RAW, MARKET_REF + '.png')
            if name == 'rovine_casa' and os.path.exists(rref): d = obtain('obj_' + name, RUIN_EDIT + "\n" + STYLE, ref=rref)   # macerie: la casa riuscita, distrutta
            elif name == 'mercato' and os.path.exists(mref): d = obtain('obj_' + name, REF_NOTE + OPROMPT.format(sogg=spec[3]), ref=mref)   # mercato: stessa camera delle case
            else: d = obtain('obj_' + name, OPROMPT.format(sogg=spec[3]))
            if not d: continue
            rawp = save_raw(d, 'obj_' + name)
            base = fit_obj(rawp, spec, outp)
            if name in FR:
                variants(name, base, OUT)
                if name == 'muro_diag_dx':   # la diagonale opposta e' lo specchio
                    sx = ImageOps.mirror(base); variants('muro_diag_sx', sx, OUT)
            if name in DECOR_NEVE:   # versione invernale: generazione NUOVA e indipendente (non un fotoritocco/edit dell'immagine estiva), con la neve descritta fin dal soggetto
                outn = os.path.join(OUT, 'objects', name + '_neve.png')
                if not ex(outn):
                    soggn = spec[3] + " The whole object is blanketed in a layer of fresh white snow sitting on every upward-facing surface, small icicles where plausible, cold pale winter light."
                    if name in ('rovine_casa', 'mercato'): dn = obtain('obj_' + name + '_neve', SEASON_EDIT['inverno'] + "\n" + STYLE + "\nSfondo trasparente, nessun terreno.", ref=os.path.join(RAW, 'obj_' + name + '.png'))   # la stessa macerie con la neve
                    else: dn = obtain('obj_' + name + '_neve', OPROMPT.format(sogg=soggn))
                    if dn: fit_obj(save_raw(dn, 'obj_' + name + '_neve'), spec, outn)
            if name in DECOR_DIAG_DX:   # la diagonale opposta e' lo specchio (come per il muro), stesso trattamento per la versione con neve
                sxn = name.replace('_diag_dx', '_diag_sx'); outsx = os.path.join(OUT, 'objects', sxn + '.png')
                if not ex(outsx):
                    sx = ImageOps.mirror(base); sx.save(outsx)
                outsxn = os.path.join(OUT, 'objects', sxn + '_neve.png')
                if not ex(outsxn):
                    basen_path = os.path.join(OUT, 'objects', name + '_neve.png')
                    if os.path.exists(basen_path): ImageOps.mirror(Image.open(basen_path)).save(outsxn)
        if a.solo: print('Fatto (solo: ' + ' '.join(a.solo) + ').'); return
        # muro verticale: ridisegnato dall'IA partendo dal muro diagonale (stesso stile, ma senza prospettiva che si stringe)
        outv = os.path.join(OUT, 'objects', 'muro_vert.png'); rawd = os.path.join(RAW, 'obj_muro_diag_dx.png')
        if not ex(outv) and os.path.exists(rawd):
            print('-> oggetto muro_vert (dal muro diagonale)', flush=True)
            d = obtain('obj_muro_vert', VERT_EDIT + STYLE, ref=rawd)
            if d:
                base = fit_obj(save_raw(d, 'obj_muro_vert'), OBJ['muro_vert'], outv); variants('muro_vert', base, OUT)
    print(f'Fatto: carica il contenuto di {OUT}/ (terrain, bhouses, objects) nelle cartelle omonime del repo EuropaArt.')

if __name__ == '__main__': main()
