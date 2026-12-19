# Ranked Draft Coach – Nachbau-Anleitung (für jede KI)

Stand: 19.12.2026 · App-Version 202612191621 · Live: https://eviltobi.github.io/draft-coach/
Quellcode komplett: https://github.com/EvilTobi/draft-coach (Code → Download ZIP)

> **So nutzt du dieses Dokument mit einer anderen KI**
> 1. Am genauesten: Lade das ZIP aus dem GitHub-Repo herunter und gib der KI die Dateien `core.js`, `index.html`,
>    `schnell.html`, `sw.js`, `scripts/update_data.py` (und bei Bedarf `data/stats.js`) zusammen mit diesem Dokument.
> 2. Ohne Dateien: Kopiere dieses Dokument komplett in den Chat und schreibe dazu:
>    „Baue diese Web-App genau nach dieser Beschreibung nach. Teil 1–9 beschreiben Ziel, Aufbau, Daten und Regeln,
>    Anhang A–B enthalten den Original-Code der App (JavaScript), Anhang C das Update-Skript (Python).
>    Übernimm Daten und Funktionen unverändert."
> 3. Die Statistiken (`data/stats.js`, ~700 KB) stehen nicht in diesem Text. Sie werden vom Update-Skript aus den
>    Quellen in Teil 4 erzeugt oder aus dem Repo übernommen.

---

## 1. Ziel der App

