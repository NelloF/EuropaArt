"""Scarica da Wikimedia Commons le anteprime delle opere della galleria e crea un riquadro con tutte (nome della citta' sotto).
Uso:  python galleria_scarica.py            -> cartella galleria/ con le immagini e galleria/anteprima_*.png
      python galleria_scarica.py --rifai    -> riscarica tutto (960 px, la misura usata nel gioco)
      python galleria_scarica.py --solo Lille Marseille   -> riscarica solo quelle citta', anche se gia' presenti (va messo per ultimo)
      Scarta da sola immagini piccole (<900 px) o allungate oltre 2:1 e preferisce quelle a colori.
Richiede: pip install pillow"""
import json, os, sys, time, urllib.error, urllib.parse, urllib.request
from PIL import Image, ImageDraw, ImageFont

Q = {  # citta' -> ricerca su Commons (solo opere fino al 1829) (autore + soggetto, nella lingua dei titoli su Commons)
'Paris':'Hubert Robert Grande Galerie du Louvre 1796','Lyon':'David Portrait of Madame Recamier','Marseille':'Vernet Entrée du port de Marseille',
'Bordeaux':'Vernet port de Bordeaux','Brest':'Blarenberghe port de Brest','Nantes':'Ozanne Nantes 1776','Lille':'Watteau bombardement de Lille 1792',
'Strasbourg':'portrait Jean-Baptiste Kléber','Toulouse':'Carmontelle famille Calas','Metz':'Gérard portrait maréchal Ney',
'Nancy':'Van Loo Stanislas Leszczynski','Besançon':'Barbier-Walbonne Moncey','Ajaccio':'Gros Bonaparte au pont d\'Arcole','Avignon':'Claude-Joseph Vernet tempête',
'London':'Canaletto Thames and the City of London from Richmond House','Liverpool':'Stubbs Whistlejacket','Edinburgh':'Raeburn Skating Minister',
'Dublin':'James Malton Dublin','Gibilterra':'Trumbull Sortie Garrison of Gibraltar','Plymouth':'Eastlake Napoleon Bellerophon Plymouth',
'Glasgow':'John Knox Trongate Glasgow','Newcastle':'Ramsay portrait Thomas Bewick','Madrid':'Goya Third of May 1808','Barcelona':'Rigaud siege of Barcelona 1714',
'Valencia':'Vicente López Portaña retrato de Goya','Sevilla':'Murillo Immaculate Conception Soult','Bilbao':'Paret Vista de Bilbao','Las Palmas':'Westall Nelson wounded Tenerife',
'Palma':'Goya Jovellanos 1798','Ibiza':'Goya Family of Charles IV','Lisboa':'Pillement mouth of the Tagus Lisbon','Porto':'Passage of the Douro 1809',
'Faro':'Sequeira Junot protegendo Lisboa','Wien':'Bellotto Vienna from the Belvedere','Praha':'Dürer Feast of the Rosary','Budapest':'Geffels siege of Buda 1686',
'Milano':'Appiani Napoleone re d\'Italia','Lemberg':'Bellotto Wilanów palace','Zagreb':'Meytens Maria Theresia','Antwerpen':'Rubens self-portrait with Isabella Brant',
'Bruxelles':'Bruegel Census at Bethlehem','Luxembourg':'Luxembourg fortress view painting 18th century','Venezia':'Canaletto Bucintoro Ascension Day',
'Verona':'Veronese Martyrdom of Saint George','Zara':'Tiepolo Banquet of Cleopatra','Berlin':'Meynier entrée de Napoléon à Berlin',
'Breslau':'Anton Graff Friedrich der Große','Hamburg':'Runge Hülsenbeck children','Königsberg':'Becker Kant 1768','Gdańsk':'Daniel Chodowiecki oil painting',
'Leipzig':'Moshkov Battle of Leipzig','Köln':'Rubens Crucifixion of Saint Peter','Dresden':'Bellotto Dresden from the right bank of the Elbe',
'München':'Stieler Maximilian I Joseph','Regensburg':'Gautherot Napoléon blessé Ratisbonne','Nürnberg':'Dürer self-portrait 1500',
'Stuttgart':'Graff Friedrich Schiller','Frankfurt':'Tischbein Goethe in the Roman Campagna','Münster':'ter Borch Ratification Treaty of Münster',
'Kassel':'Kinson Jérôme Bonaparte','Trier':'Friedrich Wanderer above the Sea of Fog','Warszawa':'Bellotto View of Warsaw from the terrace of the Royal Castle',
'Kraków':'Stachowicz Kościuszko oath','Wilno':'Smuglewicz painting','Minsk':'Schweikart Kościuszko','Mitau':'Gros Louis XVIII',
'Kowno':'Napoleon crossing the Niemen 1812','Łuck':'Bacciarelli Jan III Sobieski','Kamieniec Podolski':'Schultz John III Sobieski',
'Żytomierz':'Bacciarelli Stanisław August coronation robes','Poznań':'Grassi Józef Poniatowski','Lublin':'Bacciarelli Union of Lublin','Grodno':'Bellotto Election of Stanisław August',
'Sankt-Peterburg':'Paterssen Palace Square','Moskva':'Alekseyev Red Square Moscow','Smolensk':'Albrecht Adam Smolensk 1812',
'Kharkov':'Borovikovsky Catherine II Tsarskoye Selo','Rostov':'Kiprensky portrait of Pushkin','Sevastopol':'Lampi portrait Potemkin',
'Riga':'Dawe Barclay de Tolly','Reval':'Karl von Kügelgen Estland','Kiev':'Dawe Kutuzov','Odessa':'Lawrence Duc de Richelieu',
'Nizhny Novgorod':'Ugryumov Mikhail Fyodorovich Romanov','Kazan':'Borovikovsky Derzhavin','Roma':'Panini Picture Gallery with Views of Ancient Rome',
'Napoli':'Volaire Eruption of Vesuvius','Palermo':'Palermo harbour Monte Pellegrino painting','Messina':'Messina earthquake 1783','Bari':'Gros Joachim Murat',
'Firenze':'Zoffany Tribuna of the Uffizi','Livorno':'Benvenuti Elisa Bonaparte','Genova':'Bronzino Andrea Doria as Neptune','Nizza':'Carle Van Loo Grand Turk concert mistress',
'Chambéry':'Françoise-Louise de Warens portrait','Cagliari':'Carlo Felice re di Sardegna ritratto','Ancona':'David Pope Pius VII',
'Bologna':'Raphael Ecstasy of Saint Cecilia','København':'Pocock Battle of Copenhagen','Christiania':'Dahl View from Vaekero near Christiania','Bergen':'Roselius Holberg',
'Trondhjem':'Denner Tordenskjold','Stockholm':'Pilo Coronation of Gustav III','Göteborg':'Elias Martin Göteborg 1787',
'Helsingfors':'Schoultz Svensksund','Åbo':'Roslin Gustav III','Vasa':'Gustav Vasa portrait painting','Umeå':'Hilleström kitchen',
'Luleå':'Hoffman Linnaeus Lapland dress','Amsterdam':'Rembrandt Night Watch','Rotterdam':'Holbein portrait of Erasmus','Groningen':'Avercamp Winter Landscape with Ice Skaters',
'Bern':'David Napoleon Crossing the Alps','Zürich':'Fuseli The Nightmare','Genève':'Ramsay Jean-Jacques Rousseau',
'Konstantiniyye':'Calkoen Ahmed III Rijksmuseum SK-A-4078','Atina':'Lusieri Athens','Selânik':'Liotard Turkish woman servant','Sofya':'Vanmour Turkish dance',
'București':'Luigi Mayer near Bucharest','Belgrad':'1789 Siege of Belgrade','İzmir':'Hochepied Smyrna Rijksmuseum','Halep':'Luigi Mayer Latachia',
'Lefkoşa':'Luigi Mayer Nicosia','Kandiye':'El Greco View of Toledo','İskenderiye':'Gros Battle of Abukir','Kahire':'Lejeune Battle of the Pyramids',
'Süveyş':'Girodet Revolt of Cairo','Kudüs':'Gros Bonaparte Visiting the Plague Victims of Jaffa','Tunisi':'Rubens Mulay Ahmad',
'El-Djazaïr':'Luny bombardment of Algiers','Tarabulus':'Stephen Decatur portrait Gilbert Stuart','Fès':'Kneller Moroccan ambassador',
'Rabat':'Seeman Moroccan ambassador','Marrakech':'Gezicht op Salee Rijksmuseum SK-A-1399','Tbilisi':'Erekle II of Georgia portrait','Kutaisi':'Solomon I of Imereti portrait',
'Torino':'Bellotto Turin Po bridge','Nalchik':'Circassian prince portrait painting','Maikop':'Orłowski Circassian',
}
FILE = {  # citta' -> file esatto su Commons (ha la precedenza sulla ricerca)
"Strasbourg": "File:General Jean Baptiste Kleber (Jean Guérin) - Nationalmuseum - 24145.tif",
"Łuck": "File:Vienna Battle 1683.jpg",
"Köln": "File:Gerrit Adriaensz. Berckheyde 005.jpg",
"Cagliari": "File:Attributed to Panealbo - Charles Emmanuel IV - Venaria Reale.png",
"Genova": "File:Anthonis van Dyck 016.jpg",
"Mitau": "File:Dorothea von Biron, Princess of Courland, Duchess of Dino, Talleyrand, and Sagan, known as Dorothée de Courlande or Dorothée de Dino.jpg",
"Süveyş": "File:Anne-Louis Girodet de Roussy-Trioson - La révolte du Caire (ca. 1810).jpg",
"Tarabulus": "File:Bombardment of Tripoli, 3 August 1804.tif",
"Smolensk": "File:Semion Shchedrin The Stone Bridge in Gatchina near Constable Square.jpg",
"Plymouth": "File:William Turner - Crossing the Brook.jpg",
"Groningen": "File:Hendrick Avercamp - Skating Scene - Google Art Project.jpg",
"El-Djazaïr": "File:De Ruyter and the Dutch fleet before Algiers, 1662.jpg",
"Trondhjem": "File:Johan Christian Dahl - Winter at the Sognefjord - Google Art Project.jpg",
"Torino": "File:Canaletto (I) 056.jpg",
"Roma": "File:Giovanni Paolo Panini - Interior of the Pantheon, Rome - Google Art Project.jpg",
"Lisboa": "File:Vue des jardins de Benfica 36235.JPG",
"Palermo": "File:Carl-rottman-1828bis.jpg",
"Luxembourg": "File:Van der Meulen Prise de Luxembourg.jpg",
"Vasa": "File:Gustav I of Sweden c 1550.jpg",
"Nizhny Novgorod": "File:Vocation of Mikhail Romanov (Grigoriy Ugryumov).jpg",
"Lemberg": "File:POL Warsaw Palac Ordynacki.jpg",
"Reval": "File:Caspar David Friedrich - Mondaufgang am Meer - Google Art Project.jpg",
"Helsingfors": "File:Sjöstrid-Svensksund - Sjöhistoriska museet - O 03930.tif",
"Bergen": "File:Johan Christian Dahl - Fiord Landscape - Landskap - KODE Art Museums and Composer Homes - BB.M.00791.jpg",
"Göteborg": "File:Kustlandskap - Elias Martin.jpg",   # scelto dall'utente; nel gioco e' tolto il filo bianco in basso (prima era lo stesso quadro di Stockholm)
"Stockholm": "File:Alexander Roslin - The Lady with the Veil (the Artist's Wife) - Google Art Project.jpg",
"Messina": "File:Jacob Philipp Hackert - Ansicht des Hafens von Messina (1791).jpg",
"Fès": "File:Muhammad ben Haddu Alattar.jpg",
"Rabat": "File:MoorishAmbassador to Elizabeth I.jpg",
"Kandiye": "File:El Greco - View of Toledo - Google Art Project.jpg",
"Porto": "File:Fuga de Soult da cidade do Porto.jpg",
"Kutaisi": "File:Alexander of Imeretia.jpg",
"Tbilisi": "File:Heraclius II of Eastern Georgia.jpg",
"Lefkoşa": "File:Illustration from Views in the Ottoman Dominions by Luigi Mayer, digitally enhanced by rawpixel-com 1.jpg",
'Lille': "File:Siège de Lille 1792.JPG",
'Marseille': "File:Claude-Joseph Verne - L'entrée du port de Marseille (1754).jpg",
}
UA = {'User-Agent': 'EuropaEmpireGallery/1.1 (https://github.com/NelloF/EuropaEmpire; game art preview script) python-urllib'}   # Wikimedia chiede un User-Agent con un contatto
def fetch(url, timeout=60):
    """GET con attesa e nuovi tentativi se Wikimedia risponde 429 (troppe richieste)."""
    wait = 5
    for _ in range(8):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r: return r.read()
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503): raise
            ra = e.headers.get('Retry-After'); w = int(ra) if ra and ra.isdigit() else wait
            print('    troppe richieste, aspetto', w, 's'); time.sleep(w); wait = min(wait * 2, 120)
    raise RuntimeError('troppi tentativi')
def api(params):
    """Chiamata all'API di Commons. Se Wikimedia risponde con un errore (server in ritardo, ricerca troppo occupata) aspetta e riprova,
    invece di trattarlo come 'nessun risultato'."""
    params = dict(params, maxlag=5)
    for t in range(6):
        j = json.loads(fetch('https://commons.wikimedia.org/w/api.php?' + urllib.parse.urlencode(params), 30))
        if 'error' not in j: return j
        print('    Wikimedia occupato (' + j['error'].get('code', '?') + '), riprovo tra', 5 * (t + 1), 's'); time.sleep(5 * (t + 1))
    return j
def get(url, path): open(path, 'wb').write(fetch(url))
def buona(ii):
    """Originale abbastanza grande (lato lungo >= 900 px) e proporzioni non oltre 2:1."""
    w, h = ii.get('width', 0), ii.get('height', 0)
    return max(w, h) >= 900 and w <= 2 * h and h <= 2 * w
def colori(dati):
    """True se l'immagine e' a colori (saturazione media sopra una soglia), False se e' grigia o seppia chiaro."""
    import io
    im = Image.open(io.BytesIO(dati)).convert('HSV').resize((64, 64))
    s = [px[1] for px in im.getdata()]
    return sum(s) / len(s) > 40

def main():
    big = '--grande' in sys.argv or '--rifai' in sys.argv; solo = sys.argv[sys.argv.index('--solo') + 1:] if '--solo' in sys.argv else []; d = 'galleria'; os.makedirs(d, exist_ok=True); info = {}
    for city, q in Q.items():
        fn = os.path.join(d, city + '.jpg')
        if solo and city not in solo: continue
        if os.path.exists(fn) and not big and city not in solo: print(city, 'gia\' scaricata'); continue   # si puo' rilanciare: riprende da dove si era fermato
        try:
            par = {'action': 'query', 'format': 'json', 'prop': 'imageinfo', 'iiprop': 'url|size', 'iiurlwidth': 960}
            if city in FILE: par['titles'] = FILE[city]
            else: par.update({'generator': 'search', 'gsrsearch': q + ' filetype:bitmap', 'gsrnamespace': 6, 'gsrlimit': 8})
            j = api(par)
            pages = sorted(j.get('query', {}).get('pages', {}).values(), key=lambda p: p.get('index', 0))
            if not pages: print('  nessun risultato:', city, '|', q); continue
            # scarta le immagini piccole (originale sotto ~900 px) o troppo allungate; tra le buone preferisce quelle a colori
            ok = [p for p in pages if 'imageinfo' in p and buona(p['imageinfo'][0])] or ([pages[0]] if city in FILE else [])
            if not ok: print('  nessuna immagine abbastanza grande/non allungata:', city, '|', q); continue
            scelta = None
            for p in ok[:4]:
                ii = p['imageinfo'][0]; dati = fetch(ii.get('thumburl') or ii['url'])
                if scelta is None: scelta = (p, dati)
                if city in FILE or colori(dati): scelta = (p, dati); break
                print('    in bianco e nero, provo la prossima:', p['title']); time.sleep(2)
            p, dati = scelta; ii = p['imageinfo'][0]; info[city] = {'file': p['title'], 'pagina': ii.get('descriptionurl')}
            if not os.path.exists(fn) or big or city in solo: open(fn, 'wb').write(dati)
            print(city, '->', p['title'], '(' + str(ii.get('width')) + 'x' + str(ii.get('height')) + ')')
            w0, h0 = ii.get('thumbwidth') or ii.get('width', 1), ii.get('thumbheight') or ii.get('height', 1)
            if w0 > 2.2 * h0 or h0 > 2.2 * w0: print('    ATTENZIONE: immagine molto allungata (' + str(w0) + 'x' + str(h0) + '), sul telefono si vedra\' piccola')
            if max(w0, h0) < 900: print('    ATTENZIONE: immagine piccola (' + str(w0) + 'x' + str(h0) + ')')
        except Exception as e: print('  errore', city, e)
        time.sleep(2)   # una richiesta ogni 2 secondi: Wikimedia limita chi scarica troppo in fretta
    old = json.load(open(os.path.join(d, 'galleria.json'), encoding='utf-8')) if os.path.exists(os.path.join(d, 'galleria.json')) else {}
    old.update(info); info = old
    json.dump(info, open(os.path.join(d, 'galleria.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    # riquadro: 8 per riga, nome della citta' sotto
    cities = [c for c in Q if os.path.exists(os.path.join(d, c + '.jpg'))]; tw, th, cols = 220, 170, 8
    try: font = ImageFont.truetype('arial.ttf', 14)
    except Exception: font = ImageFont.load_default()
    for part in range(0, len(cities), 48):
        cs = cities[part:part + 48]; rows = (len(cs) + cols - 1) // cols
        sheet = Image.new('RGB', (cols * (tw + 10), rows * (th + 30)), 'white'); dr = ImageDraw.Draw(sheet)
        for i, c in enumerate(cs):
            im = Image.open(os.path.join(d, c + '.jpg')).convert('RGB'); im.thumbnail((tw, th))
            x, y = (i % cols) * (tw + 10) + 5, (i // cols) * (th + 30) + 5
            sheet.paste(im, (x + (tw - im.width) // 2, y + (th - im.height) // 2)); dr.text((x + 2, y + th + 4), c, fill='black', font=font)
        out = os.path.join(d, 'anteprima_%d.png' % (part // 48 + 1)); sheet.save(out); print('riquadro:', out)

if __name__ == '__main__': main()