Draft-Hilfe für **Brawl Stars Ranked** (Sprache: Deutsch). Während der Draft-Phase im Spiel (auf dem iPad) gibt der
Nutzer am MacBook Map, eigene Position, Bans und Picks ein. Die App schlägt vor:
- welche Brawler gebannt werden sollen (und welche man offen lässt),
- welcher Brawler am besten gepickt wird, mit kurzen Gründen („Top-Pick #2“, „kontert Piper (+5 %)“, „Konter frei: Lou“),
- nach dem Draft: Gewinnchance beider Teams, Spielplan (wer geht auf wen, Lane) und Spieltipps („So spielt ihr“).

Der Draft muss **schnell** gehen (wenige Sekunden pro Pick). Gründe-Texte sind kurz (≤ 3 Wörter + Namen).
Große Schrift (aus Entfernung lesbar: Fließtext 17 px, Gründe ≥ 14 px, nichts unter 13 px).

## 2. Technik

- **Statische Web-App (PWA)** ohne Server, ohne Konto, ohne Build-Schritt, ohne Bibliotheken. Vanilla JS, HTML, CSS.
- Gehostet auf **GitHub Pages** (Branch `main`, Ordner `/`). Läuft offline (Service Worker) und lässt sich installieren.
- Dateien:
  - `core.js` – alle Daten (Brawler-Liste, Maps), alle Regeln und die Bewertung. Wird von beiden Seiten geladen.
    **Regeln nur hier**, beide Seiten müssen immer dieselben Daten und Regeln nutzen.
  - `index.html` – ausführliche Ansicht (Draft, Verlauf, Export, Changelog).
  - `schnell.html` – Schnellmodus (jeder Bann/Pick mit 1 Tipp auf Brawler-Bilder).
  - `data/stats.js` – `window.STATS = {...}`, erzeugt vom Update-Skript (nie von Hand ändern).
  - `data/buffies.js` – `window.BUFFIES`, welche Buffies auf Zweit-/Dritt-Accounts fehlen (optional).
  - `sw.js` – Service Worker: Seiten und `core.js` „erst Netz, dann Cache“, Rest „erst Cache“.
    Konstante `VERSION = "draft-coach-YYYYMMDDHHMM"`. **Bei jeder Änderung erhöhen**, sonst bekommen installierte
    Apps das Update nicht. `APP_VERSION` in `core.js` = derselbe Zeitstempel (ohne Präfix). Die App lädt `sw.js` frisch
    und zeigt „Neue Version verfügbar“, wenn sich die Version geändert hat.
  - `manifest.webmanifest`, `icons/` (App-Symbol), `icons/b/<name>.webp` (Brawler-Porträts 128 px, Name klein ohne
    Sonderzeichen, Quelle Fandom-Wiki „<Name> Portrait.png“), `maps/<map-name>.webp` (Map-Bilder, Fandom-Wiki).
  - `scripts/update_data.py` – lädt alle Statistiken (Python 3, nur Standardbibliothek, ~15 min).
  - `scripts/update_portraits.py` – lädt fehlende Brawler-Porträts.
- Speicher im Browser (localStorage, Präfix `rdc-`): Draft-Zustand (`rdc-state`, Schnellmodus `rdc-qstate`),
  Verlauf `rdc-hist` (max. 30 Drafts), Rang `rdc-rank`, Account `rdc-acct`, Export-Markierung `rdc-expmark`.
- Footer: Hinweis nach Supercell Fan Content Policy („nicht offiziell, nicht von Supercell unterstützt …“).

## 3. Ranked-Regeln (Spielkontext)

- 6 Modi mit je 4 Maps (Map-Pool siehe Anhang A, `DEFAULT_MAPS`): Gem Grab, Brawl Ball, Heist, Hot Zone, Knockout, Bounty.
- **Draft-Reihenfolge 1-2-2-1**: Team A pickt an Position 1, 4, 5; Team B an 2, 3, 6 (`ORDER = ["A","B","B","A","A","B"]`).
  Position 1 = First Pick, Position 6 = Last Pick.
- Vor den Picks bannt ab Diamond jeder Spieler 1 Brawler. Man sieht nur die Bans des eigenen Teams.
- Trial-Brawler (für alle spielbar, maxed), Season 52: Edgar, Pam, Janet, Clancy, Sandy, Draco (ändert sich je Season).
- Seasons starten am 3. Donnerstag im Monat, Balance-Änderungen meist donnerstags.
- Neue Brawler (Liste `NOT_YET_RANKED`) bleiben ausgeblendet, bis sie ≥ 100 Spiele in den Ranked-Daten oder
  Pro-Scrims haben.

## 4. Datenquellen und Update-Skript

Rang-Gewichtung aller Kennzahlen: **Pro 40 %, Masters III 35 %, Masters I+II 25 %**.
Kleine Stichproben werden zum Durchschnitt hin geschrumpft: `shrink(v, n, prior, k) = (v·n + prior·k)/(n + k)`
(Winrate je Gruppe k = 150; Matchups k = 30).

| Quelle | Abruf | Genutzt für |
|---|---|---|
| DraftMeta | `https://draftmeta.com/api/brawl-stars/battle-stats?endpoint=bans&rank=pro` bzw. `masters-iii` bzw. `masters-i,masters-ii` bzw. `legendary`, optional `&map=<Name>` | Pick-, Win-, Banrate je Rang, gesamt und je Map, letzte 7 Tage. Legendary separat (Rang-Schalter). Brawler-IDs = Supercell-IDs (Namen notfalls über die offizielle Brawl-Stars-API `/v1/brawlers`). |
| Brawl Atlas | `https://brawlstars-atlas.pages.dev/assets/data.json` | Siegmodell (Logit, Vektoren w, syn, att, def, ctx, map, mode, v_skill, Skill je Rang; Pro = Masters III) und Map-Winrates je Rang (Rangskala 19–21 = Masters I–III, 22 = Pro). |
| Corestats | `https://corestats.pro/scrims?date=YYYY-MM-DD` (RSC-Payload), letzte 9 Tage | Pro-Scrims: Picks, Siege, Bans, Matchups, Kombis. |
| BrawlLab | `https://brawllab.gg/analytics/brawler_matchups?brawler_id=…`, `/analytics/brawler_teammates?brawler_id=…` | Matchups und Synergien (rang-unabhängig, Gewicht 0,15 bzw. 0,3). |
| BrawlPick | `https://www.brawlpick.app/brawlers/<slug>/counters` („vs expected“) | Matchups (Gewicht 0,15). |
| Brawlytics | `https://brawlytics.pro/ranked/meta` (+ `?mode=gem_grab` …, `?map=<slug>`), nur HTML (`data-picks`, `data-winrate`, „Overview Games N“); robots.txt verbietet `/api/` | Top-1.500-Ranked-Spieler, 14 Tage, ~300.000 Spiele. Pick- und Winrate fließen in Pro und Masters III ein, je Spiel halbes Gewicht. Ban-% NICHT nutzen (stammt aus Turnieren). |
| Fandom-Wiki | brawlstars.fandom.com/wiki/Ranked | Map-Pool, Trial-Brawler, Map-Bilder, Porträts. |

Nicht nutzbar: Brawlify (blockt Bots, nicht umgehen), BrawlDraft (eigener API-Host). Keine Quelle liefert
Winrates je Pick-Position oder eine First-Pick-Rate.

**Zusammenführen (je Brawler und je Map):**
- Je Rang-Gruppe: Winrate geschrumpft (k = 150), Pickrate = Anteil der Spiele mit diesem Brawler (Summe aller ≈ 6),
  Banrate. Pro-Gruppe zusätzlich mit Pro-Scrims gemischt: `wr = (wr_ranked·(n+150) + scrimWr·p)/(n+150+p)`,
  `scrimWr = (Siege + 5)/(Picks + 10)`; pr/br = Mittel aus Ranked und Scrim-Anteil.
- Gesamtwert = 0,4·Pro + 0,35·M3 + 0,25·M1+2.
- Je Map: DraftMeta-Map-Werte und Atlas-Map-Winrates nach Spielzahl gemischt, dazu Brawlytics je Map.
- Matchups `vs["A|B"] = [Winrate-Vorteil von A gegen B, Spiele]` aus Corestats (0,4), BrawlLab (0,15), BrawlPick (0,15).
  Synergien `syn["A|B"]` (alphabetisch) aus Corestats (0,4) und BrawlLab (0,3).

**Format `window.STATS`:**
```
{ generated, weights:{pro:.4,m3:.35,m12:.25}, sources:{…Zeiträume, Spielzahlen…},
  brawlers:{ "<Name>":{wr,pr,br,n, g:{pro:[wr,pr,br,n], m3:[…], m12:[…]}, scrim:[picks,siege,bans]} },
  maps:{ "<Map>":{ "<Name>":{wr,pr,br,n} } },
  leg:{ drafts, all:{…}, maps:{ "<Map>":{ "<Name>":[pr,wr,n] } } },
  vs:{ "A|B":[vorteil,spiele] }, syn:{ "A|B":[vorteil,spiele] },
  model:{ names:[…], w:[…], syn:[[…]], att:[[…]], def:[[…]], ctx:[[…]], maps:{map:[…]}, modes:{gemGrab:[…],…},
          vskill:[…], skillW } }
```

**Wöchentliches Update** (montags früh): Skript läuft nur, wenn genug neue Daten da sind, sonst Exit-Code 3 ohne
Änderung: letztes Update ≥ 5 Tage alt; DraftMeta (≥ 5.000 Masters-Drafts) oder Brawlytics (≥ 50.000 Spiele) frisch;
mindestens 2 frische Quellen (DraftMeta, Brawlytics, Corestats ≥ 200 Scrims, neueres Atlas-Fenster); Masters-Drafts
nicht unter 40 % des letzten Stands (Season-Reset). `FORCE=1` erzwingt das Schreiben. Fällt DraftMeta aus, bleiben die
alten Legendary-Werte. Das Skript erhöht `VERSION`/`APP_VERSION` und trägt „Daten aktualisiert“ im Changelog ein.
Optional `DRAFT_CACHE=<neuer leerer Ordner>` als Download-Zwischenspeicher (nie einen alten Ordner wiederverwenden).

## 5. Brawler-Stärke („Meta“) und Map-Daten in der App

- Jeder Brawler aus `RAW` (Anhang A): `Name|Klasse|Range|Tags|Meta`.
  Klassen: T Tank, A Assassine, D Damage Dealer, M Marksman (Sniper), R Artillerie (Werfer), C Controller, S Support.
  Range 1 kurz, 2 mittel, 3 lang. Tags: w Wandbrecher, h Heilung/Schild, k Kontrolle (Stun/Rückstoß/Zug),
  at Anti-Tank, z Zonen, v Busch-Sicht, m Mobilität, b Burst.
- Meta aus den Daten: `pres = min(1, pr + br)`; `ms = clamp(3..10, 4,2 + 6·√(pres/0,8) + (wr − 0,5)·25)`;
  `meta = 0,2·Meta_RAW + 0,8·ms`. Nutzer-Top-Meta (`USER_META`) mindestens 9.
- Maps (`DEFAULT_MAPS`): `[Name, Modus, open 0–2, walls 0–2, bush 0–2, kuratierte Top-Picks]`. Mit Daten
  (> 20 Brawler) werden die Top-Picks ersetzt durch die 8 besten nach
  `mapPower = (wr − 0,5)·n/(n+300)·10 + √(pr+br)·3` (nur n ≥ 50).
- `mapPr(map,n)` = Pickrate auf der Map; `enemyPr` = höhere von Masters+ und Legendary (was Gegner wirklich picken).
- Rang-Schalter „Dein Rang: Legendary · Masters+“ (Standard Legendary). Bei Legendary: Map-Winrate 50/50 aus Masters+
  und Legendary (ab 300 Legendary-Spielen; bei < 300 Masters+-Spielen steigt der Legendary-Anteil bis 100 %).

## 6. Bewertung (Überblick, exakter Code in Anhang C)

**Grundwert** `power = meta·0,55 + mapFit`.

**mapFit (Map-Passung):**
- Modus-Passung je Klasse (`MODE_FIT`), Wandbrecher in Brawl Ball/Heist +0,5.
- Map-Aufbau (o = open−1, w = walls−1, bu = bush/2): Marksman 1,5o − w; Damage mit Range 3 +o;
  Tank −1,5o + 0,5w + 0,5bu; Assassine −o + 0,5w + bu; Werfer −o + 1,5w; Tag v +bu.
- Top-Pick der Map Platz i: +(3 − 0,25·i), in Heist halb. `MAP_BONUS` je Map.
- Map-Winrate (ab 40 Spielen): (wr − 0,5)·10 (Heist ·15, Knockout ab 500 Spielen ·18) + min(1,2; 1,5·√(pr+br)).
- „Kaum gespielt“ (Pickrate < 3,5 % −2,5; < 1,5 % −4,5; ≤ 1,0 % −9; < 0,5 % −11), außer Top-Picks und MAP_BONUS.
  Eigener Pick: Abzug halb, wenn Legendary-Pickrate ≥ 5 % und Winrate ≥ 50 % („Legendary-Pick“).
- Sonderregeln: Heist + dps ≥ 3 + Map-Winrate ≥ 50 % → +1 „viel Schaden“; Mr. P in Hot Zone −1; Surge in Heist −2
  („Upgrade schwer“, Hot Potato/Kaboom Canyon −1); 8-Bit in Heist und Rico auf Maps mit vielen Wänden nie negativer
  Map-Aufbau.

**score(name, map, mates, enemies, slot, team)** = power + Konter + Team + Absicherung + Sonderregeln + Modell:
- Gewichte je Position (`slotPlan`): Konter-Gewicht Last Pick 1,6; Pick 4/5 1,15; Pick 2/3 1,3; First Pick 0.
  Absicherungs-Gewicht nach noch kommenden Gegner-Picks.
- **Konter** (`counter(b,e)`): Klassen-Faustregeln (z. B. Assassine > Werfer +1,5), Nutzer-Konterlisten
  (`COUNTERED_BY` hart +1,6, `SOFT_COUNTERS` +0,8, `SIT_COUNTERS` +0,4, `NO_COUNTER` streicht), Matchup-Daten
  (ab 500 Spielen ·15, sonst ·10) und Atlas-Modell (·5 bzw. ·10). Gründe „kontert X (+n %)“ / „schwach gegen X“.
- **Team**: Kombi-Daten und Modell-Synergie ·8; doppelte Rolle −1,2; fehlende Reichweite/Support/Wandbrecher +.
- **Absicherung** (`threats`): Wie anfällig ist das Team für Assassinen (A), Werfer (R) und Tanks (T)? Gewinn durch den
  Pick ·Absicherungs-Gewicht ·1,6. Gründe „Schutz vor Assassinen“, „anfällig: Werfer“.
- **Offene Konter** (`freeCounters`, `hardC`): Solange Gegner noch picken, Abzug für freie harte Konter (Wert ≥ 0,8,
  nur Konter mit ≥ 1,5 % Pickrate auf der Map, gewichtet nach Meta des Konters): bester ×1,5, nächste drei ×0,35,
  max. −7, First Pick ×0,35. Alle harten Konter weg: +1,5 „Konter alle weg“.
- **Position**: First Pick = schwer zu kontern (Atlas-Modell: Siegchance nach dem besten Gegner-Konter unter den
  40 stärksten freien Brawlern, als Perzentil, (q − 0,5)·3); Blind-Picks (`BLIND`) +0,8; Tanks −0,6.
  Pick 4/5 mit Gegner-Last-Pick = Team-Check (Schutz vor Assassinen, Werfern, Tanks). Last Pick = Konter gegen alle.
- **Modell**: Verbesserung der Draft-Siegchance (Atlas-Logit) ·40.
- **Account**: eigener Pick −0,8 je fehlendem Buffy, −25 wenn nicht bereit (Power < 11, Hypercharge fehlt).

**banPlan(map)** – je nach Position:
- First Pick: die 2 stärksten (ohne Last-Pick-Brawler) offen lassen, Konter dieser beiden bannen.
- Team A (Pos. 4/5): den stärksten offen lassen, Last-Pick-Gefahren bannen (Assassinen, Werfer, Last-Pick-Brawler,
  Anti-Tanks in Ball/Heist).
- Team B (Pos. 2/3): stärkste Brawler/Blind-Picks bannen. Last Pick: stärkste Blind-Picks bannen.
- Wert = power(als Gegner) + Banrate·5 + (Map-Winrate − 0,5)·n/(n+300)·100 (nur ab 5 % Pickrate) + Boni
  (`BAN_BONUS`, Squeak, Gray+Emz …).

## 7. Regelkatalog (Nutzer-Wünsche, alle im Code von Anhang C umgesetzt)

- Assassinen vor allem spät (Pick 1–3 abwerten). Auf offenen Maps und gegen ≥ 2 Sniper abwerten. Beim Last Pick
  erlaubt, wenn die Gegner weder Wallbreak noch Schutz (Tank, Nahkampf-Damage, Kontrolle, Anti-Assassine) haben;
  Last Pick ohne Assassine im Team +1,5. Assassinen mit Map-Pickrate ≤ 3 % als Last Pick −3.
- Assassinen an Pick 4/5 vor dem Gegner-Last-Pick abwerten (Knockout/Bounty stärker), halb, wenn sie laut Daten alle
  sichtbaren Gegner schlagen (≥ +2 %, ≥ 150 Spiele). Melodie ab Pick 4 +2, an Pick 1–3 −2.
- Pick 4/5 mit Gegner-Last-Pick: Brawler, die eine der 4 wahrscheinlichsten freien Assassinen (Meta ≥ 6) hart kontern,
  +1,5/0,8/0,5/0,4 („stoppt X“). Ist das Team an Pick 5 schon anfällig (A ≥ 0,75): Konter ×1,5, wer nicht absichert
  −8 („keine Assassinen-Abwehr“), wer absichert +3 + (Map-Winrate − 50 %)·40 (0,5–4).
- Werfer-Schutz: Gegner hat Last Pick → Team braucht Schutz vor Werfern (Assassine, eigener Werfer, Mr. P, schnelle
  HP-Brawler, Space Maker ab 3,5 % Pickrate, Wandbrecher auf Maps mit Wänden, nicht Tanks): +1,5 „stoppt
  Werfer-Last-Pick“, an Pick 5 ohne Schutz −3.
- Zwei Werfer (Klasse R) nur als eigener Last Pick und ohne Gegner-Assassinen (Mr. P/Willow zählen halb).
  Werfer an Pick 1–3 abwerten, solange starke Assassinen frei sind.
- Tanks in Knockout/Bounty stark abgewertet; Tanks an Pick 4/5 vor Gegner-Last-Pick Abzug für freie `TANK_HARD`.
  Gegner mit wenig Schaden (Stu, Mr. P, Tick, Ollie, Gene …): Tank mit viel HP stark (+ Heiler/Max), kleiner Bonus,
  wenn Gegner einen Tank-Killer hat. Tank +2 gegen Space Maker, wenn Gegner keinen Anti-Tank hat.
- Anti-Tank in Gem/Ball/Hot Zone/Heist: Team ohne Anti-Tank → +2,5 an Pick 4/5 bzw. dritter Team-Pick, sonst −1,5;
  schon 2 Anti-Tanks −2.
- Frank: offene Map/Heist −1,5; freier harter Konter (`FRANK_HARD`) vor Gegner-Pick −15, Konter beim Gegner −6.
- Hank: Gegner-Wallbreak −3; Griff/Frank/Colette frei −3. Dynamike gegen Hank +8.
- Bolt nur als eigener Last Pick (sonst −10), auch dann −10 gegen Lou, Charlie, Colette.
- Gigi nur ab Pick 4, wenn Gegner viele Projektile haben (`MULTI_PROJ`), sonst −3. Gegner hat Gigi: MULTI_PROJ außer
  Griff −2,5 („füttert Gigi“).
- Mr. P: Gegner mit mittlerer Range/viel HP füttern seine Super (bis +1,5); Gegner-Sniper auf offenen Maps Abzug
  (nicht Vince). Mr. P kontert Einzelschuss-Sniper (`MRP_PREY`). Ash kontert Einzelschuss-Brawler (`ASH_PREY`).
- Offene Map + Gegner-Sniper: 8-Bit −8, Lou −4. Colette gegen Piper/Brock/Mandy/Belle −1. Griff gegen Range-1-Gegner
  +1,5. Nita bei wenig Büschen ohne Gegner-Tank −2. Darryl an Pick 4/5 mit freier Colette −3.
- 8-Bit in Heist: Brock und Colette beide frei −1,5, beide weg +1,5. Colette zählt in Heist nicht als reiner Last Pick.
- Heist gegen Chuck: Verteidiger (`CHUCK_DEFENDERS`) −2,5 (nicht, wenn Gegner auch Assassine hat), `HEIST_HYPER` +1,5.
  Chuck außerhalb von Heist/Hot Zone −8, als eigener Pick −1,5. Shelly in Heist −4 bis −10.
- Gray + Emz in Hot Zone (außer Parallel Plays) als Kombi; Lou/Bo stoppen sie.
- Squeak (Lieblings-Brawler des Nutzers): auf Maps mit Pick-Rang ≤ 12 +3 als Pick, +2,3 als Bann.
- Scouts (Squeak, Gene, Bo, Tara) +1,5 auf Busch-Maps, wenn noch kein Scout im Team.
- Edgar kontert Juju hart, außer auf Wasser-Maps (Parallel Plays). El Primo ist kein Konter gegen Vince (außer auf
  sehr engen Maps als Last Pick).
- Grundsatz: Nutzer-Erfahrung geht vor Daten, aber Creator-Aussagen werden immer gegen Daten geprüft.

## 8. Oberfläche

**Beide Seiten** (gleiche Optik): Map-Auswahl als Raster (eine Spalte je Modus, große Modus-Überschrift, Bilder 52 px,
1 Klick; klappt nach der Wahl ein, „Map ändern“/„Neuer Draft“ öffnet). Position „Du bist 1–6“ im gelben Kasten mit
„Team: 1·4·5“; eigene Team-Felder blau, Gegner rot. „Neuer Draft“ setzt die Position zurück, der Positions-Kasten
blinkt, bis eine gewählt ist. Rang-Schalter und Account-Knöpfe („Maxed“, Zweit-, Dritt-Account) im Kopf.
Seitenrand 18 px, Inhalt max. 1920 px. Kein waagrechtes Scrollen auf dem iPhone.

**Schnellmodus (`schnell.html`)**: Bann-Phase als gelber Kasten: Kopfzeile (offen lassen – anklickbar, gebannte,
Suchfeld; Enter bannt den ersten Treffer), darunter genau 2 volle Reihen Bann-Kacheln (52 px hoch, min. 185 px breit,
Handy ≤ 520 px: 2 Spalten × 3 Reihen, Gründe gekürzt). Beim Tippen in die Suche nicht neu zeichnen, wenn sich nur
die Höhe ändert (Handy-Tastatur). Gegner-Picks: Raster der häufigsten Picks der Map. Eigene Picks: Top 6 als
2-Spalten-Raster, Karten komplett anklickbar, Plätze 7–9 aufklappbar. Rechts Vorschau auf den nächsten eigenen Pick
(große Schrift). Hauptbereich 1,65fr/1fr.

**Ausführliche Ansicht (`index.html`)**: Top 6 Vorschläge (ab 1200 px als 2-Spalten-Raster), Gründe max. 2 Zeilen,
Bans mit Bildern, Draft-Spalten 3fr/8fr, Hinweis „Bester Schutz vor Assassinen: X“, Verlauf, Export, Changelog
(aufklappbar unter dem Verlauf, neuester Eintrag oben, einfache Sätze).

**Nach dem Draft**: Gewinnchance beider Teams (Atlas-Modell), Spielplan (Gegenüber nach bestem Matchup, Lane je
Klasse/Modus `LANE`, Tipps `TIP`/`PLAY_TIPS`), „So spielt ihr“ (`teamHint`). Sobald das eigene Team komplett ist und
der Gegner noch pickt: „So spielt ihr (vorläufig)“.

**Verlauf und Export**: fertige Drafts automatisch speichern (max. 30) mit Sieg/Niederlage, Notiz, Öffnen, Löschen.
Export „Neu seit letztem Export“/„Heute“/„Alle“ als Text: Picks, Bans, Notiz und je eigenem Pick Platz + Top 5 +
Gründe (mit aktuellen Regeln neu berechnet) sowie „Damals angezeigt“. Den Text fügt der Nutzer im KI-Chat ein, die KI
wertet aus und schlägt Regeländerungen vor (immer gegen Daten prüfen).

## 9. Optional: Ranked-Tracking über das Kampfprotokoll

`scripts/ranked_log.py` liest die letzten 25 Kämpfe eines Accounts über die offizielle Brawl-Stars-API
(developer.brawlstars.com, Key ist an eine IP gebunden; Proxy z. B. von RoyaleAPI). Ranked = `battle.type ==
"soloRanked"`. Enthält Bans beider Teams, Kills, Schaden, Star Player. Playertags und API-Key gehören nie in
öffentliche Dateien.

---

## Anhang A: core.js (komplett: Brawler-Liste RAW, Maps, alle Listen und die Bewertung)

Original-Datei, unverändert. Erwartet vorher `data/stats.js` (`window.STATS`) und optional `data/buffies.js`. Die Seiten rufen u. a. `banPlan(curMap())`, `score(...)`, `teamHint(...)`, `gamePlan(...)`, `recordDraft()` auf.

```js
// Ranked Draft Coach: Daten, Regeln und Bewertung (gemeinsam für index.html und schnell.html)
// ---------- Daten ----------
// Klasse: T Tank, A Assassine, D Damage Dealer, M Marksman, R Artillerie, C Controller, S Support
// Range 1 kurz, 2 mittel, 3 lang. Tags: w Wandbrecher, h Heilung/Schild, k Kontrolle (Stun/Knockback/Pull), at Anti-Tank, z Zonen, v Busch-Sicht, m Mobilität, b Burst
const RAW = `Shelly|D|1|at k|6
Colt|D|3|w|6.5
Bull|T|1|at|6.5
Brock|M|3|w|6
Rico|D|3|b|6
Spike|D|2|z at|6.5
Barley|R|2|z|6
Jessie|C|2|z|6
Nita|D|2|z|6
Dynamike|R|2|w b|6.5
El Primo|T|1|w k|6
Mortis|A|1|m|6
Crow|A|2|m|6.5
Poco|S|2|h|6
Bo|C|3|v z|6.5
Piper|M|3|b|8
Pam|S|2|h|6
Tara|C|2|v k|6.5
Darryl|T|1|w m|6
Penny|C|2|z|6
Frank|T|1|w k|6.5
Gene|C|2|k|8
Tick|R|2|z|7
Leon|A|2|m b|7
Rosa|T|1|v|6
Carl|D|2||6
Bibi|T|1|k|6.5
8-Bit|D|3|at|6.5
Sandy|C|2|z v|8
Bea|M|3|at|6.5
Emz|C|2|z|7
Mr. P|C|2|z|8.5
Max|S|2|m|7
Jacky|T|1|w|6
Gale|C|2|k|8
Nani|M|3|b|6.5
Sprout|R|2|z|6.5
Surge|D|2|m|6.5
Colette|D|2|at|7
Amber|C|3|z|9
Lou|C|2|k z|8
Byron|S|3|h|7
Edgar|A|1|m|6.5
Ruffs|S|3|w|7
Stu|A|2|m|7
Belle|M|3||8
Squeak|C|2|z|7.5
Grom|R|2|z|7
Buzz|A|1|k m|6.5
Griff|D|2|at|6.5
Ash|T|1||6
Meg|T|2||6.5
Lola|D|2||6.5
Fang|A|1|k m|7
Eve|D|2||6
Janet|M|3|m|7
Bonnie|M|3|m|6.5
Otis|C|2|k|7
Sam|A|1|m|6
Gus|S|3|h|7
Buster|T|1||6.5
Chester|D|2||6
Gray|S|2|m|6.5
Mandy|M|3||8
R-T|D|3||8
Willow|R|2|k|6.5
Maisie|M|3|at|7
Hank|T|1||6.5
Cordelius|A|2||6.5
Doug|S|1|h|6
Pearl|D|2||6.5
Chuck|C|2|m|6
Charlie|C|2|k|7
Mico|A|1|m|6.5
Kenji|A|1|m|8
Moe|D|2||6.5
Clancy|D|2||7
Berry|R|2|h|6.5
Lily|A|1|m|7
Draco|T|1||6.5
Angelo|M|3||6.5
Melodie|A|1|m|8
Larry & Lawrie|R|2||7
Kit|S|1|m|7
Mina|D|2|m|7
Ziggy|R|3|z|6.5
Gigi|A|1|m|6.5
Juju|R|2|z|7
Shade|A|1|m|9
Meeple|C|2|z|6.5
Ollie|T|1|k|7
Lumi|D|2||7
Finx|C|2|z|7
Jae-yong|S|2|h|6.5
Kaze|A|1|m|7
Alli|A|1|m|7
Trunk|T|1||8.5
Pierce|M|3||7
Wendy|S|3|h|9.5
Cosmo|C|3|z|9.5
Vince|D|3||10
Damian|T|1|k|8.5
Bolt|T|1||8.5
Thunder Frogs|R|3|z m|6
Rey|M|3||7.5
Ruby|D|3||7.5
Nori|A|2|m|7.5
Sirius|C|3|z|7
Najia|D|2||6.5
Glowy|S|3|h|6.5
Starr Nova|A|2|m|6.5`;
const CLS = {T:"Tank",A:"Assassine",D:"Damage",M:"Marksman",R:"Artillerie",C:"Controller",S:"Support","?":"unbekannt"};
const B = {};
RAW.split("\n").forEach(l=>{const [n,c,r,t,m]=l.split("|");B[n.toLowerCase()]={name:n,cls:c,range:+r,tags:t?t.split(" "):[],meta:+m}});
let NAMES = Object.values(B).map(b=>b.name).sort((a,b)=>a.localeCompare(b));
const get = n => B[n.toLowerCase()] || {name:n,cls:"?",range:2,tags:[],meta:6,custom:true};

const MODES = {gem:"Gem Grab",ball:"Brawl Ball",heist:"Heist",hz:"Hot Zone",ko:"Knockout",bounty:"Bounty"};
// open/walls/bush: 0..2
const DEFAULT_MAPS = [
 ["Hard Rock Mine","gem",1,2,1,"Gene,Amber,Cosmo,Mr. P,Tick,Gale,Sandy,Lou"],
 ["Gem Fort","gem",1,2,1,"Gene,Tick,Cosmo,Amber,Gale,Mr. P,Wendy"],
 ["Undermine","gem",2,1,2,"Piper,Belle,Vince,Mandy,Gene,R-T,Amber"],
 ["Double Swoosh","gem",1,1,2,"Sandy,Tara,Bo,Gene,Cosmo,Kenji"],
 ["Center Stage","ball",1,1,1,"Gale,Shade,Damian,Kenji,Melodie,Bolt,Trunk,Frank"],
 ["Pinball Dreams","ball",1,2,0,"Gale,Tick,Bolt,Trunk,Shade,Frank,Lou"],
 ["Sneaky Fields","ball",1,0,2,"Shade,Mortis,Damian,Kenji,Rosa,Tara,Gale"],
 ["Triple Dribble","ball",0,2,1,"Tick,Gale,Grom,Bolt,Mr. P,Trunk"],
 ["Safe Zone","heist",2,1,0,"Colt,Vince,R-T,Piper,Brock,Mandy"],
 ["Hot Potato","heist",0,1,1,"Bull,Darryl,Colt,Trunk,Damian,Bolt"],
 ["Kaboom Canyon","heist",1,1,1,"Colt,Vince,Brock,Dynamike,R-T,Bolt"],
 ["Bridge Too Far","heist",1,1,1,"Vince,Colt,Bolt,Mandy,Kenji,R-T"],
 ["Dueling Beetles","hz",1,1,1,"Amber,Emz,Mr. P,Lou,Cosmo,Sandy"],
 ["Open Business","hz",2,0,1,"Amber,Mr. P,Lou,Piper,Gene,Cosmo"],
 ["Parallel Plays","hz",1,1,1,"Amber,Emz,Sprout,Mr. P,Wendy,Spike"],
 ["Ring of Fire","hz",2,0,2,"Amber,Tick,Lou,Cosmo,Mr. P,Grom"],
 ["Belle's Rock","ko",1,1,1,"Belle,Piper,Mandy,Vince,Gene,Byron,Wendy"],
 ["New Horizons","ko",2,1,1,"Piper,Mandy,Belle,Vince,Pierce,Byron,Angelo"],
 ["Out in the Open","ko",2,0,2,"Piper,Mandy,Belle,Vince,Angelo,Byron"],
 ["Flaring Phoenix","ko",1,1,1,"Mandy,Belle,Gene,Vince,Kenji,Wendy"],
 ["Shooting Star","bounty",2,0,1,"Piper,Mandy,Belle,Vince,Bea,Angelo"],
 ["Hideout","bounty",0,2,1,"Tick,Grom,Mr. P,Juju,Larry & Lawrie,Shade"],
 ["Layer Cake","bounty",1,2,0,"Grom,Tick,Sprout,Mandy,Gene"],
 ["Dry Season","bounty",1,1,1,"Belle,Gene,Vince,Leon,Kenji,Sandy"],
].map(([name,mode,open,walls,bush,p])=>({name,mode,open,walls,bush,picks:p.split(","),img:"maps/"+name.toLowerCase().replace(/[^a-z0-9]+/g,"-").replace(/^-|-$/g,"")+".webp"}));
const TRIAL = ["Edgar","Pam","Janet","Clancy","Sandy","Draco"]; // Ranked Season 52 (ab 17.12.2026): für alle maxed spielbar

const MODE_FIT = {
 gem:{T:0,A:0,D:.5,M:.5,R:.5,C:1.5,S:1.5},
 ball:{T:1.5,A:1,D:.5,M:-1,R:.5,C:1,S:0},
 heist:{T:.5,A:.5,D:2,M:.5,R:.5,C:-.5,S:-1},
 hz:{T:.5,A:-.5,D:.5,M:0,R:1,C:2,S:1},
 ko:{T:-3.5,A:0,D:.5,M:2,R:1,C:.5,S:1},
 bounty:{T:-3,A:.5,D:.5,M:2,R:1,C:.5,S:.5}
};
const ORDER = ["A","B","B","A","A","B"];

// ---------- Speicher ----------
const store = {
  get(k,d){try{const v=localStorage.getItem("rdc-"+k);return v?JSON.parse(v):d}catch(e){return d}},
  set(k,v){try{localStorage.setItem("rdc-"+k,JSON.stringify(v))}catch(e){}}
};
let customMaps = store.get("custom",[]);
let disabled = new Set(store.get("disabled",[]));
const allMaps = () => DEFAULT_MAPS.concat(customMaps);
const poolMaps = () => allMaps().filter(m=>!disabled.has(m.name));

const S = {mode:"all", map:"Hard Rock Mine", pos:3, bans:["Vince","Cosmo"], picks:["Amber","Gene",null,null,null,null]};
const STATE_KEY = window.RDC_STATE_KEY || "state"; // Schnellmodus: eigener Draft-Zustand
const saved = store.get(STATE_KEY,null);
if(saved){Object.assign(S,saved)}
if(!allMaps().some(m=>m.name===S.map))S.map="Hard Rock Mine";
const save = () => store.set(STATE_KEY,S);
const newId = () => Date.now().toString(36)+Math.random().toString(36).slice(2,6);
if(!S.did) S.did=newId();
let HIST = store.get("hist",[]);
// Export-Markierung: Stand jedes Drafts beim letzten Export (neu oder geändert = Ergebnis/Notiz/Picks anders)
let EXPMARK = store.get("expmark",{});
const histSig = h => JSON.stringify([h.res||"",h.note||"",h.picks,h.bans]);

// ---------- Daten (data/stats.js, erzeugt von scripts/update_data.py) ----------
// Rang-Gewichtung: Pro 40 %, Masters III 35 %, Masters I+II 25 %. Quellen: DraftMeta, Brawl Atlas, Corestats, BrawlLab, BrawlPick
const APP_VERSION = "202612191621"; // = VERSION in sw.js (ohne "draft-coach-")
const ST = window.STATS || {brawlers:{},maps:{},vs:{},syn:{},model:null,sources:{},weights:{pro:.4,m3:.35,m12:.25}};
const pct=x=>Math.round(x*100)+"%";
const pct1=x=>(x*100).toFixed(1).replace(".",",")+"%";
const sgn1=x=>(x>=0?"+":"−")+Math.abs(x*100).toFixed(1).replace(".",",")+"%";
const USER_META=["Lou","Vince","Amber","Melodie","Mr. P","Gale","Colette","Rico","Chester","Mandy"]; // Top-Meta laut Nutzer
Object.values(B).forEach(b=>{
  const d=ST.brawlers[b.name];
  if(d){ b.st=d;
    const pres=Math.min(1,(d.pr||0)+(d.br||0));
    const ms=Math.max(3,Math.min(10,4.2+6*Math.sqrt(pres/.8)+(d.wr-.5)*25));
    b.meta=+(.2*b.meta+.8*ms).toFixed(2);
  }
  if(USER_META.includes(b.name)) b.meta=Math.max(b.meta,9);
});
const VS=ST.vs, SYN=ST.syn;            // "A|B": [Winrate-Vorteil, Spiele]
const synKey=(a,b)=>[a,b].sort().join("|");
// Siegwahrscheinlichkeits-Modell (Brawl Atlas): Stärke, Synergie, Angriff/Verteidigung, Map, Skill
const MD=ST.model, MI={}; if(MD) MD.names.forEach((n,i)=>MI[n]=i);
const MK=MD?MD.syn[0].length:0;
const MODE_API={gem:"gemGrab",ball:"brawlBall",heist:"heist",hz:"hotZone",ko:"knockout",bounty:"bounty"};
function ctxVec(map){const v=new Float64Array(MK),mm=MD.maps[map.name],mo=MD.modes[MODE_API[map.mode]];
  for(let j=0;j<MK;j++)v[j]=(mm?mm[j]:0)+(mo?mo[j]:0)+MD.vskill[j]*MD.skillW; return v}
function sideOf(team){const s={lin:0,syn:new Float64Array(MK),sq:0,ctx:new Float64Array(MK),att:new Float64Array(MK),def:new Float64Array(MK)};
  team.forEach(n=>{const i=MI[n]; if(i==null)return; s.lin+=MD.w[i];
    for(let j=0;j<MK;j++){const y=MD.syn[i][j]; s.syn[j]+=y; s.sq+=y*y; s.ctx[j]+=MD.ctx[i][j]; s.att[j]+=MD.att[i][j]; s.def[j]+=MD.def[i][j]}}); return s}
function sideVal(s,cv){let s2=0,c=0; for(let j=0;j<MK;j++){s2+=s.syn[j]*s.syn[j]; c+=s.ctx[j]*cv[j]} return s.lin+.5*(s2-s.sq)+c}
function winProb(team,enemies,map){ if(!MD) return .5;
  const cv=ctxVec(map),A=sideOf(team),E=sideOf(enemies); let ae=0,ea=0;
  for(let j=0;j<MK;j++){ae+=A.att[j]*E.def[j]; ea+=E.att[j]*A.def[j]}
  return 1/(1+Math.exp(-(sideVal(A,cv)-sideVal(E,cv)+ae-ea))) }
let FP_CACHE={key:"",val:{}};
function firstPickValue(name,map){
  const u=used(), key=map.name+"|"+RANK+"|"+[...u].sort().join(",");
  if(FP_CACHE.key!==key){ // mögliche Gegner-Antworten: die 40 stärksten freien Brawler der Map
    const replies=NAMES.filter(n=>!u.has(n.toLowerCase())&&MI[n]!=null).map(n=>[n,power(get(n),map,true)]).sort((x,y)=>y[1]-x[1]).slice(0,40).map(x=>x[0]);
    FP_CACHE={key,val:{},replies};
  }
  if(FP_CACHE.val[name]==null) FP_CACHE.val[name]=Math.min(...FP_CACHE.replies.filter(r=>r!==name).map(r=>winProb([name],[r],map)));
  return FP_CACHE.val[name];
}
function fpPercentile(v){ // Anteil der 40 stärksten Brawler, die als First Pick schlechter dastehen
  if(!FP_CACHE.sorted){ FP_CACHE.sorted=FP_CACHE.replies.map(n=>firstPickValue(n,curMap())).sort((a,b)=>a-b) }
  const a=FP_CACHE.sorted; let k=0; while(k<a.length&&a[k]<v)k++; return a.length?k/a.length:.5 }
// ---------- Spielplan nach dem Draft ----------
const LANE={
  gem:{T:"Lane, vorne Druck machen",A:"Lane / Flanke",D:"Lane",M:"Lane mit freier Sichtlinie",R:"Mitte hinter Wänden",C:"Lane",S:"Lane"},
  ball:{T:"Lane, mit dem Ball nach vorne",A:"Flanke",D:"Lane",M:"Lane, Abstand halten",R:"Mitte hinter Wänden",C:"Mitte",S:"Mitte, hinter dem Team"},
  heist:{T:"Angriff auf den Safe",A:"Angriff über die Flanke",D:"Lane zum Safe",M:"Lane, Safe beschießen",R:"Mitte / Verteidigung",C:"Verteidigung und Mitte",S:"Verteidigung"},
  hz:{T:"in der Zone",A:"Flanke neben der Zone",D:"Lane neben der Zone",M:"Lane, Zone von außen",R:"hinter Wänden an der Zone",C:"in der Zone",S:"an der Zone, hinter dem Team"},
  ko:{T:"Flanke über Deckung",A:"Flanke",D:"Mitte",M:"lange Lane",R:"Mitte hinter Wänden",C:"Mitte",S:"Mitte, hinter dem Team"},
  bounty:{T:"Flanke über Deckung",A:"Flanke",D:"Mitte",M:"lange Lane",R:"Mitte hinter Wänden",C:"Mitte",S:"Mitte, hinter dem Team"}};
const TIP={ // eigene Klasse > gegnerische Klasse
  "A>R":"Werfer direkt anspringen, aus der Nähe sind sie wehrlos","A>M":"Sniper über die Flanke erreichen und schnell ausschalten",
  "A>S":"Supporter zuerst angreifen, dann fehlt die Heilung","R>T":"hinter Wänden bleiben, Tank mit Flächenschaden auf Abstand halten",
  "R>A":"eng beim Team bleiben, allein bist du leichte Beute","D>T":"Abstand halten und durchgehend Schaden auf den Tank legen",
  "M>T":"früh anschießen, nie nah rankommen lassen","T>R":"über die Lane drücken, Werfer haben wenig Nahschaden",
  "T>M":"über Deckung nähern, dann ist der Sniper hilflos","T>S":"Supporter jagen, wenig Schaden auf kurze Distanz",
  "C>A":"Assassinen mit Kontrolle stoppen, bevor sie dein Team erreichen","D>A":"bei Sprung sofort zurückschießen, du gewinnst das Duell",
  "M>R":"Werfer aus der Distanz bedrängen, sobald sie hinter Wänden hervorkommen","S>T":"Team gegen den Tank am Leben halten"};
function matchup(a,e){ // erwarteter Winrate-Vorteil von a gegen e
  const v=VS[a+"|"+e]; if(v) return {d:v[0],n:v[1],src:"Daten"};
  const w=VS[e+"|"+a]; if(w) return {d:-w[0],n:w[1],src:"Daten"};
  const m=modelPair(a,e); return {d:m*.25,n:0,src:"Modell"};
}
const isFast = b => b.tags.includes("m")||b.cls==="A"||inL(FAST_HP,b);
// Spieltipps aus den Notizen des Nutzers (eigener Brawler > Gegner)
const PLAY_TIPS = {"Trunk>Mico":"Gegen Mico abwarten, bis er gesprungen ist, sonst geht dein Angriff ins Leere",
  "Colette>Bibi":"Bibi konsequent verfolgen, sie darf nicht in Ruhe Super laden",
  "Gale>Doug":"Gale geht auf Doug: ihn zuerst ausschalten, seine Super belebt einen Mitspieler wieder",
  "Colette>8-Bit":"Colette geht auf 8-Bit: ihr Schaden in % der HP knackt ihn am schnellsten",
  // Nutzer 28.11. (Belle's Rock gewonnen): Daten sehen Mortis vorn (+2,5 %), deshalb nur Spieltipp, kein Konter
  "Brock>Mortis":"Gegen Mortis beim Team bleiben und das Sprung-Gadget zum Ausweichen aufheben"};
function gamePlan(mine,en,map){
  const mb=mine.map(get), eb=en.map(get), perms=[[0,1,2],[0,2,1],[1,0,2],[1,2,0],[2,0,1],[2,1,0]];
  let best=null; // gegnerische Brawler so zuteilen, dass die Summe der Vorteile am größten ist
  perms.forEach(pm=>{const t=pm.reduce((acc,j,i)=>acc+matchup(mb[i].name,eb[j].name).d+(PLAY_TIPS[mb[i].name+">"+eb[j].name]?.1:0),0); if(!best||t>best.t) best={t,pm}});
  let carrier=null;
  const fast=mb.filter(isFast).slice(0,2); // Heist: zwei schnelle Brawler gehen direkt auf den Safe (Nutzer: Chuck + Nori)
  if(map.mode==="gem") carrier=[...mb].sort((x,y)=>"SCMDRAT".indexOf(x.cls)-"SCMDRAT".indexOf(y.cls))[0];
  return mb.map((b,i)=>{
    const opp=eb[best.pm[i]], mu=matchup(b.name,opp.name);
    const all=eb.map(e=>({e,m:matchup(b.name,e.name)})).sort((x,y)=>y.m.d-x.m.d);
    let lane=b===carrier?"Mitte, Gem-Träger":(LANE[map.mode]||LANE.ko)[b.cls]||"Lane";
    if(map.mode==="heist"&&fast.length>=2) lane=fast.includes(b)?"Angriff auf den Safe":"Verteidigung und Mitte";
    let tip=TIP[b.cls+">"+opp.cls]||TIP[b.cls+">"+all[0].e.cls]||"";
    // schlechtes Duell: meiden, in Heist lieber auf den Safe (Nutzer: „Nori nicht gegen Bull, sondern Safe oder Colt“)
    if(mu.d<=-.02){
      const alt=all[0].m.d>mu.d+.02&&all[0].e!==opp?all[0].e.name:null;
      tip=map.mode==="heist"&&(b.cls==="A"||b.range<=2)?`Duell mit ${opp.name} meiden: lieber den Safe angreifen${alt?` oder ${alt} jagen`:""}`
        :`Duell mit ${opp.name} meiden${alt?`, lieber ${alt} unter Druck setzen`:""}`;
    }
    const pt=eb.map(e=>PLAY_TIPS[b.name+">"+e.name]).find(Boolean); if(pt) tip=pt;
    return {b,lane,opp,mu,focus:all[0],avoid:all[all.length-1],tip};
  });
}
// Kurzer Spielhinweis nach dem Draft: 2–4 Sätze aus Modus, Gegner-Gefahren und Gewinnchance
function teamHint(mine,en,map){
  const mb=mine.map(get), eb=en.map(get), out=[], n=x=>x.name;
  const p=MD?winProb(mine,en,map):.5;
  const thr=eb.filter(isThrower), ass=eb.filter(e=>e.cls==="A"), tank=eb.filter(e=>e.cls==="T");
  const myA=mb.find(b=>b.cls==="A"||inL(FAST_HP,b)), fragile=mb.filter(b=>b.cls==="M"||isThrower(b)||b.range===3);
  if(thr.length) out.push(myA?`${n(myA)} geht früh auf ${thr.map(n).join(" und ")}: aus der Nähe ist ein Werfer wehrlos.`
    :`Gegen ${thr.map(n).join(" und ")}: nicht hinter Wänden stehen bleiben, gemeinsam über die Seiten Druck machen.`);
  if(ass.length&&fragile.length){ const guard=mb.find(b=>b.cls==="T"||inL(ANTI_ASSASSIN,b)||b.tags.includes("k"));
    out.push(`${fragile.map(n).join(" und ")} ${fragile.length>1?"bleiben":"bleibt"} nah ${guard&&!fragile.includes(guard)?`bei ${n(guard)}`:"beim Team"}, ${ass.map(n).join(" und ")} ${ass.length>1?"warten":"wartet"} auf einen Fehler.`); }
  if(tank.length){ const k=mb.find(b=>inL(TANK_KILLERS,b)||b.tags.includes("at")); if(k) out.push(`${n(k)} hält ${tank.map(n).join(" und ")} auf. Super für den Tank aufheben.`); }
  if(eb.some(e=>e.name==="Mr. P")&&mb.some(b=>inL(MRP_PREY,b))) out.push("Mr. Ps Portal sofort zerstören, sonst fangen seine Träger eure Schüsse ab.");
  // Nutzer 29.11.: Amber gegen Assassinen mit dem Gadget Dancing Flames
  if(mb.some(b=>b.name==="Amber")&&ass.length) out.push(`Amber: Gadget Dancing Flames gegen ${ass.map(n).join(" und ")}.`);
  // Nutzer 06.12.: Edgar abwartend spielen, Gadget Hardcore (Schild) gegen Verlangsamen, Brennen, Stun und Rückstoß
  if(mb.some(b=>b.name==="Edgar")){ const cc=eb.filter(e=>EDGAR_CC.includes(e.name)||e.tags.includes("k"));
    if(cc.length) out.push(`Edgar: abwartend spielen. Gadget Hardcore (Schild) gegen ${cc.map(n).join(" und ")}.`); }
  // Nutzer 06.12.: Vince braucht Vision-Gear, wenn kein Wandbrecher in der Lobby ist (Büsche bleiben stehen; Moe zählt nicht)
  if(mb.some(b=>b.name==="Vince")){
    if(map.bush>=1&&![...mb,...eb].some(b=>b.tags.includes("w"))) out.push("Vince: Vision-Gear nehmen, kein Wandbrecher in der Lobby.");
    // Super für die Assassine aufheben, beim Teammate bleiben, der sie am besten kontert
    if(ass.length){ const a=ass.slice().sort((x,y)=>y.meta-x.meta)[0];
      const g=mb.filter(b=>b.name!=="Vince").map(b=>[b,counter(b,a)]).sort((x,y)=>y[1]-x[1])[0];
      const near=g&&g[1]>=.5&&!out.some(t=>t.includes("Vince")&&t.includes(`nah bei ${g[0].name}`)); // nicht doppelt zum Team-Hinweis
      out.push(`Vince: Super für ${a.name} aufheben.${near?` In der Nähe von ${g[0].name} bleiben.`:""}`); }
  }
  // Nutzer 28.11.: Sirius ist ohne Schatten schwach, mit Schatten kommen z. B. Colette und Chester kaum gegen ihn an
  if(mb.some(b=>b.name==="Sirius")) out.push("Sirius: erst Schatten sammeln, dann angreifen. Ohne Schatten nicht nach vorne gehen.");
  const mode={ko:"Knockout: nicht als Erster sterben. Mit Vorsprung zurückziehen und die Gegner kommen lassen.",
    bounty:"Bounty: Sterne schützen. Mit Vorsprung defensiv spielen, keinen Spieler mit vielen Sternen verlieren.",
    heist:(()=>{const fast=mb.filter(isFast);
      if(fast.length>=2){const d=mb.find(b=>!fast.includes(b));return `Heist: ${fast.slice(0,2).map(n).join(" und ")} gehen offensiv direkt auf den Safe${d?`, ${n(d)} verteidigt`:""}.`}
      const att=[...mb].sort((x,y)=>dps(y)-dps(x))[0];return `Heist: ${n(att)} macht den meisten Schaden auf den Safe, die anderen verteidigen und gehen bei Vorteil mit.`})(),
    gem:"Gem Grab: Gem-Träger hält sich zurück. Bei 7+ Gems nichts riskieren.",
    ball:"Brawl Ball: erst Gegner ausschalten, dann mit dem Ball nach vorne. Ball nicht ohne Super ins Leere spielen.",
    hz:"Hot Zone: zu dritt in der Zone, nicht einzeln reinlaufen."}[map.mode];
  if(mb.some(b=>b.name==="Lou")&&mb.some(b=>b.name==="Berry")) out.push("Lou und Berry: mit Lous Super und Berrys Angriff den Gegnern die Wege abschneiden.");
  if(map.bush===2||(map.mode==="ball"&&map.bush>=1)) out.push(`Büsche: Vision-Gear ausrüsten und ${map.name==="Undermine"?"die Büsche an den Seiten":"die Mitte"} kontrollieren.`);
  if(mode) out.push(mode);
  out.push(p>=.55?"Ihr habt den besseren Draft: Druck machen und Vorteile direkt ausspielen.":p<=.45?"Die Gegner haben den stärkeren Draft: sicher spielen, zusammenbleiben und auf ihre Fehler warten.":"Ausgeglichener Draft: Zusammenspiel und die ersten Duelle entscheiden.");
  return out.slice(0,5);
}
function modelPair(a,b){ // Konter-Anteil von a gegen b (Logit)
  const i=MI[a],j=MI[b]; if(!MD||i==null||j==null) return 0; let s=0;
  for(let k=0;k<MK;k++) s+=MD.att[i][k]*MD.def[j][k]-MD.att[j][k]*MD.def[i][k]; return s}
function modelSyn(a,b){const i=MI[a],j=MI[b]; if(!MD||i==null||j==null) return 0; let s=0; for(let k=0;k<MK;k++) s+=MD.syn[i][k]*MD.syn[j][k]; return s}
// Neue Brawler: ausgeblendet, bis sie in Ranked-Daten (≥ 100 Spiele) oder Pro-Scrims vorkommen (Thunder Frogs seit 12/2026 in Ranked)
const NOT_YET_RANKED = ["Rey","Ruby"];
const inRanked = n=>{const b=ST.brawlers[n]; return !!b&&((b.n||0)>=100||(b.scrim&&b.scrim[0]>0))};
NAMES = NAMES.filter(n=>!NOT_YET_RANKED.includes(n) || inRanked(n));
// Winrate nach Stichprobe gewichtet (Nutzer 28.11.: El Primo war mit 60 Spielen und 70 % Top-Pick auf Hot Potato)
const mapPower=r=>(r.wr-.5)*r.n/(r.n+300)*10+Math.sqrt((r.pr||0)+(r.br||0))*3;
DEFAULT_MAPS.forEach(m=>{const d=ST.maps[m.name]; if(d&&Object.keys(d).length>20){ m.st=d; m.curated=m.picks;
  m.picks=Object.entries(d).filter(([n,r])=>r.n>=50&&NAMES.includes(n)).sort((x,y)=>mapPower(y[1])-mapPower(x[1])).slice(0,8).map(x=>x[0]) }});

// ---------- Community-Daten ----------
// Wer kontert wen (Quellen: Fandom-Forum „Drafting Tips for Ranked“ und „How to Counter Meta brawlers“,
// r/BrawlStarsCompetitive Counter-Guide, brawlpick Winrates, Konter-Guides 2025/26). Teils älter als der aktuelle Patch.
const COUNTERED_BY = {
 "Mr. P":["Edgar","Mortis","Kenji","Mico","Lily","Fang"], // Assassinen springen über seinen Koffer-Wurf hinweg
 "Cordelius":["Buster","Crow","Sandy","Ash","Draco","Willow"],
 "Charlie":["Barley","Juju","Larry & Lawrie","Penny","Dynamike","Tick","Sprout","Grom"],
 "Gus":["Tara","Kaze","Darryl","Mr. P","Bea"],
 "Kaze":["Ash","Cordelius","Tara","Finx","Griff","Chester","Buzz"],
 "Lumi":["Buzz","Mortis","Darryl","Crow"],
 "Crow":["Tara","Charlie"],
 "Bonnie":["Buster","Charlie","Gus","R-T","Brock"],
 "Alli":["Kenji","Bull","Shelly","Frank"],
 "Draco":["Frank","Lou","Nita","Dynamike","Ash"],
 "Finx":["Kenji","Darryl","Bull","Buzz"],
 "Hank":["Frank","Griff","El Primo","Dynamike","Barley","Sprout","Grom","Tick","Larry & Lawrie","Juju"], // Werfer kontern Hank (Nutzer)
 "Bibi":["Melodie"], // nach Melodies Super gehen Bibis Schläge ins Leere (Nutzer)
 "Melodie":["Otis"],
 "Squeak":["Mortis","Edgar","Kenji","Melodie","Leon","Shade"], // aktuell Meta, aber Assassinen kontern ihn (Nutzer)
 "El Primo":["Sirius"],
 "Ash":["Griff","Emz","El Primo","Colette"], // Nutzer: Griff, Emz, Primo kontern Ash
 // Nutzer-Liste 22.11. (harte Konter, mit Daten geprüft; unklare/widersprüchliche gestrichen)
 "Sam":["Lou","Gale"], "Pam":["Barley","Emz"], "Jacky":["Colette","Lou","Gale"], "Janet":["Hank"], "Sandy":["Emz"],
 "Ziggy":["Edgar","Mortis"], "Clancy":["Belle"], "Glowy":["Colette"], "Larry & Lawrie":["Nori","Edgar"], "Surge":["Sirius"], // Sirius-Geister gegen Tanks und Surge (Nutzer)
 "Jae-yong":["Frank","Ollie","Bull","Doug"],
 "Bea":["Mr. P","Charlie","Barley","Tick","Sprout"],
 "Shade":["Jacky","Frank","Shelly"],
 "Bull":["Nita","Griff","Gale"],
 "Buster":["Rosa","Darryl","Jacky","Buzz","El Primo"],
 "Brock":["Cosmo","Vince","Bolt","Damian","Trunk","Shade","Wendy"],
 "Rico":["Barley","Tick","Sprout","Dynamike"],
 "Gale":["Tick","Barley","Sprout"],
 "Kit":["Colt","Rico","Bull","Shelly","Spike"],
 "Mortis":["Shelly","Tara","Gale","Buster","Bull"],
 "Edgar":["Shelly","Bull","Gale","Buster","Jacky"]
};
// Weiche und situative Konter (Nutzer-Liste 22.11. + zusätzliche Konter laut Matchup-Daten). Zählen halb bzw. ein Viertel.
// Poco (Gadget „Protective Tunes“ hebt negative Effekte im Team auf): weich gegen Ollie, Crow, Byron (Gift), Amber (Brand)
const SOFT_COUNTERS = {
 "Sam":["Colette","Otis","Doug"], "Lola":["Rico","Willow"], "Pam":["Colette","Jessie","Ziggy","Larry & Lawrie","Sirius","Mr. P"],
 "Jacky":["Emz"], "Ollie":["Bull","Poco","Doug","Trunk","Rosa"], "Janet":["Nani","Belle","Ash","Rosa","Frank"], "Sandy":["Tara","Lou"],
 "Ziggy":["Lily","Kenji","Mina","Alli","Starr Nova","Kaze"], "Clancy":["Rico","Mr. P","Larry & Lawrie"], "Glowy":["Emz","8-Bit","Mr. P","Gale"],
 "Larry & Lawrie":["Mr. P","Mortis","Alli","Bolt","Starr Nova","Kaze","Kenji"], "Crow":["Poco"], "Byron":["Poco"],
 // Video Arthur Brawl Stars (17.11.), mit Daten bestätigt
 "Penny":["Berry"], "Piper":["Nani"], "Bea":["Nani"], "Amber":["Poco","Bo"], "Chester":["Mr. P"], "Melodie":["Surge","Vince"], "Shade":["Surge"], "Kenji":["Surge"], "Kaze":["Nori"], "Colt":["Nori"],
 // Nutzer 28.11.: Vince wird von Edgar und Mortis gekontert (Daten Edgar: +2,2 %, 8.008 Spiele), Gigi nur mit Projektil-Teammates (freeCounters)
 "Vince":["Edgar","Mortis"]};
const SIT_COUNTERS = {
 "Sam":["8-Bit","Emz"], "Lola":["Brock"], "Pam":["Willow","Penny"], "Jacky":["Lumi","Shelly"], "Ollie":["El Primo","Emz"],
 "Janet":["Sprout","Ziggy"], "Sandy":["El Primo","Bo"], "Ziggy":["El Primo","Buzz"], "Clancy":["Willow","8-Bit"], "Glowy":["Poco","Lou"],
 "Larry & Lawrie":["Lily"], "Amber":["Mina"]};
// Gestrichen (Nutzer): zählen nie als Konter, auch nicht über Daten/Modell. Lola wird meist in Heist gespielt, Werfer dort selten.
const NO_COUNTER = {"Lola":["Pearl","Piper","Mr. P","Sprout","Ziggy","Barley","Grom","Tick","Dynamike","Larry & Lawrie","Juju"],
 "Ollie":["Surge","Gale","Clancy"], "Janet":["Piper"], "Sandy":["Colette"], "Jacky":["Otis"], "Clancy":["Piper","Nani","Mandy"],
 "Glowy":["Cordelius","Dynamike"], "Larry & Lawrie":["Melodie","Buzz"]};
// Wasser-Maps: Juju steht auf dem Wasser und gewinnt dann gegen Edgar (Nutzer); sonst kontert Edgar Juju hart
const WATER_MAPS = ["Parallel Plays"]; let ONWATER=false, WALLMAP=false, TIGHTMAP=false; // TIGHTMAP: sehr enge Map (El Primo gegen Vince, Nutzer 29.11.) // WALLMAP: Willow wirft über Wände auf Lou (Nutzer)
const userC = (e,b) => b==="Juju"&&e==="Edgar" ? (ONWATER?0:1.6) : b==="Lou"&&e==="Willow"&&WALLMAP ? .4 : (COUNTERED_BY[b]||[]).includes(e)?1.6:(SOFT_COUNTERS[b]||[]).includes(e)?.8:(SIT_COUNTERS[b]||[]).includes(e)?.4:0;
const PEARL_NOT = ["Melodie","Kenji"]; // Daten: Pearl −3,1 % / −6,9 %
const ANTI_ASSASSIN = ["Shelly","Jacky","Darryl","Tara","Buster","Bull","Frank","Gale","Lou","Otis","Emz","Kenji","Willow","Pearl"]; // Pearl (Nutzer 29.11., Daten: +3,6 % vs Mortis/Edgar, +4–8 % vs Crow/Cordelius/Lily; nicht vs Melodie/Kenji) // Willow: Super übernimmt den Assassinen (Nutzer); Amber nicht (Gadget hilft, ist aber kein Konter)
// Brawler, die Tanks zuverlässig stoppen (hoher DPS, Slow/Freeze/Silence oder %-Schaden)
const TANK_KILLERS = ["Griff","Pierce","Lou","Otis","Colette","Shelly","Bull","Spike","Colt","8-Bit","Bea","Maisie","R-T","Chester","Clancy","Vince","Ruby","Emz","Gale","Frank","Sirius"];
const ANTI_TANK = ["Bea","Colt","Belle","Piper","Spike","Colette","Shelly","Griff","Maisie","8-Bit","Bull"];
// Gegner, gegen die Edgar das Schild-Gadget Hardcore nimmt (Nutzer 06.12.): verlangsamen/brennen/vergiften + alle mit Stun/Rückstoß/Zug (Tag k)
const EDGAR_CC = ["Amber","Crow","Squeak","Emz","Gale","Lou","Damian","Bull","Jacky","Sandy","Bea","Spike","Dynamike"];
const BLIND = ["Gene","Sandy","Belle","Mandy","Gus","Amber","Bo","Cordelius","Kit","Charlie","Lumi","Bonnie","Crow","Wendy","Cosmo","Vince"]; // gute First Picks
const LASTPICK = ["Mortis","Shelly","Colette","Kit","Buster","Jacky","Edgar","Darryl"]; // nur mit Info picken
const DPS_OVR = {Stu:1.5,Ollie:1.5,Colt:3.5,Bull:3.5,Shelly:3.5,Colette:3,Spike:3,Vince:3.5,"R-T":3,Chester:3,"8-Bit":3,Rico:3,Lola:3,Clancy:3,Ruby:3,Pearl:3,Maisie:3,Bea:3,
 Lou:1,Gene:1,Gale:1,Byron:1,Poco:1,Pam:1.5,Max:1,Gray:1,Doug:1.5,Berry:1.5,Amber:3,"Mr. P":1.5,Sandy:1.5,Tara:2,Emz:2,Sprout:1.5,Tick:1.5,Grom:2,Belle:2,Piper:1.5,Mandy:1.5,Brock:2,Angelo:1.5,Bonnie:2,Janet:2,Nani:2.5,Rey:2.5,Pierce:3.5,Griff:3.5,Wendy:1.5,Cosmo:2.5,Damian:2.5,Bolt:2.5,Trunk:2.5,Kenji:3,Melodie:3,Shade:3};
const CLS_DPS = {T:2,A:2.5,D:2.5,M:2,R:1.5,C:1.5,S:1,"?":2};
const dps = b => DPS_OVR[b.name] ?? (CLS_DPS[b.cls] + (b.tags.includes("at")?1:0));
const inL = (l,b) => l.includes(b.name);
// Schnelle Brawler mit viel HP: können Werfern ausweichen und Druck machen (eingeschränkter Schutz vor Werfern)
const FAST_HP = ["Bibi","Darryl","Fang","Buzz","Max","Stu","Mico"];
// Space Maker (Bobby-Draft-Guide): Assassinen plus Brawler, die mit Dash/Sprung/Speed Distanz schließen. Schlagen Werfer
// (+3,9 % laut Matchup-Daten), verlieren gegen Tanks (+2,8 % für Tanks)
const SPACE_MAKERS = ["Bull","Bibi","Buzz","Carl","Mina","Chuck","Sam","Gigi","Darryl"];
const isSM = b => b.cls==="A" || inL(SPACE_MAKERS,b);
const isAT = b => inL(TANK_KILLERS,b) || b.tags.includes("at"); // Anti-Tank
const AGGRO_MODES = ["gem","ball","hz","heist"];
const GE_STOP = ["Lou","Bo"], GE_OFF = ["Parallel Plays"]; // Gray-Emz-Kombi in Hot Zone
// Heist gegen Chuck (Bobby): nicht verteidigen, sondern Schaden auf den Safe; Hyper-Brawler laden an Chuck auf
const CHUCK_DEFENDERS = ["Angelo","R-T","Eve","Belle","Cordelius"], HEIST_HYPER = ["8-Bit","Colette","Nita","Crow"];
// Harte Konter von Frank (Nutzer: Colette, Lou, Gale; dazu laut Matchup-Daten Otis, Pierce, R-T, Shelly, Emz, Spike, Cosmo)
const FRANK_HARD = ["Colette","Lou","Gale","Otis","Pierce","R-T","Shelly","Emz","Spike","Cosmo","Sirius"]; // Meeple bewusst nicht (Nutzer: zu wenig Schaden)
// Harte Tank-Konter: sind sie noch frei, bestrafen sie einen Tank an Pick 4/5 als Last Pick (Nutzer: Colette gegen Frank)
const TANK_HARD = ["Colette","Griff","Pierce","Otis","Shelly","R-T","Sirius"];
// Map-Besonderheiten (Nutzer): Juju wird durch Wasser stärker, auf Parallel Plays auch als First Pick
const MAP_BONUS = {"Parallel Plays":{"Juju":[2.5,"Wasser-Map"]},
  "Ring of Fire":{"Cosmo":[6,"Zonen-Kontrolle"]},
  // Nutzer 25.11.: Brock gehört auf Hideout in die Top 5 der First Picks (Masters+ 61 % Pickrate, Legendary 51 % Winrate)
  "Hideout":{"Brock":[4.5,"Standard-Pick hier"]},
  // Nutzer 28.11.: auf Hot Potato lieber Rico/Colt als First Pick (Lou wird dort leicht gekontert)
  "Hot Potato":{"Rico":[3,"Safe-Schaden"],"Colt":[1,"Safe-Schaden"]}}; // Colt nur +1: Map-Winrate unter 50 % (Nutzer 29.11. spät)
// Brawler mit vielen Projektilen: laden Gigis Super schnell auf (Nutzer-Erfahrung)
const SCOUTS = ["Squeak","Gene","Bo","Tara"]; // können Büsche aufdecken/absuchen (Nutzer 29.11.)
const MULTI_PROJ = ["Amber","Griff","Meg","Gene","Colt","Rico","Tara","Shelly","Spike","8-Bit"]; // nicht Bull/Darryl: gegen die verliert Gigi im Nahkampf
// Sniper mit Einzelschuss: Mr. Ps Portal fängt die Schüsse ab (Nutzer-Erfahrung: Piper ist gegen Mr. P mit Super nutzlos)
const MRP_PREY = ["Piper","Belle","Mandy","Angelo","Bea","Brock","Nani"];
// Einzelschuss-Brawler: Ashs Ratten (Super) fangen ihre Schüsse ab (Nutzer: Surge, Meeple, Gus …)
// Squeak nicht: seine Explosion trifft alle Ratten auf einmal (Nutzer)
const ASH_PREY = ["Surge","Meeple","Gus","Piper","Belle","Brock","Mandy","Angelo","Bea","Byron","Nani"];
const isThrower = b => b.cls==="R"; // echte Werfer (Artillerie), inkl. Ziggy, Willow, Berry (Hauptangriff wie Barley)
const lobby = b => isThrower(b) || b.name==="Mr. P"; // Mr. P ist Controller, aber werfer-ähnlich (über Wände, anfällig für Assassinen)
const holdsSpace = b => b.cls==="T" || (b.range===2 && ["D","A"].includes(b.cls)); // mittlere Range oder viel HP (füttern Mr. Ps Super)

// ---------- Bewertung ----------
function mapFit(b,map,enemy){ // enemy: Bewertung als Gegner-Pick (Banns, Gegner-Antworten)
  let s=0, why=[];
  const mf=(MODE_FIT[map.mode]||{})[b.cls]||0; s+=mf;
  if(mf>=1.5) why.push(["+","stark in "+MODES[map.mode]]);
  if(mf<=-1) why.push(["-",b.cls==="T"&&["ko","bounty"].includes(map.mode)?`Tank in ${MODES[map.mode]}`:"schwach in "+MODES[map.mode]]);
  if((map.mode==="ball"||map.mode==="heist")&&b.tags.includes("w")) s+=.5;
  const o=map.open-1, w=map.walls-1, bu=map.bush/2;
  let t=0;
  if(b.cls==="M") t+=1.5*o - w;
  if(b.cls==="D"&&b.range===3) t+=o;
  if(b.cls==="T") t+=-1.5*o + .5*w + .5*bu;
  if(b.cls==="A") t+=-o + .5*w + bu;
  if(b.cls==="R") t+=-o + 1.5*w;
  if(b.tags.includes("v")) t+=bu;
  if(b.name==="8-Bit"&&map.mode==="heist") t=Math.max(t,0); // Nutzer 29.11.: 8-Bit in Heist auf allen Maps solide bis gut
  if(b.name==="Rico"&&map.walls>=2) t=Math.max(t,0); // Nutzer 29.11.: Rico prallt von Wänden ab, viele Wände sind kein Nachteil (Triple Dribble)
  s+=t;
  if(t>=1) why.push(["+", map.open===2?"offene Map":map.walls===2?"viele Wände":"Map-Aufbau passt"]);
  if(t<=-1) why.push(["-", map.open===2?"zu offen":"Map-Aufbau ungünstig"]);
  const i=map.picks.findIndex(p=>p.toLowerCase()===b.name.toLowerCase());
  // Nutzer 29.11.: in Heist zählt die Winrate mehr als die Beliebtheit (Top-Pick halb, Winrate ×1,5)
  const hs=map.mode==="heist";
  if(i>=0){s+=(3-i*.25)*(hs?.5:1); why.unshift(["+","Top-Pick #"+(i+1)])}
  const mb=(MAP_BONUS[map.name]||{})[b.name]; if(mb){s+=mb[0]; why.unshift(["+",mb[1]])}
  const r0=map.st&&map.st[b.name], l=legS(map,b.name);
  // Rang Legendary: Map-Winrate 50/50 aus Masters+ und Legendary (ab 300 Legendary-Spielen);
  // bei kleiner Masters+-Stichprobe (< 300 Spiele) zählt Legendary mehr (Bull Kaboom Canyon: 88 Spiele mit 80 %)
  const wl=r0&&l&&l[2]>=300?.5+.5*Math.max(0,1-r0.n/300):0;
  const r=wl?{...r0,wr:(1-wl)*r0.wr+wl*l[1]}:r0;
  if(r&&r.n>=40){ const d=r.wr-.5; s+=d*(map.mode==="ko"&&r.n>=500?18:hs?15:10)+Math.min(1.2,Math.sqrt((r.pr||0)+(r.br||0))*1.5);
    if(d>=.03)why.push(["+",`Map-Winrate ${pct1(r.wr)}`]); if(d<=-.03)why.push(["-",`Map-Winrate nur ${pct1(r.wr)}`]); }
  // Heist: viel Schaden auf den Safe zählt, aber nur mit mindestens 50 % Map-Winrate (Nutzer 29.11.: Colette, Amber statt Vince)
  if(hs&&dps(b)>=3&&r&&r.n>=40&&r.wr>=.5){ s+=1; why.push(["+","viel Schaden"]) }
  // Nutzer 29.11.: Mr. P macht in Hot Zone zu wenig Schaden
  if(b.name==="Mr. P"&&map.mode==="hz"){ s-=1; why.push(["-","Zu wenig dps"]) }
  // Nutzer 06.12.: Surge kommt in Heist schwer auf Stufe 3 (Legendary auf allen Heist-Maps < 50 %); Hot Potato/Kaboom Canyon nur halb
  if(b.name==="Surge"&&map.mode==="heist"){ s-=["Hot Potato","Kaboom Canyon"].includes(map.name)?1:2; why.push(["-","Upgrade schwer"]) }
  // Nutzer: Brawler, die auf der Map kaum jemand spielt (Chuck auf Triple Dribble, R-T in Brawl Ball), nicht vorschlagen
  // Rang Legendary: Gegner picken dort, was in Legendary oft gespielt wird (höhere Pickrate zählt);
  // eigener Pick: halber Abzug, wenn der Brawler in Legendary oft gespielt wird UND dort gewinnt (z. B. Bo auf Gem Fort)
  if(map.st&&!mb&&i<0){ const pr0=r?r.pr||0:0, pr=enemy&&l?Math.max(pr0,l[0]):pr0; if(pr<.035){ let pen=pr<.005?11:pr<.0105?9:pr<.015?4.5:2.5; // Nutzer 29.11.: bis 1,0 % (angezeigt) nicht mehr in die Top 5
    const legOk=!enemy&&l&&l[0]>=.05&&l[1]>=.5&&l[2]>=300; if(legOk) pen/=2;
    s-=pen; why.push(["-",`kaum gespielt (${(pr*100).toFixed(1).replace(".",",")} %)`]);
    if(legOk) why.push(["+",`Legendary-Pick (${pct1(l[0])})`]) } }
  return {s,why};
}
const power = (b,map,enemy) => b.meta*.55 + mapFit(b,map,enemy).s;
function counter(b,e){ // Vorteil von b gegen Gegner e
  let s=0;
  const has=t=>b.tags.includes(t), ehas=t=>e.tags.includes(t);
  switch(e.cls){
    case "T": if(has("at")||inL(TANK_KILLERS,b))s+=1.5; else if(dps(b)>=3)s+=.5; if(b.cls==="R"||b.cls==="M")s-=.5; break;
    case "A": if(has("k"))s+=1; if(b.cls==="T")s+=.75; if(inL(ANTI_ASSASSIN,b)&&!(b.name==="Pearl"&&PEARL_NOT.includes(e.name)))s+=.6; if(b.cls==="R")s-=1.2; if(b.cls==="M")s-=.8; break;
    case "R": if(b.cls==="A")s+=1.5; if(has("m"))s+=.5; if(has("w"))s+=.75; if(b.cls==="T")s+=.5; break;
    case "M": if(b.cls==="A")s+=1.2; if(b.cls==="R")s+=.8; if(b.cls==="T")s-=1; if(has("m"))s+=.3; break;
    case "C": if(b.cls==="M")s+=.5; if(b.cls==="R")s+=.3; break;
    case "S": if(has("b"))s+=.7; if(b.cls==="A")s+=.5; break;
    case "D": if(b.cls==="M"&&e.range<3)s+=.4; break;
  }
  if(b.cls==="T"&&(ehas("at")||inL(ANTI_TANK,e)||inL(TANK_KILLERS,e)))s-=1.2;
  if(b.cls==="A"&&(ehas("k")||(inL(ANTI_ASSASSIN,e)&&!(e.name==="Pearl"&&PEARL_NOT.includes(b.name)))))s-=.8;
  s+=userC(b.name,e.name); s-=userC(e.name,b.name)*.875;
  // Nutzer 29.11.: echte Matchup-Daten mit vielen Spielen (ab 500) zählen 1,5-fach, das Modell dann nur halb
  const v=VS[b.name+"|"+e.name], w=VS[e.name+"|"+b.name], big=(v&&v[1]>=500)||(w&&w[1]>=500);
  if(v) s+=v[0]*(v[1]>=500?15:10);
  if(w) s-=w[0]*(w[1]>=500?15:10);
  s+=modelPair(b.name,e.name)*(big?5:10);
  if((NO_COUNTER[e.name]||[]).includes(b.name)) s=Math.min(s,0); // vom Nutzer gestrichen
  if(ONWATER&&b.name==="Juju"&&e.name==="Edgar") s=Math.max(s,.3); // auf dem Wasser verliert Juju nicht gegen Edgar (Nutzer)
  if(ONWATER&&b.name==="Edgar"&&e.name==="Juju") s=Math.min(s,0);
  return s;
}
// Wie hart kontert e den Brawler b? Nur Matchup-Daten (Scrims, BrawlLab, BrawlPick), Brawl-Atlas-Modell und Nutzer-Listen,
// ohne Klassen-Faustregeln (die stecken schon im Team-Check). Ab ~0,8 gilt e als harter Konter. Ergebnis gemerkt.
const HC={};
function hardC(e,b){ const k=e+"|"+b+(ONWATER?"|w":"")+(WALLMAP?"|m":"")+(TIGHTMAP?"|t":""); if(k in HC) return HC[k];
  if(e==="El Primo"&&b==="Vince"&&!TIGHTMAP) return HC[k]=0; // Nutzer 29.11.: nur auf sehr engen Maps ein Konter
  if((NO_COUNTER[b]||[]).includes(e)) return HC[k]=0;
  let c=userC(e,b); if(e==="Mr. P"&&MRP_PREY.includes(b)) c+=1.6;
  if(b==="Frank"&&FRANK_HARD.includes(e)) c+=1.2;
  // Matchup-Daten erst ab 150 Spielen, sonst Modell (kleine Stichproben schwanken stark)
  const v=VS[k], w=VS[b+"|"+e], cl=x=>Math.max(-2.5,Math.min(2.5,x));
  if(v&&v[1]>=150) c+=cl(v[0]*10); else if(w&&w[1]>=150) c-=cl(w[0]*10); else c+=cl(modelPair(e,b)*10);
  return HC[k]=c }
// Wie viele harte Konter von b sind noch frei? Gewicht nach aktueller Stärke (Meta) des Konters
// Nutzer 28.11.: Gigi ist nur ein Konter, wenn b oder sein Team viele Projektile hat (Rico, Griff, Meg …), z. B. nicht gegen Vince allein
function freeCounters(b,u,map,mates){ const out=[];
  const gigiOk=MULTI_PROJ.includes(b)||(mates||[]).some(m=>MULTI_PROJ.includes(m.name||m));
  for(const n of NAMES){ if(n===b) continue; if(n==="Gigi"&&!gigiOk) continue; if(map&&map.st&&enemyPr(map,n)<.015) continue; const c=hardC(n,b); if(c<.8) continue;
    const wt=Math.max(.3,Math.min(1.5,(get(n).meta-3)/4)); out.push({n,c,wt,free:!u.has(n.toLowerCase()),v:Math.min(2.5,c)*wt}) }
  return out.sort((x,y)=>y.v-x.v) }
// Wie verwundbar ist ein Team? Werte 0 (abgesichert) bis ~1.5 (sehr anfällig). Skaliert auf Teamgröße.
function threats(team,map){
  const n=team.length; if(!n) return {A:0,R:0,T:0};
  const f=n/3;
  let antiA=0, antiR=0, tankDmg=0, fragile=0;
  team.forEach(b=>{
    const louWalls=b.name==="Lou"&&map.walls>=1;
    if(b.tags.includes("k"))antiA+=louWalls?.2:.9; if(b.cls==="T")antiA+=.8; if(b.cls==="D"&&b.range===1)antiA+=.7;
    if(b.tags.includes("h"))antiA+=.3; if(b.tags.includes("at"))antiA+=.4; if(inL(ANTI_ASSASSIN,b)&&!louWalls)antiA+=.8;
    if(["R","M"].includes(b.cls)||(b.cls==="S"&&!b.tags.includes("h")))fragile++;
    if(b.cls==="A")antiR+=1; if((inL(FAST_HP,b)||inL(SPACE_MAKERS,b))&&b.cls!=="A")antiR+=.5; if(b.tags.includes("m"))antiR+=.5; if(b.tags.includes("w")&&b.cls!=="T")antiR+=.5; if(lobby(b))antiR+=.4; if(b.range===3)antiR+=.3;
  });
  const tv=team.map(b=>inL(TANK_KILLERS,b)||b.tags.includes("at")?2:dps(b)>=3?1.4:dps(b)/3).sort((x,y)=>y-x);
  tankDmg=tv[0]+.4*tv.slice(1).reduce((a,c)=>a+c,0);
  const cl=(x,m)=>Math.max(0,Math.min(m,x));
  return {
    A: cl((1.8*f+.45*fragile-antiA)/(2*f),1.5) * (map.bush===2?1.2:1),
    R: cl((1.5*f-antiR)/(1.5*f),1.2) * (map.walls===0?.5:map.walls===2?1.2:1),
    T: cl((2.2-tankDmg)/1.5,1.5) * (map.open===2?.8:1) * (["ball","heist"].includes(map.mode)?1.2:1)
  };
}
const THREAT_LABEL = {A:"Assassinen",R:"Werfer",T:"Tanks"};
const GAIN_LABEL = {A:"Schutz vor Assassinen",R:"Schutz vor Werfern",T:"Schaden gegen Tanks"};
function slotPlan(slot,team){ // was zählt an dieser Draft-Position
  const later=ORDER.slice(slot+1).filter(t=>t!==team).length; // Gegner-Picks, die noch kommen
  return {
    counterW: slot===5?1.6 : slot===4||slot===3?1.15 : slot===0?0 : 1.3,
    riskW: later===0?0 : slot===4?1.6 : slot===3?1.2 : slot===0?.7 : .8,
    later
  };
}
// Nutzer spielt Squeak gern: auf Maps, wo er oft gepickt wird (Top 12 der Pickrate), öfter vorschlagen und bannen
const mapPr = (map,n) => !map.st ? 1 : (map.st[n]||{}).pr||0; // Pickrate auf der Map (Anteil der Spiele)
// Rang-Schalter (Nutzer spielt meist Legendary): DraftMeta liefert Legendary I–III nur zusammen; [Pickrate, Winrate, Spiele]
const legS = (map,n) => RANK==="leg"&&ST.leg&&ST.leg.maps&&(ST.leg.maps[map.name]||{})[n]||null;
const enemyPr = (map,n) => { const p=mapPr(map,n), l=legS(map,n); return l?Math.max(p,l[0]):p }; // was Gegner wirklich picken
const normN = n => String(n).toLowerCase().replace(/[^a-z0-9]/g,"");
function popRank(map,n){ if(!map.st||!map.st[n]) return 99; const all=Object.entries(map.st).filter(([k,x])=>x.n>=50).sort((a,b)=>b[1].pr-a[1].pr); const i=all.findIndex(x=>x[0]===n); return i<0?99:i+1 }
function score(name,map,mates,enemies,slot,team){
  ONWATER=WATER_MAPS.includes(map.name); WALLMAP=map.walls>=1; TIGHTMAP=map.open===0||map.name==="Sneaky Fields";
  const b=get(name), plan=slotPlan(slot,team);
  let s=b.meta*.55, why=[];
  if(b.meta>=8.5) why.push(["+","Top-Meta"]);
  if(TRIAL.includes(b.name)) why.push(["t","Trial"]);
  const f=mapFit(b,map); s+=f.s; why=why.concat(f.why);
  // Pick-Position: Keine Quelle liefert Winrates je Pick-Position. Konter-Picks (Assassinen, Last-Pick-Brawler, Gigi) werden
  // auch früh gepickt und verlieren dann öfter, ihre Map-Winrate ist für den Last Pick daher zu niedrig. Beim Last Pick zählt
  // eine schwache Map-Winrate bei ihnen nur halb.
  const mrw=map.st&&map.st[b.name];
  // Nutzer 29.11.: Assassinen, die auf der Map kaum gespielt werden (≤ 3 %, Kenji auf Dry Season), als Last Pick −3 und ohne Winrate-Ausgleich
  const lprA=map.st?Math.max(mapPr(map,b.name),(legS(map,b.name)||[0])[0]):1, rareA=slot===5&&b.cls==="A"&&lprA<=.03;
  if(rareA){ s-=3; why.push(["-","Last Pick selten hier"]) }
  if(slot===5&&!rareA&&mrw&&mrw.n>=40&&mrw.wr<.5&&(b.cls==="A"||inL(LASTPICK,b)||b.name==="Gigi")){
    const back=(.5-mrw.wr)*(map.mode==="ko"&&mrw.n>=500?18:10)*.5; s+=back;
    if(back>=.2) why.push(["+","Konter-Pick: Winrate halb"]) }
  // Konter
  let countered=0;
  const enB=enemies.map(get), nSnip=enB.filter(e=>e.cls==="M"||(e.range===3&&e.cls==="D")).length;
  // Sniper sind nur dann sicher vor Assassinen, wenn sie Wallbreak oder Schutz (Tank, Damage Dealer, CC) dabei haben
  const enWB = enB.some(e=>e.tags.includes("w"));
  const enPeel = enB.some(e=>e.cls==="T"||(e.cls==="D"&&e.range<=2)||e.tags.includes("k")||inL(ANTI_ASSASSIN,e));
  // Gegen 3 Fernkämpfer ohne Schutz darf ein Assassine auch trotz Wallbreak rein (Nutzer: Leon, Mortis gegen Belle/Brock/Piper)
  const diveOpen = slot===5 && enemies.length===3 && !enPeel && !enWB;
  const diveSemi = slot===5 && enemies.length===3 && !enPeel && enWB && nSnip>=3;
  const noHide = b.cls==="A" && !diveOpen && !diveSemi && (map.open===2 || nSnip>=2);
  // Tanks kommen in Knockout/Bounty schwer an die Gegner heran: Konter-Vorteile zählen nur halb
  const tankOpen = b.cls==="T" && ["ko","bounty"].includes(map.mode);
  // Mr. P gegen mehrere Fernkämpfer: einzelne Sniper kontert er, gegen 2–3 wird er outranged
  const mrpOut = b.name==="Mr. P" && nSnip>=2;
  // Last-Pick-Brawler (Edgar, Mortis …) an Pick 2/3, wenn das eigene Team den Last Pick hat: für später aufheben
  const ownLast = ORDER[5]===team && slot<5 && slot>0;
  // Nutzer 06.12.: Colette ist in Heist kein reiner Last Pick (Pickrate ~50 %, auch früh stark)
  const lpOnly = inL(LASTPICK,b) && !(b.name==="Colette"&&map.mode==="heist");
  const saveLast = ownLast && lpOnly;
  enemies.forEach(en=>{const e=get(en);let c=counter(b,e);
    // Nutzer 29.11.: El Primo kontert Vince nur auf sehr engen Maps (Sneaky Fields) als Last Pick ohne gegnerischen Wallbreaker;
    // auf offenen Maps ist er machtlos und lädt nur Vinces Super auf
    if(b.name==="El Primo"&&e.name==="Vince"&&!(TIGHTMAP&&slot===5&&!enB.some(x=>x.name!=="Vince"&&x.tags.includes("w")))){
      c=TIGHTMAP?Math.min(c,0):Math.min(c,-1); if(!TIGHTMAP) why.push(["-","füttert Vince"]) } if(noHide&&(e.cls==="M"||e.range===3)) c=Math.min(c,0)-.3; if(tankOpen&&c>0) c*=.5;
    if(mrpOut&&c>0&&(e.cls==="M"||e.range===3)) c*=.8; if(diveSemi&&b.cls==="A"&&c>0) c*=.5; if(saveLast&&c>0) c*=.4; s+=c*plan.counterW;
    const v=VS[b.name+"|"+e.name], tag=v?` (${v[0]>0?"+":""}${Math.round(v[0]*100)}%)`:"";
    const dataNeg=v&&v[0]<=-.01, dataPos=v&&v[0]>=.01;
    if(c>=1&&!dataNeg){countered++;why.push(["+","kontert "+e.name+tag])} else if(c<=-.8&&!dataPos)why.push(["-","schwach gegen "+e.name+tag]);});
  if(slot===5&&countered>=2){s+=.5*countered;why.unshift(["+",`kontert ${countered}/${enemies.length} Gegner`])}
  // Rollen im Team
  const tm=mates.map(get);
  tm.forEach(t=>{const v=SYN[synKey(b.name,t.name)], m=modelSyn(b.name,t.name); s+=m*8;
    if(v){s+=v[0]*8; why.push([v[0]>0?"+":"-",`Kombi ${t.name} (${v[0]>0?"+":""}${Math.round(v[0]*100)}%)`])}});
  if(["T","A","R","M"].includes(b.cls)&&tm.some(t=>t.cls===b.cls)){s-=(b.cls==="M"&&map.open===2)?.4:1.2;why.push(["-","doppelte Rolle ("+CLS[b.cls]+")"])}
  if(b.range===3&&map.open>=1&&tm.length&&!tm.some(t=>t.range===3)){s+=.8;why.push(["+","bringt Reichweite"])}
  if(b.cls==="S"&&["gem","hz","ko"].includes(map.mode)&&tm.length&&!tm.some(t=>t.cls==="S")){s+=.7;why.push(["+","Support fehlt"])}
  if(b.tags.includes("w")&&["ball","heist"].includes(map.mode)&&tm.length&&!tm.some(t=>t.tags.includes("w"))){s+=.6;why.push(["+","Wandbrecher fehlt noch"])}
  if(map.mode==="ball"&&b.cls==="T"&&tm.length===2&&!tm.some(t=>t.cls==="T")){s+=.5}
  // Absicherung gegen spätere Gegner-Picks
  if(plan.riskW>0){
    const before=threats(tm,map), after=threats(tm.concat([b]),map);
    let gain=0;
    for(const k of ["A","R","T"]){
      const d=before[k]-after[k]; gain+=d+(after[k]*-.35);
      if(d>=.3&&(tm.length||k==="T")) why.push(["+",GAIN_LABEL[k]]);
      if(tm.length===2&&after[k]>=.75) why.push(["-",`anfällig: ${THREAT_LABEL[k]}`]);
    }
    s+=gain*plan.riskW*1.6;
  }
  // Assassinen und Brawler ohne Reichweite
  const en=enemies.map(get);
  const snipers=en.filter(e=>e.cls==="M"||(e.range===3&&e.cls==="D")).length;
  const wb=en.some(e=>e.tags.includes("w"));
  const shortR = b.range===1 || b.cls==="A";
  const beatsAll = en.length>=2&&en.every(e=>{const m=matchup(b.name,e.name);return m.n>=150&&m.d>=.02});
  if(b.cls==="A"){
    if(slot<=2){s-=1.8;why.push(["-","Assassine zu früh"])}
    else if(slot===3||(slot===4&&plan.later>0)){const ko=["ko","bounty"].includes(map.mode);
      // Nutzer: Schlägt die Assassine alle sichtbaren Gegner laut Daten (je ≥ +2 %), zählt der Abzug nur halb
      s-=(ko?1.5:.9)*(beatsAll?.5:1);
      why.push(beatsAll?["+","schlägt alle Gegner"]:["-",ko?"riskant vor Last Pick":"Assassine zu früh"])}
    // Last Pick: Assassinen deutlich aufwerten, wenn noch keiner im Team ist (sonst kontert ein Tank/Damage Dealer beide)
    if(slot===5&&!noHide&&!tm.some(t=>t.cls==="A")){s+=1.5;why.unshift(["+","Last Pick: sicher"])}
    if(diveSemi){s-=3;why.unshift(["-",`${enB.find(e=>e.tags.includes("w")).name} hat Wallbreak: Assassine nur mit Vorsicht`])}
    else if(diveOpen){
      if(snipers>=2){s+=.6;why.unshift(["+","Gegner ungeschützt"])}
      if(map.open===2)s-=.4;
    } else {
      if(map.open===2){s-=beatsAll?.6:1.2; if(!why.some(w=>w[1]==="zu offen")) why.unshift(["-","offene Map"])}
      if(snipers>=2){s-=1.8;why.unshift(["-",`${snipers} Sniper mit ${enWB?"Wallbreak":"Schutz"}`])}
      else if(snipers===1&&map.open>=1){s-=.6}
      if(wb&&map.walls<=1){s-=1;why.push(["-","Gegner haben Wallbreak"])}
    }
  } else if(shortR&&map.open===2&&slot>=2&&slot<=3){s-=1;why.push(["-","zu wenig Reichweite"])}
  // Zwei Werfer nur als eigener Last Pick und nur, wenn die Gegner keinen Assassinen haben
  // Mr. P zählt als werfer-ähnlich nur halb
  if(lobby(b)&&tm.some(lobby)){
    const o=tm.find(lobby), wil=b.name==="Willow"||o.name==="Willow", half=!isThrower(b)||!isThrower(o)||wil, other=o.name, enA=enB.find(e=>e.cls==="A");
    // Willow kontrolliert Assassinen mit ihrer Super: Werfer-Duo mit ihr nur halb so riskant (Nutzer)
    const wd=wil&&isThrower(b)&&isThrower(o), lbl=wd?"Werfer-Duo":half?"werfer-ähnliches Duo":"zweiter Werfer";
    if(plan.later>0){s-=half?3:6;why.unshift(["-",wd?`Werfer-Duo mit ${other}`:`${lbl} mit ${other}`])}
    else if(enA){s-=half?2.5:5;why.unshift(["-",`${lbl}, Gegner: ${enA.name}`])}
    else why.push(["+",`${lbl} ok`]);
  }
  // Mr. P lädt seine Super schnell gegen Gegner mit mittlerer Range oder viel HP (sie „füttern“ ihn);
  // gegen Sniper auf offenen Maps kommt er wegen geringerer Reichweite kaum zum Treffen und stirbt schnell
  if(b.name==="Mr. P"){
    const feed=enB.filter(holdsSpace), snip=enB.filter(e=>e.cls==="M"||(e.range===3&&e.cls==="D"&&e.name!=="Vince")); // Nutzer 29.11.: Vince hat nicht mehr Range als Mr. P
    if(feed.length){ s+=Math.min(1.5,.7*feed.length); why.push(["+",`Super-Futter: ${feed.map(e=>e.name).join(", ")}`]) }
    if(snip.length&&map.open>=1){ s-=(map.open===2?1.3:.6)*snip.length;
      why.unshift(["-",`mehr Range: ${snip.map(e=>e.name).join(", ")}`]) }
    else if(map.open===2&&plan.later>0&&snip.length===0){ s-=.5; why.push(["-","Sniper-Gefahr"]) }
  }
  // Gegner mit wenig Schaden: Ein Tank mit viel HP kommt durch, mit Max (Speed) oder Heiler noch besser
  const lowDps=enB.filter(e=>dps(e)<=1.5&&!inL(TANK_KILLERS,e)&&!e.tags.includes("at"));
  const enDone=enemies.length===3, sup=tm.filter(t=>t.tags.includes("h")||t.name==="Max");
  if(b.cls==="T"&&lowDps.length>=2){
    const killer=enB.find(e=>inL(TANK_KILLERS,e)||e.tags.includes("at"));
    let bonus=lowDps.length===3?2.2:enDone?1.4:plan.later>0?.7:1;
    if(killer){ bonus*=.35; why.push(["-",`${killer.name} stoppt Tanks`]) }
    s+=bonus; why.unshift(["+",`wenig Schaden: ${lowDps.map(e=>e.name).join(", ")}`]);
    if(sup.length){s+=.8; why.push(["+",`Support: ${sup[0].name}`])}
  }
  if((b.tags.includes("h")||b.name==="Max")&&lowDps.length>=2&&tm.some(t=>t.cls==="T")){
    s+=1; why.push(["+",`${b.name==="Max"?"Speed":"Heilung"} für euren Tank gegen wenig Schaden`]) }
  // Frank: auf offenen Maps und in Heist schwach. Nur als Last Pick ohne harten Konter beim Gegner,
  // oder an Pick 5, wenn alle harten Konter gebannt/gepickt sind
  if(b.name==="Frank"){
    if(map.open===2||map.mode==="heist"){ s-=1.5; why.unshift(["-",map.mode==="heist"?"schwach in Heist":"offene Map"]) }
    const u=used(), free=FRANK_HARD.filter(n=>!u.has(n.toLowerCase())&&NAMES.includes(n)), enHard=enB.filter(e=>inL(FRANK_HARD,e));
    if(enHard.length){ s-=6; why.unshift(["-",`harter Konter: ${enHard.map(e=>e.name).join(", ")}`]) }
    if(plan.later>0){
      if(free.length){ s-=15; why.unshift(["-",`Konter frei: ${free.slice(0,3).join(", ")}${free.length>3?" …":""}`]) }
      else if(!enHard.length) why.push(["+","Konter alle weg"]);
    } else if(!enHard.length) why.push(["+","kein Frank-Konter"]);
  }
  // Gegner haben noch den Last Pick: ein Team ohne Schutz vor Werfern wird von einem Werfer-Last-Pick bestraft
  if(plan.later>0&&slot>=3&&tm.length){
    const rB=threats(tm,map).R, rA=threats(tm.concat([b]),map).R;
    const stopsR = b.cls==="A"||(inL(SPACE_MAKERS,b)&&mapPr(map,b.name)>=.035)||lobby(b)||inL(FAST_HP,b)||(b.tags.includes("w")&&b.cls!=="T"&&map.walls>=1);
    if(stopsR&&rB>=.6&&rA<=rB-.3){ s+=1.5; why.unshift(["+","stoppt Werfer-Last-Pick"]) }
    else if(slot===4&&rA>=.75){ s-=3; why.unshift(["-","Werfer-Konter droht"]) }
  }
  // Gigi: Gegner mit vielen Projektilen laden ihre Super schnell auf
  // nur als 5. oder Last Pick weit oben, wenn die Gegner mindestens einen passenden Brawler haben
  if(b.name==="Gigi"){ const mp=enB.filter(e=>inL(MULTI_PROJ,e));
    if(mp.length&&slot>=3){ s+=Math.min(7,4+1.5*(mp.length-1))+(slot===5&&mp.length>=2?3.5:0); why.unshift(["+",`Super-Futter: ${mp.map(e=>e.name).join(", ")}`]) }
    else { s-=3; why.push(["-","Gigi erst später"]) } }
  // Nutzer 28.11.: Pick 4/5, Gegner haben noch den Last Pick und eine starke Assassine ist frei (Edgar auf Undermine)
  // → Brawler, die sie hart kontern, nach oben (nur wenn im Team noch keiner sie kontert)
  if((slot===3||slot===4)&&plan.later>0){ const u=used();
    // die vier wahrscheinlichsten freien Assassinen (Pickrate im eigenen Rang), absteigend gewichtet; ab Meta 6, damit Fang mitzählt (Nutzer 29.11.)
    const fa=NAMES.filter(n=>n!==b.name&&!u.has(n.toLowerCase())).map(get).filter(x=>x.cls==="A"&&x.meta>=6&&(!map.st||enemyPr(map,x.name)>=.035))
      .sort((p,q)=>enemyPr(map,q.name)-enemyPr(map,p.name)).slice(0,4);
    // Nutzer 29.11.: ist das Team an Pick 5 schon anfällig für Assassinen, zählen Konter dagegen 1,5-fach …
    const weakA=slot===4&&tm.length&&threats(tm,map).A>=.75;
    const hit=fa.map((a,i)=>({a,w:[1.5,.8,.5,.4][i]})).filter(o=>hardC(b.name,o.a.name)>=.8&&!tm.some(t=>hardC(t.name,o.a.name)>=.8));
    const rare=map.st&&mapPr(map,b.name)<.015?.5:1; // auf der Map kaum gespielt (Tara auf New Horizons): Bonus halb
    if(hit.length){ s+=hit.reduce((z,o)=>z+o.w,0)*(slot===4?1.2:1)*(weakA?1.5:1)*rare; why.push(["+",`stoppt ${hit.slice(0,2).map(o=>o.a.name).join(", ")}`]) }
    // … und wer das Team nicht absichert, bekommt einen deutlichen Abzug (sonst verliert man sofort gegen Mortis, Edgar …)
    if(weakA&&fa.length&&threats(tm.concat([b]),map).A>=.75&&!hit.length){ s-=8; why.unshift(["-","keine Assassinen-Abwehr"]) }
    // Nutzer 29.11.: wer das Team absichert (Gene, Charlie …), nach oben – je nach Map-Winrate (Legendary-Rang: halb/halb)
    else if(weakA&&fa.length&&threats(tm.concat([b]),map).A<.75){ const mr=map.st&&map.st[b.name], l=legS(map,b.name);
      const wr=l&&l[2]>=300?(mr&&mr.n>=100?(mr.wr+l[1])/2:l[1]):(mr&&mr.n>=100?mr.wr:null); // ohne Daten nur kleiner Bonus
      s+=(wr==null?.5:Math.max(.5,Math.min(4,3+(wr-.5)*40)))*rare; why.push(["+","Assassinen-Abwehr"]) } }
  // Nutzer 29.11. abends: auf offenen Maps gegen Gegner-Sniper sind 8-Bit (wird von Snipern gekontert) und Lou (weniger Range) schwach
  if(map.open===2&&en.some(e=>e.cls==="M"||(e.range===3&&e.cls==="D"))){
    if(b.name==="8-Bit"){ s-=8; why.push(["-","schwach vs Sniper"]) }
    if(b.name==="Lou"){ s-=4; why.push(["-","weniger Range"]) } }
  // Nutzer 29.11.: Griff öffnet die Map gegen Gegner mit kurzer Reichweite (Nita, Tanks …)
  if(b.name==="Griff"){ const sr=enB.filter(e=>e.range===1); if(sr.length){ s+=1.5; why.push(["+","öffnet die Map"]) } }
  // Nutzer 29.11. abends: Dynamike sprengt die Wände gegen Hank (Daten +6,1 %)
  if(b.name==="Dynamike"&&enB.some(e=>e.name==="Hank")){ s+=8; why.unshift(["+","öffnet Wände gegen Hank"]) }
  // Colette hat weniger Range als die langen Sniper (Nutzer; Daten sagen eher das Gegenteil, deshalb nur −1)
  { const ls=enB.filter(e=>["Piper","Brock","Mandy","Belle"].includes(e.name)); if(b.name==="Colette"&&ls.length){ s-=1; why.push(["-","weniger Range"]) } }
  // Bolt nur als eigener Last Pick und nur, wenn die Gegner keinen Konter (Lou, Charlie, Colette) haben
  if(b.name==="Bolt"){ const bc=enB.filter(e=>["Lou","Charlie","Colette"].includes(e.name));
    if(slot!==5){ s-=10; why.unshift(["-","nur als Last Pick"]) } else if(bc.length){ s-=10; why.unshift(["-",`Konter: ${bc.map(e=>e.name).join(", ")}`]) } }
  // Darryl an Pick 4/5 vor dem Gegner-Last-Pick, Colette noch frei: sie zerlegt ihn
  if(b.name==="Darryl"&&(slot===3||slot===4)&&plan.later>0&&!used().has("colette")){ s-=3; why.unshift(["-","Colette frei"]) }
  // Nutzer 06.12.: 8-Bit in Heist leicht abwerten, wenn Brock und Colette noch offen sind (Colette lädt ihre Super an seinen HP,
  // Brock hat mehr Reichweite); leicht aufwerten, wenn beide weg sind (gebannt oder im eigenen Team)
  if(b.name==="8-Bit"&&map.mode==="heist"&&plan.later>0){
    const en=enemies.map(e=>e.toLowerCase()), gone=n=>used().has(n)&&!en.includes(n);
    if(!used().has("brock")&&!used().has("colette")){ s-=1.5; why.push(["-","Brock, Colette frei"]) }
    else if(gone("brock")&&gone("colette")){ s+=1.5; why.push(["+","Brock, Colette weg"]) } }
  // Nita nur auf Maps mit vielen Büschen gut oder als Tank-Konter
  if(b.name==="Nita"&&map.bush<2&&!enB.some(e=>e.cls==="T")){ s-=2; why.push(["-","zu wenig Büsche"]) }
  // Gigi lädt ihre Super an Brawlern mit vielen Projektilen auf (inkl. Amber; Griff nicht, Daten: Griff +3,9 % gegen Gigi)
  if(enB.some(e=>e.name==="Gigi")&&inL(MULTI_PROJ,b)&&b.name!=="Griff"){ s-=2.5; why.unshift(["-","füttert Gigi"]) }
  // Maps mit vielen Büschen: einer im Team sollte Büsche scouten können (Nutzer 29.11., Out in the Open)
  if(map.bush===2&&tm.length&&inL(SCOUTS,b)&&!tm.some(t=>inL(SCOUTS,t))){ s+=1.5; why.push(["+","scoutet Büsche"]) }
  // Werfer früh (Pick 1–3): Assassinen sind noch frei und kontern ihn (Nutzer). Mr. P nur leicht. Ausnahme: Map-Bonus (Juju auf Parallel Plays)
  if(lobby(b)&&b.name!=="Mr. P"&&slot<=2&&!(MAP_BONUS[map.name]||{})[b.name]){
    const u=used(), freeA=NAMES.filter(n=>!u.has(n.toLowerCase())).map(get).filter(x=>x.cls==="A"&&x.meta>=7);
    if(freeA.length){ const pen=(1+.5*Math.min(3,freeA.length))*(!isThrower(b)?.25:b.name==="Willow"?.5:1); s-=pen;
      if(pen>=1) why.unshift(["-",`Assassinen frei: ${freeA.slice(0,3).map(x=>x.name).join(", ")}${freeA.length>3?" …":""}`]) }
  }
  // Tank an Pick 4/5, Gegner haben noch den Last Pick: freie harte Tank-Konter bestrafen ihn (Nutzer: Colette gegen Frank).
  // Mit einem zweiten Tank im Team halb so schlimm (Nutzer: „zu viel HP für Colette“). Frank hat eigene Regel.
  if(b.cls==="T"&&b.name!=="Frank"&&b.name!=="Ash"&&(slot===3||slot===4)&&plan.later>0){
    const u=used(), free=TANK_HARD.filter(n=>!u.has(n.toLowerCase())&&NAMES.includes(n));
    if(free.length){ const pen=(free.length>=2?3.5:2)*(tm.some(t=>t.cls==="T")?.5:1); s-=pen;
      why.unshift(["-",`Tank-Konter frei: ${free.slice(0,3).join(", ")}${free.length>3?" …":""}`]) }
  }
  // Ash: Mit Super blocken seine Ratten Einzelschüsse, vor allem in Gem Grab und Brawl Ball stark (Nutzer)
  if(b.name==="Ash"){ const pr=enB.filter(e=>inL(ASH_PREY,e));
    if(pr.length){ const v=Math.min(6,3+1.5*(pr.length-1))*(["gem","ball"].includes(map.mode)?1:.5); s+=v;
      why.unshift(["+",`Ratten blocken ${pr.map(e=>e.name).join(", ")}`]) } }
  // Squeak (Nutzer-Favorit): auf Maps, wo er oft gepickt wird, aufwerten; noch mehr, wenn Assassinen ihn nicht mehr kontern können
  if(b.name==="Squeak"&&popRank(map,"Squeak")<=12){ s+=3; why.unshift(["+","oft gepickt"]);
    const u=used(), freeA=(COUNTERED_BY.Squeak||[]).filter(n=>!u.has(n.toLowerCase())&&NAMES.includes(n));
    if(slot===5){ s+=1; why.push(["+","Last Pick: sicher"]) }
    else if(plan.later>0&&!freeA.length){ s+=1; why.push(["+","Konter alle weg"]) } }
  // Tank gegen Space Maker ohne Anti-Tank beim Gegner (Bobby; Daten: Tanks +2,8 % gegen Space Maker)
  if(b.cls==="T"&&!inL(SPACE_MAKERS,b)){ const sm=enB.filter(isSM);
    if(sm.length&&!enB.some(isAT)){ s+=2; why.unshift(["+","Gegner ohne Anti-Tank"]) } }
  // Aggro-Modi: Ohne Anti-Tank geht es nicht, drei Anti-Tanks sind zu viel (Bobby)
  if(AGGRO_MODES.includes(map.mode)&&tm.length){ const atM=x=>isAT(x)&&!(x.name==="R-T"&&map.mode!=="hz"), at=tm.filter(atM).length;
    const ricoW=b.name==="Rico"&&map.walls>=2&&!enB.some(e=>e.tags.includes("w"));
    if(!at&&atM(b)&&(slot===3||slot===4||tm.length===2)){ s+=2.5; why.unshift(["+","Anti-Tank fehlt"]) }
    else if(!at&&ricoW&&(slot===3||slot===4||tm.length===2)){ s+=1.2; why.unshift(["+","Abpraller gegen Tanks"]) }
    else if(!at&&!atM(b)&&b.name!=="Rico"&&tm.length===2){ s-=1.5; why.push(["-","kein Anti-Tank"]) }
    else if(at>=2&&atM(b)){ s-=2; why.push(["-","schon 2 Anti-Tanks"]) } }
  // Nutzer: Chuck wird fast nur in Heist und Hot Zone gespielt → in anderen Modi weit nach unten
  if(b.name==="Chuck"&&!["heist","hz"].includes(map.mode)){ s-=8; why.unshift(["-","nur Heist/Hot Zone"]) }
  if(b.name==="Chuck"&&team===myTeam()){ s-=1.5; why.push(["-","kein Favorit"]) } // Nutzer 29.11.: Chuck leicht abwerten (nur eigene Picks)
  // Nutzer: Shelly in Heist nur gegen drei Tanks/Nahkämpfer; Abzug umso größer, je seltener sie auf der Map gespielt wird
  if(b.name==="Shelly"&&map.mode==="heist"&&enB.filter(e=>e.cls==="T"||e.range===1).length<3){
    s-=4+6*(1-Math.min(1,mapPr(map,"Shelly")/.05)); why.unshift(["-","schwach in Heist"]) }
  // Nutzer 25.11.: Bull auf Kaboom Canyon abwerten, nie als First Pick (Masters+-Winrate nur aus 88 Spielen)
  if(b.name==="Bull"&&map.name==="Kaboom Canyon"){ s-=slot===0?10:2.5; why.unshift(["-",slot===0?"nie First Pick hier":"schwach hier"]) }
  // Nutzer 25.11.: Melodie ab Pick 4 stärker (reagiert auf Gegner), an Pick 1–3 etwas tiefer
  if(b.name==="Melodie"){ if(slot>=3){ s+=2; const k=why.findIndex(w=>w[1]==="Assassine zu früh"); if(k>=0) why.splice(k,1); why.push(["+","stark ab Pick 4"]) } else { s-=2; if(!why.some(w=>w[1]==="Assassine zu früh")) why.push(["-","besser ab Pick 4"]) } }
  // Gray + Emz in Hot Zone (Nutzer; Daten +3,2 %): Gray-Portal bringt das Team sofort in die Zone, Emz hält sie.
  // Nur Lou (Super friert ein) und Bo (Minen aufs Portal) stoppen die Kombi. Nicht auf Parallel Plays (Gray kaum gespielt).
  const gePart={"Gray":"Emz","Emz":"Gray"}[b.name];
  if(gePart&&map.mode==="hz"&&!GE_OFF.includes(map.name)){
    const stop=enB.filter(e=>GE_STOP.includes(e.name)), u=used(), free=GE_STOP.filter(n=>!u.has(n.toLowerCase()));
    if(tm.some(t=>t.name===gePart)){
      if(stop.length){ s-=2; why.unshift(["-",`${stop.map(e=>e.name).join(", ")} stoppt Kombi`]) }
      else if(free.length&&plan.later>0){ s+=1; why.unshift(["+",`Gray + Emz (${free.join(", ")} frei)`]) }
      else { s+=3; why.unshift(["+","Gray + Emz sicher"]) }
    } else if((slot===1||slot===3)&&!stop.length&&!free.length&&!u.has(gePart.toLowerCase())){
      s+=1; why.unshift(["+","Gray + Emz möglich"]) }
  }
  // Eigener Pick: fehlende Buffies auf dem gewählten Account (Nutzer)
  if(S.pos===slot+1){ if(notReady(b.name)){ s-=25; why.unshift(["-","nicht Power 11 / ohne Hypercharge"]) }
    else { const mb=buffyMiss(b.name); if(mb){ s-=.8*mb; why.unshift(["-",`${mb} Buffies fehlen`]) } } }
  // Heist gegen Chuck: nicht verteidigen, sondern Schaden machen
  if(map.mode==="heist"&&enB.some(e=>e.name==="Chuck")){
    // Nutzer: gegen Chuck plus Assassine (Melodie …) kann sich ein Verteidiger lohnen → kein Abzug
    if(inL(CHUCK_DEFENDERS,b)&&!enB.some(e=>e.cls==="A")){ s-=2.5; why.unshift(["-","Chuck: lieber Safe-Schaden"]) }
    else if(inL(HEIST_HYPER,b)){ s+=1.5; why.unshift(["+","Hyper an Chuck"]) } }
  // Hank braucht Wände: gegnerischer Wallbreak nimmt ihm die Deckung (Nutzer)
  if(b.name==="Hank"){ const w=enB.find(e=>e.tags.includes("w")); if(w){ s-=3; why.unshift(["-",`${w.name} hat Wallbreak`]) }
    // Nutzer: kein Hank, solange Griff, Frank oder Colette noch frei sind und die Gegner noch picken
    const u=used(), fh=["Griff","Frank","Colette"].filter(n=>!u.has(n.toLowerCase())&&NAMES.includes(n));
    if(plan.later>0&&fh.length){ s-=3; why.unshift(["-",`Konter frei: ${fh.join(", ")}`]) } }
  // Antwort-Risiko für alle Brawler (Nutzer): Solange die Gegner noch picken, zählt jeder freie harte Konter als Abzug,
  // gewichtet nach Stärke des Konters. Sind alle harten Konter gebannt/gepickt, gibt es einen Bonus. First Pick nur 35 %
  // (dort steckt das Risiko schon im First-Pick-Wert).
  if(plan.later>0){
    const fc=freeCounters(b.name,used(),map,tm), fr=fc.filter(x=>x.free), w=slot===0?.35:1;
    if(fr.length){ // Die Gegner brauchen nur einen Konter: der beste freie zählt voll, weitere nur wenig
      const pen=Math.min(7,1.5*fr[0].v+.35*fr.slice(1,4).reduce((a,x)=>a+x.v,0))*w; s-=pen;
      if(pen>=.5) why.push(["-",`Konter frei: ${fr.slice(0,3).map(x=>x.n).join(", ")}${fr.length>3?" …":""}`]) }
    else if(fc.length>=2){ s+=1.5*w; why.push(["+","Konter alle weg"]) }
  }
  // Position
  if(slot===0){
    if(inL(BLIND,b)){s+=.8;why.push(["+","sicherer Blind-Pick"])}
    if(b.cls==="T"){s-=.6;why.push(["-","riskanter Blind-Pick"])}
    const hard=(COUNTERED_BY[b.name]||[]).length; if(hard>=4){s-=.4;why.push(["-","viele harte Konter"])}
  }
  if(saveLast&&countered>=1){s-=5.5;why.unshift(["-","für Last Pick aufheben"])}
  if(lpOnly){ if(slot===5){s+=.6;why.push(["+","klassischer Last Pick"])} else if(plan.later>0){s-=1.2;why.push(["-","nur Last Pick"])} }
  // Draft-Siegchance (Modell): wie stark verbessert der Pick die Gewinnwahrscheinlichkeit?
  let dp=null;
  if(MD&&MI[b.name]!=null){ dp=winProb(mates.concat([b.name]),enemies,map)-winProb(mates,enemies,map); s+=dp*40; }
  const mr=map.st&&map.st[b.name];
  // First-Pick-Wert: Siegchance des Brawlers, nachdem der Gegner seinen besten Konter gepickt hat
  let fp=null;
  if(slot===0&&MD&&MI[b.name]!=null){ fp=firstPickValue(b.name,map); const q=fpPercentile(fp); s+=(q-.5)*3;
    if(q>=.8) why.unshift(["+",`schwer zu kontern (Top ${Math.max(1,Math.round((1-q)*100))} %)`]); else if(q<=.25) why.push(["-","leicht zu kontern"]); }
  return {name:b.name,b,s,why,dp,mr,fp};
}
// Ban-Plan je nach Position
// Nutzer-Erfahrung: Brawler, die auf einer Map besonders nerven, im Bann höher (Squeak auf Dry Season, 29.11.)
const BAN_BONUS = {"Dry Season":{"Squeak":[5,"nervig hier"]}, "Hot Potato":{"Bibi":[5,"höchste Winrate hier"]}, "Flaring Phoenix":{"Brock":[4,"stärkster Pick hier"]}}; // Brock FP: 55 % bei 58 % Pickrate (M+), Legendary 55 % // Bibi HP: 57 %/58 %
function banPlan(map){
  ONWATER=WATER_MAPS.includes(map.name); WALLMAP=map.walls>=1; TIGHTMAP=map.open===0||map.name==="Sneaky Fields";
  const u=new Set(S.picks.filter(Boolean).concat(S.bans).map(n=>n.toLowerCase()));
  const pool=NAMES.filter(n=>!u.has(n.toLowerCase())).map(get);
  const ranked=pool.map(b=>({b,p:power(b,map,true)})).sort((x,y)=>y.p-x.p);
  const pos=S.pos||1, team=ORDER[pos-1];
  let reserve=[], intro="";
  if(pos===1){ reserve=ranked.filter(r=>!inL(LASTPICK,r.b)).slice(0,2).map(r=>r.b);
    intro="Du hast First Pick. Lass die zwei stärksten Brawler offen, damit einer davon für dich übrig bleibt. Bann lieber, was die Gegner danach gegen deinen Pick nutzen würden.";}
  else if(team==="A"){ reserve=ranked.filter(r=>!inL(LASTPICK,r.b)).slice(0,1).map(r=>r.b);
    intro="Dein Team hat First Pick, die Gegner haben aber den Last Pick. Lass den besten Brawler für euren First Pick offen und bann Brawler, die als Last Pick gegen euch kontern: Assassinen, Werfer und Anti-Tanks.";}
  else if(pos===6){ intro="Du hast Last Pick und kannst am Ende kontern. Bann die stärksten Blind-Picks, damit die Gegner keinen davon als First Pick nehmen.";}
  else { intro="Die Gegner haben First Pick. Bann die stärksten Brawler der Map, sonst nehmen die Gegner einen davon direkt als First Pick.";}
  const res=new Set(reserve.map(b=>b.name));
  const cands=ranked.filter(r=>!res.has(r.b.name)).map(({b,p})=>{
    let s=p, why=[];
    const mf=mapFit(b,map,true).why.find(x=>x[0]==="+"); if(mf)why.push(mf[1]); else if(b.meta>=8.5)why.push("Top-Meta");
    const mr=map.st&&map.st[b.name], br=mr&&mr.n>=40?mr.br:(b.st?b.st.br:0);
    if(br){ s+=br*5; if(br>=.15) why.unshift(`Banrate ${pct(br)}`) }
    // Nutzer 29.11.: Bann-Vorschläge stärker nach Map-Winrate (Legendary 50/50 wie mapFit), nur Brawler ab 5 % Pickrate
    if(mr&&mr.n>=40&&enemyPr(map,b.name)>=.05){ const l=legS(map,b.name), wl=l&&l[2]>=300?.5+.5*Math.max(0,1-mr.n/300):0;
      const wr=(1-wl)*mr.wr+wl*(l?l[1]:0), n=mr.n+(wl?300:0); s+=(wr-.5)*n/(n+300)*100; if(wr>=.53) why.unshift(`Map-Winrate ${pct1(wr)}`) }
    if(team==="B"&&inL(BLIND,b)){s+=.6;why.unshift("starker First Pick")}
    if(pos===6&&inL(BLIND,b)){s+=.4}
    reserve.forEach(r=>{ if(counter(b,r)>=1.2){s+=1.3;why.unshift("kontert "+r.name)} });
    if(b.name==="Squeak"&&popRank(map,"Squeak")<=12){s+=2.3;why.unshift("oft gepickt")}
    const bb=(BAN_BONUS[map.name]||{})[b.name]; if(bb){s+=bb[0];why.unshift(bb[1])}
    // Bann von Lou/Bo öffnet die Gray-Emz-Kombi für euren Doppel-Pick (2+3 bzw. 4+5)
    if(GE_STOP.includes(b.name)&&map.mode==="hz"&&!GE_OFF.includes(map.name)&&!u.has("gray")&&!u.has("emz")){s+=.8;why.push("öffnet Gray + Emz")}
    if(team==="A"&&pos!==1){ if(b.cls==="A"||b.cls==="R"||inL(LASTPICK,b)||(inL(ANTI_TANK,b)&&["ball","heist"].includes(map.mode))){s+=.9;why.unshift("gefährlicher Last Pick")} }
    if(pos===1&&(b.cls==="A"||inL(LASTPICK,b))){s+=.4}
    if(team==="A"&&b.cls==="A"&&b.meta>=8&&map.walls>=1){s+=.8; if(!why.includes("gefährlicher Last Pick"))why.unshift("gefährlicher Last Pick")}
    return {n:b.name,s,why};
  }).sort((x,y)=>y.s-x.s);
  return {reserve,intro,cands};
}

// ---------- Hilfen für beide Seiten ----------
// Account für die Buffies (Nutzer: auf dem dritten Account fehlen z. B. Mandy- und Chester-Buffies)
let ACCT=store.get("acct",null);
let RANK=store.get("rank","leg"); // "leg" = Legendary, "mp" = Masters+
const BUF=window.BUFFIES||null;
// Fehlende Buffies für den eigenen Pick: −0,8 je fehlendem Buffy (nur Brawler, für die es Buffies gibt)
// Nicht bereit für Ranked (Power < 11, Hypercharge fehlt, nicht freigeschaltet); Trial-Brawler hat jeder
function notReady(name){ return !!(BUF&&ACCT&&BUF.accounts[ACCT]&&(BUF.accounts[ACCT].nr||[]).includes(normN(name))&&!TRIAL.includes(name)) }
function buffyMiss(name){ if(!BUF||!ACCT||!BUF.accounts[ACCT]) return 0; const k=normN(name);
  if(!BUF.avail.includes(k)) return 0; const n=BUF.accounts[ACCT].b[k]; return n==null?0:3-n }
const curMap=()=>allMaps().find(m=>m.name===S.map);
const used=()=>new Set(S.bans.concat(S.picks.filter(Boolean)).map(n=>n.toLowerCase()));
const curSlot=()=>S.picks.findIndex(p=>!p);
const myTeam=()=>S.pos?ORDER[S.pos-1]:null;
// ---------- Verlauf speichern ----------
function recordDraft(){ // fertigen Draft speichern bzw. aktualisieren, wenn ein Pick geändert wurde
  const map=curMap(), mt=myTeam();
  if(!map||!mt||S.picks.some(p=>!p)) return;
  HIST=store.get("hist",[]); // andere Seite (Schnellmodus/Hauptseite) kann inzwischen gespeichert haben
  const mine=S.picks.filter((_,i)=>ORDER[i]===mt), en=S.picks.filter((_,i)=>ORDER[i]!==mt);
  let old=HIST.find(h=>h.id===S.did);
  // Ohne „Neuer Draft“ neu eingetragen (kaum Picks gleich): als eigener Eintrag speichern statt den alten zu überschreiben
  if(old&&(old.map!==map.name||old.picks.filter((p,i)=>p===S.picks[i]).length<3)){S.did=newId();old=null}
  const e={id:S.did,t:old?old.t:Date.now(),map:map.name,mode:map.mode,pos:S.pos,bans:[...S.bans],picks:[...S.picks],
    wp:MD?winProb(mine,en,map):null,res:old?old.res:null,note:old?old.note:"",
    live:S.live?{...S.live}:(old&&old.live)||null,liveBans:S.liveBans||(old&&old.liveBans)||null,...(window.RDC_QUICK||(old&&old.q)?{q:1}:{})};
  if(old&&JSON.stringify(old)===JSON.stringify(e)) return;
  HIST=[e].concat(HIST.filter(h=>h.id!==e.id)).sort((a,b)=>b.t-a.t).slice(0,30); store.set("hist",HIST);
}
```

## Anhang B: sw.js (Offline-Cache)

Original-Datei.

```js
// Offline-Cache. VERSION bei jedem Update erhöhen, damit alle Geräte die neue Fassung laden.
const VERSION = "draft-coach-202612140433";
const CORE = [
  "./",
  "index.html",
  "schnell.html",
  "core.js",
  "data/stats.js",
  "data/buffies.js",
  "manifest.webmanifest",
  "icons/icon-192.png",
  "icons/icon-512.png",
  "icons/apple-touch-icon.png",
  "maps/belle-s-rock.webp",
  "maps/bridge-too-far.webp",
  "maps/center-stage.webp",
  "maps/double-swoosh.webp",
  "maps/dry-season.webp",
  "maps/dueling-beetles.webp",
  "maps/flaring-phoenix.webp",
  "maps/gem-fort.webp",
  "maps/hard-rock-mine.webp",
  "maps/hideout.webp",
  "maps/hot-potato.webp",
  "maps/kaboom-canyon.webp",
  "maps/layer-cake.webp",
  "maps/new-horizons.webp",
  "maps/open-business.webp",
  "maps/out-in-the-open.webp",
  "maps/parallel-plays.webp",
  "maps/pinball-dreams.webp",
  "maps/ring-of-fire.webp",
  "maps/safe-zone.webp",
  "maps/shooting-star.webp",
  "maps/sneaky-fields.webp",
  "maps/triple-dribble.webp",
  "maps/undermine.webp"
];
self.addEventListener("install", e => {
  e.waitUntil(caches.open(VERSION).then(c => c.addAll(CORE)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== VERSION).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener("fetch", e => {
  const req = e.request;
  if (req.method !== "GET") return;
  // Versions-Check der App: immer frisch aus dem Netz, nie aus dem Cache
  if (new URL(req.url).pathname.endsWith("/sw.js")) return;
  // Seite selbst und core.js (Bewertungslogik): erst Netz (für Updates), sonst Cache
  const path = new URL(req.url).pathname;
  if (req.mode === "navigate" || path.endsWith("/core.js")) {
    const key = path.endsWith("/core.js") ? "core.js" : path.endsWith("schnell.html") ? "schnell.html" : "index.html";
    e.respondWith(fetch(req).then(r => { if (r.ok) { const c = r.clone(); caches.open(VERSION).then(x => x.put(key, c)); } return r; })
      .catch(() => caches.match(key)));
    return;
  }
  // Alles andere (Bilder, Icons, Schriften): erst Cache, sonst Netz und merken
  e.respondWith(caches.match(req).then(hit => hit || fetch(req).then(r => {
    if (r.ok || r.type === "opaque") { const c = r.clone(); caches.open(VERSION).then(x => x.put(req, c)); }
    return r;
  })));
});
```

## Anhang C: scripts/update_data.py (lädt und verrechnet alle Statistiken)

Original-Datei. Python 3, nur Standardbibliothek. Aufruf: `python3 scripts/update_data.py` (optional `FORCE=1`, `DRAFT_CACHE=<leerer Ordner>`). Der Abruf `bsproxy.royaleapi.dev/v1/brawlers` braucht einen eigenen Brawl-Stars-API-Key und ist nur ein Notfall-Weg für Brawler-Namen.

```python
#!/usr/bin/env python3
"""
Lädt aktuelle Ranked- und Pro-Daten und schreibt data/stats.js für den Draft Coach.

Quellen
  DraftMeta (draftmeta.com)      Pick-, Win- und Banrate je Rang-Gruppe, gesamt und pro Map
  Brawl Atlas (brawlstars-atlas)  Siegwahrscheinlichkeits-Modell (Synergie, Konter, Map, Skill)
                                 und Map-Winrates je Rang aus Millionen Ranked-Spielen
  Corestats (corestats.pro)       Pro-Scrims: Picks, Siege, Bans, Matchups, Kombis
  BrawlLab (brawllab.gg)          Ranked-Matchups und Teammate-Winrates
  BrawlPick (brawlpick.app)       Konter-Winrates mit "vs expected"
  Brawlytics (brawlytics.pro)     Pick- und Winrate der Top 1.500 Ranked-Spieler (14 Tage), gesamt und pro Map

Gewichtung der Rang-Gruppen: Pro 40 %, Masters III 35 %, Masters I+II 25 %.
Kleine Stichproben werden zum Masters+-Gesamtwert hin gezogen.

Aufruf:  python3 scripts/update_data.py
         FORCE=1 schreibt auch, wenn die Prüfung „genug neue Daten“ nicht bestanden ist.
Exit-Code 3 = kein Update (zu wenig neue Daten), nichts wurde geändert.
"""
import html as html_lib
import collections, datetime, itertools, json, math, os, re, ssl, sys, time, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "stats.js")
SW = os.path.join(ROOT, "sw.js")
WEIGHTS = {"pro": 0.40, "m3": 0.35, "m12": 0.25}
DM_RANKS = {"pro": "pro", "m3": "masters-iii", "m12": "masters-i,masters-ii"}
ATLAS_RANKS = {"m12": (19, 20), "m3": (21,), "pro": (22,)}   # Atlas-Skala: 19 = Masters I … 22 = Pro
UA = "DraftCoachDataBot/1.0"
CTX = ssl.create_default_context(cafile=os.environ.get("SSL_CERT_FILE") or None)

RANKED_MAPS = {  # Ranked Season 51 (ab 19.11.2026)
    "Hard Rock Mine": "gemGrab", "Gem Fort": "gemGrab", "Undermine": "gemGrab", "Double Swoosh": "gemGrab",
    "Center Stage": "brawlBall", "Pinball Dreams": "brawlBall", "Sneaky Fields": "brawlBall", "Triple Dribble": "brawlBall",
    "Safe Zone": "heist", "Hot Potato": "heist", "Kaboom Canyon": "heist", "Bridge Too Far": "heist",
    "Dueling Beetles": "hotZone", "Open Business": "hotZone", "Parallel Plays": "hotZone", "Ring of Fire": "hotZone",
    "Belle's Rock": "knockout", "Flaring Phoenix": "knockout", "New Horizons": "knockout", "Out in the Open": "knockout",
    "Shooting Star": "bounty", "Hideout": "bounty", "Layer Cake": "bounty", "Dry Season": "bounty",
}

def log(*a): print(*a, file=sys.stderr, flush=True)

CACHE = os.environ.get("DRAFT_CACHE")  # optional: Ordner für Zwischenspeicher, z. B. bei Fehlersuche
def get(url, kind="json", tries=3, pause=0.35):
    if CACHE:
        import hashlib
        path = os.path.join(CACHE, hashlib.sha1(url.encode()).hexdigest() + ".cache")
        if os.path.exists(path):
            body = open(path, "rb").read()
            return json.loads(body) if kind == "json" else body.decode("utf-8", "ignore")
    body = _fetch(url, tries, pause)
    if body is None: return None
    if CACHE:
        os.makedirs(CACHE, exist_ok=True); open(path, "wb").write(body)
    try:
        return json.loads(body) if kind == "json" else body.decode("utf-8", "ignore")
    except ValueError:
        log("  ! keine gültige Antwort:", url); return None

def _fetch(url, tries, pause):
    err = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json, text/html;q=0.9"})
            with urllib.request.urlopen(req, timeout=120, context=CTX) as r:
                body = r.read()
            time.sleep(pause)
            return body
        except Exception as e:  # Netzwerkfehler: kurz warten, erneut versuchen
            err = e
            time.sleep(2 * (i + 1))
    log("  ! fehlgeschlagen:", url, err)
    return None

# ---------- Namen vereinheitlichen (Schreibweise aus core.js, Brawler-Liste RAW) ----------
html = open(os.path.join(ROOT, "core.js"), encoding="utf-8").read()
raw = html[html.index("const RAW = `") + 13:]
NAMES = [l.split("|")[0] for l in raw[:raw.index("`")].split("\n")]
LOW = {re.sub(r"[^a-z0-9]", "", n.lower()): n for n in NAMES}
def nm(x):
    k = re.sub(r"[^a-z0-9]", "", str(x).lower())
    return LOW.get(k, str(x).title())

ID2NAME = {}
def r4(x): return None if x is None else round(x, 4)
def shrink(v, n, prior, k):  # kleine Stichprobe -> Richtung prior
    if v is None or n is None: return prior
    return (v * n + prior * k) / (n + k)

today = datetime.datetime.now(datetime.timezone.utc).date()
d_to = today.strftime("%Y%m%d"); d_from = (today - datetime.timedelta(days=7)).strftime("%Y%m%d")
sources = {}
FORCE = os.environ.get("FORCE") == "1"
try:   # bisheriger Stand: für die Prüfung „genug neue Daten“ und als Rückfall bei Ausfällen
    OLD = json.loads(open(OUT, encoding="utf-8").read().split("=", 1)[1].strip().rstrip(";"))
except Exception:
    OLD = {}
OLD_SRC = OLD.get("sources", {})

# Offizielle Brawler-Liste (Supercell-IDs): DraftMeta nennt neue Brawler anfangs nur „#16000111“ (Thunder Frogs, 12/2026)
API_NAMES = {}
try:
    req = urllib.request.Request("https://bsproxy.royaleapi.dev/v1/brawlers", headers={"Accept": "application/json", "Authorization": "Bearer proxy-injected"})
    with urllib.request.urlopen(req, timeout=30, context=CTX) as r:
        API_NAMES = {b["id"]: nm(b["name"]) for b in json.load(r)["items"]}
except Exception as e:
    log("  ! Brawl-Stars-API (Brawler-Liste) nicht erreichbar:", e)
def dm_name(b):
    n = str(b.get("name") or "")
    return API_NAMES.get(b["brawlerId"], nm(n)) if not n or n.startswith("#") else nm(n)

# ---------- DraftMeta: Raten je Rang-Gruppe ----------
def dm_bans(rank, mp=None):
    q = {"endpoint": "bans", "from": d_from, "to": d_to, "rank": rank}
    if mp: q["map"] = mp
    d = get("https://draftmeta.com/api/brawl-stars/battle-stats?" + urllib.parse.urlencode(q))
    if not d or not d.get("ok"): return None
    data = d["data"]; rows = {}
    for b in data.get("brawlers", []):
        ID2NAME[b["brawlerId"]] = dm_name(b)
        rows[dm_name(b)] = {"pr": b.get("pickRate"), "br": b.get("banRate"), "wr": b.get("winRate"), "n": b.get("games", 0)}
    return {"drafts": data.get("drafts", 0), "rows": rows}

# DM_SKIP=1: DraftMeta nur für die Brawler-IDs abrufen (BrawlLab braucht sie), z. B. bei Serverfehlern;
# brawlers/maps/leg danach aus dem alten Stand übernehmen (scratchpad merge oder von Hand)
DM_SKIP = os.environ.get("DM_SKIP") == "1"
log("DraftMeta: Gesamtwerte …")
DM = {"all": {}, "maps": collections.defaultdict(dict)}
for g, rank in DM_RANKS.items():
    DM["all"][g] = None if DM_SKIP and g != "m12" else dm_bans(rank)
log("DraftMeta: Werte pro Map …" + (" übersprungen" if DM_SKIP else ""))
for mp in RANKED_MAPS:
    for g, rank in DM_RANKS.items():
        DM["maps"][mp][g] = None if DM_SKIP else dm_bans(rank, mp)
sources["draftmeta"] = {"from": d_from, "to": d_to,
    "drafts": {g: (DM["all"][g] or {}).get("drafts", 0) for g in DM_RANKS}}
# Legendary (I–III nur zusammen abrufbar): nicht in der Gewichtung, nur für den Rang-Schalter der App
# (Pick- und Winrate je Map: was Gegner in Legendary wirklich picken, was dort trotzdem gewinnt)
log("DraftMeta: Legendary …")
def leg_rows(d):
    return {n: [r4(r["pr"]), r4(r["wr"]), r["n"]] for n, r in (d or {"rows": {}})["rows"].items()
            if n in NAMES and r["pr"] is not None and r["wr"] is not None}
_leg_all = None if DM_SKIP else dm_bans("legendary")
LEG = {"drafts": (_leg_all or {}).get("drafts", 0), "all": leg_rows(_leg_all),
       "maps": {mp: ({} if DM_SKIP else leg_rows(dm_bans("legendary", mp))) for mp in RANKED_MAPS}}
if not LEG["drafts"] and OLD.get("leg"):   # DraftMeta ausgefallen: Legendary-Werte vom letzten Stand behalten
    LEG = OLD["leg"]; sources["draftmeta"]["note"] = "Legendary-Werte vom letzten Stand behalten"
sources["draftmeta"]["drafts"]["leg"] = LEG["drafts"]

# Hinweis: DraftMeta bietet auch eine Draft-Opening-Analyse, die ist aber rang-unabhängig
# ("rank-blind") und passt nicht zu Masters/Pro. Den First-Pick-Wert berechnet die App deshalb
# selbst mit dem Brawl-Atlas-Modell auf dem gewichteten Rang-Niveau.

# ---------- Corestats: Pro-Scrims der letzten 9 Tage ----------
def rsc_payload(t):
    return "".join(json.loads(m.group(1)) for m in re.finditer(r'self\.__next_f\.push\(\[1,("(?:[^"\\]|\\.)*")\]\)', t))
def rsc_arrays(p, key):
    dec = json.JSONDecoder(); i = 0; out = []
    while True:
        i = p.find('"%s":' % key, i)
        if i < 0: return out
        try: out.append(dec.raw_decode(p, i + len(key) + 3)[0])
        except Exception: pass
        i += 1

log("Corestats: Pro-Scrims …")
matches = {}
for k in range(9):
    day = (today - datetime.timedelta(days=k)).isoformat()
    t = get("https://corestats.pro/scrims?date=" + day, kind="text", pause=1.0)
    if not t: continue
    for arr in rsc_arrays(rsc_payload(t), "scrims"):
        if isinstance(arr, list):
            for s in arr:
                if isinstance(s, dict) and s.get("id"): matches[s["id"]] = s
MODES = {"gemGrab", "brawlBall", "heist", "hotZone", "knockout", "bounty"}
M = [m for m in matches.values() if m.get("mode") in MODES and m.get("winner") in (0, 1) and len(m.get("sides", [])) == 2]
SC = collections.defaultdict(lambda: [0, 0, 0])                      # picks, wins, bans
SC_VS = collections.defaultdict(lambda: [0, 0]); SC_SYN = collections.defaultdict(lambda: [0, 0])
for m in M:
    sides = [[nm(p["brawler"]) for p in s.get("players", [])] for s in m["sides"]]
    for b in {nm(x["name"]) for s in m["sides"] for x in s.get("bans", [])}:
        SC[b][2] += 1
    for i, side in enumerate(sides):
        w = 1 if m["winner"] == i else 0
        for b in side:
            SC[b][0] += 1; SC[b][1] += w
        for a, c in itertools.combinations(sorted(set(side)), 2):
            SC_SYN[(a, c)][0] += 1; SC_SYN[(a, c)][1] += w
        for x in side:
            for y in sides[1 - i]:
                SC_VS[(x, y)][0] += 1; SC_VS[(x, y)][1] += w
NSC = len(M)
sources["corestats"] = {"sets": NSC, "from": (today - datetime.timedelta(days=8)).isoformat(), "to": today.isoformat()}
log(f"  {NSC} Scrim-Spiele")

# ---------- Brawlytics: Top 1.500 Ranked-Spieler, letzte 14 Tage ----------
# Nur HTML-Seiten /ranked/meta (robots.txt erlaubt sie, /api/ nicht). Pick-% je Spiel (Summe ≈ 600 %) wie DraftMeta.
# Ban-% stammt dort aus Turnieren (passt nicht zu Ranked) und wird nicht genutzt.
# Zählt für Pro und Masters III (Top-Spieler), mit halbem Gewicht je Spiel (14 statt 7 Tage).
BLY_GROUPS = ("pro", "m3"); BLY_W = 0.5
def bly_page(q=""):
    t = get("https://brawlytics.pro/ranked/meta" + q, kind="text", pause=1.0)
    if not t: return None, None
    rows = {nm(urllib.parse.unquote(n)): (float(pk) / 100, float(wr) / 100) for n, pk, wr in
            re.findall(r'href="/esport/brawler/([^"]+)" class="brawler-card"\s*data-picks="([\d.]+)" data-winrate="([\d.]+)"', t)}
    g = re.search(r"Overview\s*Games\s*([\d,]+)", re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t)))
    games = int(g.group(1).replace(",", "")) if g else 0
    if not rows or not games: return None, t
    return {"games": games, "rows": rows}, t
log("Brawlytics …")
BLY = {"all": None, "maps": {}}
BLY["all"], _t = bly_page()
slugs = {}
for mode in ("gem_grab", "brawl_ball", "heist", "hot_zone", "knockout", "bounty"):
    _, t = bly_page("?mode=" + mode)
    for slug, label in re.findall(r'href="/ranked/meta\?map=([a-z0-9_]+)">.*?<span[^>]*>([^<]+)</span>', t or "", re.S):
        slugs[re.sub(r"[^a-z0-9]", "", html_lib.unescape(label).lower())] = slug
for mp in RANKED_MAPS:
    slug = slugs.get(re.sub(r"[^a-z0-9]", "", mp.lower()))
    if slug: BLY["maps"][mp] = bly_page("?map=" + slug)[0]
if BLY["all"]:
    sources["brawlytics"] = {"games": BLY["all"]["games"], "days": 14,
                             "maps": {mp: d["games"] for mp, d in BLY["maps"].items() if d}}
    log(f"  {BLY['all']['games']} Spiele, {len(sources['brawlytics']['maps'])} Maps")

def add_bly(row, b, drafts, games):
    """DraftMeta-/Atlas-Zeile {wr,pr,br,n} mit Brawlytics (pick, win) mischen: Winrate nach Spielen, Pickrate nach Stichprobe."""
    if not b or not games: return row
    pk, wr = b; nb = pk * games * BLY_W; gb = games * BLY_W
    if not row: return {"wr": wr, "pr": pk, "br": None, "n": round(nb)}
    n0 = row.get("n") or 0
    w0 = row["wr"] if row.get("wr") is not None else wr
    pr = pk if row.get("pr") is None else (row["pr"] * drafts + pk * gb) / (drafts + gb)
    return dict(row, wr=(w0 * n0 + wr * nb) / (n0 + nb) if n0 + nb else wr, pr=pr, n=round(n0 + nb))

# ---------- Brawl Atlas: Modell + Map-Winrates je Rang ----------
log("Brawl Atlas …")
A = get("https://brawlstars-atlas.pages.dev/assets/app.js", kind="text")
ver = re.search(r'assets/data\.json\?v=([a-z0-9]+)', A or "")
AT = get("https://brawlstars-atlas.pages.dev/assets/data.json" + ("?v=" + ver.group(1) if ver else ""), pause=0.5)
MODEL = None; ATLAS_MAP = {}; ATLAS_NOTE = None
# Kurz nach Season-Start hat Atlas kaum Masters-Spiele (Rang-Reset). Das Modell der neuen Season ist trotzdem
# brauchbar (aktuelle Balance); fehlende Rang-Gruppen bekommen den Skill der höchsten vorhandenen Gruppe.
# Nur wenn fast gar keine Masters-Spiele da sind: ATLAS_FALLBACK=<data.json> oder bisheriges Modell behalten.
def masters_games(at): return sum(c[4] for c in at["ratings"]["cells"] if c[2] >= 19)
if AT and masters_games(AT) < 300:
    log(f"  neue Atlas-Season {AT['season']['season']}: nur {masters_games(AT)} Masters-Spiele, zu wenig")
    fb = os.environ.get("ATLAS_FALLBACK")
    AT = json.load(open(fb)) if fb and os.path.exists(fb) else None
    if AT: ATLAS_NOTE = "Rückfall auf andere Season"; log("  nutze", AT["season"]["season"])
    else:
        try:
            old = json.loads(open(OUT, encoding="utf-8").read().split("=", 1)[1].strip().rstrip(";"))
            MODEL = old.get("model"); sources["atlas"] = dict(old.get("sources", {}).get("atlas", {}), note="Modell aus letzter Aktualisierung behalten")
            log("  behalte bisheriges Atlas-Modell")
        except Exception as e: log("  ! kein altes Modell:", e)
if AT:
    mo, se = AT["model"], AT["season"]
    vocab = [nm(v) for v in mo["vocab"]]
    rmin, nranks = se["rank_min"], se["rank_max"] - se["rank_min"] + 1
    skill = {}
    for g, ranks in ATLAS_RANKS.items():
        n = s = 0
        for d, mi, r, _, cn, csum, band in AT["ratings"]["cells"]:
            if r in ranks: n += cn; s += csum
        skill[g] = s / n if n else None
    order = ["m12", "m3", "pro"]   # Atlas hat keine Pro-Lobbys; fehlende Gruppen: nächstniedrigere vorhandene
    for i, g in enumerate(order):
        if skill.get(g) is None: skill[g] = next((skill[h] for h in reversed(order[:i]) if skill.get(h) is not None), 0.0)
    rnd = lambda v: [round(x, 4) for x in v]
    MODEL = {
        "names": vocab, "w": rnd(mo["w"]),
        "syn": [rnd(v) for v in mo["e_syn"]], "att": [rnd(v) for v in mo["e_att"]],
        "def": [rnd(v) for v in mo["e_def"]], "ctx": [rnd(v) for v in mo["e_ctx"]],
        "maps": {mp: rnd(mo["m_map"][mo["maps"].index(mp)]) for mp in RANKED_MAPS if mp in mo["maps"]},
        "modes": {md: rnd(mo["m_mode"][i]) for i, md in enumerate(mo["modes"])},
        "vskill": rnd(mo["v_skill"]),
        "skill": {g: round(v, 4) for g, v in skill.items()},
        "skillW": round(sum(WEIGHTS[g] * skill[g] for g in WEIGHTS), 4),
    }
    days = len(AT["ratings"]["days"]); maps = se["maps"]
    for c in AT["characters"]:
        name = nm(c["name"]); grid = c["daily_rank_grid"]
        for mp in RANKED_MAPS:
            if mp not in maps: continue
            mi = maps.index(mp); out = {}
            for g, ranks in ATLAS_RANKS.items():
                n = w = 0
                for d in range(days):
                    for r in ranks:
                        at = ((d * len(maps) + mi) * nranks + (r - rmin)) * 2
                        n += grid[at]; w += grid[at + 1]
                out[g] = (n, w)
            ATLAS_MAP.setdefault(mp, {})[name] = out
    sources["atlas"] = {"season": se["season"], "games": se["games"], "from": se["first_day"], "to": se["last_day"]}
    if ATLAS_NOTE: sources["atlas"]["note"] = ATLAS_NOTE

# Brawler-IDs fehlen (DraftMeta nicht erreichbar)? Dann aus der offiziellen API (gleiche Supercell-IDs, Proxy setzt den Schlüssel ein)
if not ID2NAME and API_NAMES:
    ID2NAME.update(API_NAMES); log(f"Brawler-IDs aus der Brawl-Stars-API: {len(ID2NAME)}")
if not ID2NAME:
    try:
        req = urllib.request.Request("https://bsproxy.royaleapi.dev/v1/brawlers", headers={"Accept": "application/json", "Authorization": "Bearer proxy-injected"})
        with urllib.request.urlopen(req, timeout=30) as r:
            for b in json.load(r)["items"]: ID2NAME[b["id"]] = nm(b["name"])
        log(f"Brawler-IDs aus der Brawl-Stars-API: {len(ID2NAME)}")
    except Exception as e:
        log("  ! Brawler-IDs nicht verfügbar:", e)
# ---------- BrawlLab: Matchups und Teammates (Ranked, alle Ränge) ----------
LAB_VS = {}; LAB_SYN = {}
ids = sorted(ID2NAME)
log(f"BrawlLab: {len(ids)} Brawler …")
for bid in ids:
    for kind, key, store in (("brawler_matchups", "opponent_id", LAB_VS), ("brawler_teammates", "teammate_id", LAB_SYN)):
        rows = get(f"https://brawllab.gg/analytics/{kind}?brawler_id={bid}&min_games=5&limit=5000", pause=0.25)
        if not isinstance(rows, list): continue
        agg = collections.defaultdict(lambda: [0, 0])
        for r in rows:
            if r.get("brawler_id") != bid or not r.get(key): continue
            agg[r[key]][0] += r.get("ranked_decided_games") or 0
            agg[r[key]][1] += r.get("ranked_wins") or 0
        tot_n = sum(v[0] for v in agg.values()); tot_w = sum(v[1] for v in agg.values())
        base = tot_w / tot_n if tot_n else 0.5
        for oid, (n, w) in agg.items():
            if n >= 40 and oid in ID2NAME:
                store[(ID2NAME[bid], ID2NAME[oid])] = (n, shrink(w / n, n, base, 30) - base)
sources["brawllab"] = {"pairs_vs": len(LAB_VS), "pairs_syn": len(LAB_SYN)}

# ---------- BrawlPick: Konter-Tabellen ----------
log("BrawlPick …")
BP_VS = {}
idx = get("https://www.brawlpick.app/brawlers", kind="text") or ""
slugs = sorted(set(re.findall(r'href="/brawlers/([a-z0-9-]+)"', idx)))
row = re.compile(r"\| ([A-Z0-9][A-Za-z0-9.&' -]*?) \|(?: \|)* ([\d.]+) \| % \|(?: \|)* \d+ \| – \| \d+ \| % \|(?: \|)* (?:\+ \| )?(-?[\d.]+) \|(?: \|)* ([\d,]+) \|")
for slug in slugs:
    t = get(f"https://www.brawlpick.app/brawlers/{slug}/counters", kind="text", pause=0.3)
    if not t: continue
    txt = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " | ", re.sub(r"(?s)<(script|style).*?</\1>", "", t)))
    head = re.search(r"Which brawlers beat \| ([^|]+?) \|", txt)
    if not head: continue
    target = nm(head.group(1).strip())
    for name, wr, vs, games in row.findall(txt[txt.find("Best counters to"):]):
        n = int(games.replace(",", ""))
        BP_VS[(nm(name), target)] = (n, float(vs) / 100)
sources["brawlpick"] = {"pairs": len(BP_VS)}

# ---------- Zusammenführen ----------
def group_stats(rows_by_group, scrim=None, nsc=0):
    """rows_by_group: {g: {pr,br,wr,n}} -> gewichtete Werte mit Schrumpfung."""
    present = {g: r for g, r in rows_by_group.items() if r}
    if not present: return None
    tot_n = sum(r["n"] for r in present.values()) or 1
    prior_wr = sum((r["wr"] or .5) * r["n"] for r in present.values()) / tot_n
    pri_pr = sum((r["pr"] or 0) for r in present.values()) / len(present)
    pri_br = sum((r["br"] or 0) for r in present.values()) / len(present)
    out = {}
    for g in WEIGHTS:
        r = present.get(g) or {"wr": None, "pr": None, "br": None, "n": 0}
        wr = shrink(r["wr"], r["n"], prior_wr, 150)
        pr = r["pr"] if r["pr"] is not None else pri_pr   # Raten beziehen sich auf alle Drafts der Gruppe
        br = r["br"] if r["br"] is not None else pri_br
        if g == "pro" and scrim and nsc:  # Pro = Ranked-Pro-Rang und Pro-Scrims, nach Stichprobe gemischt
            p, w, b = scrim; sw = smw(w, p)
            # geschrumpfter Ranked-Wert zählt mit seinen Spielen + Schrumpf-Gewicht (150), damit wenige Scrims
            # ohne Ranked-Pro-Daten nicht allein den Pro-Wert bestimmen (z. B. 5 Scrims, 0 Siege -> 33 %)
            npro = (r["n"] or 0) + 150
            wr = (wr * npro + sw * p) / (npro + p)
            pr = (pr + p / nsc) / 2       # Anteil der Scrim-Spiele, in denen er gepickt wurde
            br = (br + b / nsc) / 2
        out[g] = (wr, pr, br, r["n"])
    W = lambda i: sum(WEIGHTS[g] * out[g][i] for g in WEIGHTS)
    return {"wr": r4(W(0)), "pr": r4(W(1)), "br": r4(W(2)), "n": sum(o[3] for o in out.values()),
            "g": {g: [r4(o[0]), r4(o[1]), r4(o[2]), o[3]] for g, o in out.items()}}
def smw(w, n, k=10): return (w + .5 * k) / (n + k)

brawlers = {}
for name in NAMES:
    rows = {g: (DM["all"][g] or {"rows": {}})["rows"].get(name) for g in WEIGHTS}
    if BLY["all"]:
        for g in BLY_GROUPS:
            rows[g] = add_bly(rows[g], BLY["all"]["rows"].get(name), (DM["all"][g] or {}).get("drafts", 0), BLY["all"]["games"])
    st = group_stats(rows, SC.get(name), NSC)
    if st:
        if name in SC: st["scrim"] = SC[name]
        brawlers[name] = st

maps = {}
for mp in RANKED_MAPS:
    maps[mp] = {}
    for name in NAMES:
        rows = {}
        for g in WEIGHTS:
            dm = (DM["maps"][mp].get(g) or {"rows": {}})["rows"].get(name)
            an, aw = (ATLAS_MAP.get(mp, {}).get(name, {}).get(g) or (0, 0))
            if dm or an:  # DraftMeta (aktuell) und Atlas (vorige Season) nach Spielen mischen
                dn = dm["n"] if dm else 0
                dwr = (dm.get("wr") or .5) if dm else .5
                wr = (dwr * dn + aw) / (dn + an) if dn + an else None
                rows[g] = {"wr": wr, "pr": dm["pr"] if dm else None, "br": dm["br"] if dm else None, "n": dn + an}
            bm = BLY["maps"].get(mp)
            if bm and g in BLY_GROUPS:
                rows[g] = add_bly(rows.get(g), bm["rows"].get(name), (DM["maps"][mp].get(g) or {}).get("drafts", 0), bm["games"])
        st = group_stats(rows) if rows else None
        if not st: continue
        st.pop("g", None)
        maps[mp][name] = st

def merge_pairs(parts):
    """parts: [(weight, {(a,b): (n, adv)})] -> {(a,b): [adv, n]} gewichtet nach Quelle und Stichprobe."""
    acc = collections.defaultdict(lambda: [0.0, 0.0, 0])
    for wsrc, d in parts:
        for key, (n, adv) in d.items():
            c = wsrc * n / (n + 100)
            acc[key][0] += c * adv; acc[key][1] += c; acc[key][2] += n
    return {k: [round(v[0] / v[1], 4), v[2]] for k, v in acc.items() if v[1] > 0 and abs(v[0] / v[1]) >= 0.02}

base = {b: smw(v[1], v[0]) for b, v in SC.items()}
cs_vs = {(a, b): (n, smw(w, n, 8) - base[a]) for (a, b), (n, w) in SC_VS.items() if n >= 12}
cs_syn = {(a, b): (n, smw(w, n, 8) - (base[a] + base[b]) / 2) for (a, b), (n, w) in SC_SYN.items() if n >= 12}
lab_syn = {tuple(sorted(k)): v for k, v in LAB_SYN.items()}
# BrawlLab und BrawlPick haben keinen Datumsfilter (können Spiele vor dem letzten Balance-Update enthalten): halbe Gewichtung
VS = merge_pairs([(WEIGHTS["pro"], cs_vs), (0.15, LAB_VS), (0.15, BP_VS)])
SYN = merge_pairs([(WEIGHTS["pro"], cs_syn), (0.3, lab_syn)])

stats = {
    "generated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    "weights": WEIGHTS, "sources": sources,
    "brawlers": brawlers, "maps": maps, "model": MODEL, "leg": LEG,
    "vs": {f"{a}|{b}": v for (a, b), v in VS.items()},
    "syn": {f"{a}|{b}": v for (a, b), v in SYN.items()},
}
# ---------- Prüfung: genug neue Daten? (wöchentliches Update) ----------
def _n(src, *keys):
    for k in keys: src = (src or {}).get(k) if isinstance(src, dict) else None
    return src or 0
fresh, why = [], []
if _n(sources, "draftmeta", "drafts", "m3") + _n(sources, "draftmeta", "drafts", "m12") >= 5000: fresh.append("DraftMeta")
if _n(sources, "brawlytics", "games") >= 50000: fresh.append("Brawlytics")
if NSC >= 200: fresh.append("Corestats")
if AT and (sources.get("atlas", {}).get("to", "") > OLD_SRC.get("atlas", {}).get("to", "")): fresh.append("Brawl Atlas")
try:
    age = (datetime.datetime.now(datetime.timezone.utc) - datetime.datetime.strptime(OLD["generated"], "%Y-%m-%d %H:%M UTC")
           .replace(tzinfo=datetime.timezone.utc)).total_seconds() / 86400
except Exception:
    age = 99
if age < 5: why.append(f"letztes Update erst vor {age:.1f} Tagen")
if not {"DraftMeta", "Brawlytics"} & set(fresh): why.append("weder DraftMeta noch Brawlytics liefern genug Spiele")
if len(fresh) < 2: why.append("weniger als 2 Quellen mit neuen Daten")
# Season-Reset: Masters-Stichprobe bricht ein -> alten Stand behalten
old_m = _n(OLD_SRC, "draftmeta", "drafts", "m3") + _n(OLD_SRC, "draftmeta", "drafts", "m12")
new_m = _n(sources, "draftmeta", "drafts", "m3") + _n(sources, "draftmeta", "drafts", "m12")
old_b, new_b = _n(OLD_SRC, "brawlytics", "games"), _n(sources, "brawlytics", "games")
if old_m and new_m < 0.4 * old_m and (not old_b or new_b < 0.5 * old_b):
    why.append(f"Masters-Drafts eingebrochen ({new_m} statt {old_m}, z. B. Season-Reset)")
log("Neue Daten:", ", ".join(fresh) or "keine")
# Brawler in den Daten, die core.js (RAW) noch nicht kennt: von Hand ergänzen (Klasse, Range, Tags, Porträt)
seen = set((BLY["all"] or {"rows": {}})["rows"]) | {n for d in DM["all"].values() if d for n in d["rows"]}
unknown = sorted(n for n in seen if n not in NAMES)
if unknown: log("NEUE BRAWLER (fehlen in RAW in core.js):", ", ".join(unknown))
if why and not FORCE:
    log("KEIN UPDATE:", "; ".join(why)); sys.exit(3)
if why: log("FORCE=1, trotzdem schreiben:", "; ".join(why))

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    f.write("// Automatisch erzeugt von scripts/update_data.py – nicht von Hand bearbeiten.\n")
    f.write("window.STATS = " + json.dumps(stats, ensure_ascii=False, separators=(",", ":")) + ";\n")
# Offline-Cache-Version erhöhen, damit installierte Apps die neuen Daten laden
ver = f"{datetime.datetime.now(datetime.timezone.utc):%Y%m%d%H%M}"
sw = open(SW, encoding="utf-8").read()
sw = re.sub(r'const VERSION = "[^"]*";', f'const VERSION = "draft-coach-{ver}";', sw)
open(SW, "w", encoding="utf-8").write(sw)
# App-Version in core.js gleich halten (Anzeige „App-Version“ + Update-Hinweis)
CORE = os.path.join(ROOT, "core.js")
core = open(CORE, encoding="utf-8").read()
open(CORE, "w", encoding="utf-8").write(re.sub(r'const APP_VERSION = "[^"]*";', f'const APP_VERSION = "{ver}";', core))
IDX = os.path.join(ROOT, "index.html")
idx = open(IDX, encoding="utf-8").read()
# Changelog-Eintrag für das Daten-Update oben einfügen
now = datetime.datetime.now(datetime.timezone.utc)
idx = idx.replace("const CHANGELOG = [\n", "const CHANGELOG = [\n" + f' {{v:"{ver}", d:"{now:%d.%m.%Y}", t:"Daten aktualisiert", items:["Statistiken neu geladen (Stand {stats["generated"]}). Neue Daten von: {", ".join(fresh)}."]}},\n', 1)
open(IDX, "w", encoding="utf-8").write(idx)
log(f"Fertig: {OUT} ({os.path.getsize(OUT) // 1024} KB) · {len(brawlers)} Brawler · {len(VS)} Matchups · {len(SYN)} Kombis")
```
