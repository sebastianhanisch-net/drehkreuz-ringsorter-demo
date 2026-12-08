# ANIMATION.md: Draufsicht mit Animation (Schnittstelle und Wiederverwendung)

Diese Datei beschreibt die Draufsicht des Ringsorters so, dass dieselbe Komponente in eine andere Demo des Hubs übernommen werden kann (Kopie der Dateien, kein Import zwischen Demo-Ordnern). Die Draufsicht ist die **Referenz**; der Stand der Prüfungen steht am Ende. Modellannahmen, keine Branchendaten.

## 1. Was die Komponente ist

Drei Dateien, ohne Bibliothek und ohne Netzzugriff:

| Datei | Aufgabe |
|---|---|
| `rsr_szene.py` | baut aus dem Protokoll eines Laufs (`rsr_algorithm.lauf`) eine Szene als JSON-Struktur und bettet sie in die Seite ein (`seite`). Rechnet nichts Neues. |
| `rsr_draufsicht.html` | selbstgenügende Seite (HTML, CSS, zwei Skripte): Block `daten` (die Szenen), Block `kern` (Auswertung und Zeichnen, ohne DOM benutzbar, für Tests), Block `ui` (Regler, Tasten, Zeitschleife). |
| `tests/draufsicht_pruefen.js` | prüft die Seite mit Node ohne Browser (Auswertung gegen eine unabhängige Zählung, Zeichnen gegen einen Ersatz-Zeichenkontext, Bedienung gegen ein nachgebautes `document`/`window`). |

Die App ruft nur `rsr_szene.szene_live(...)` und `rsr_szene.seite(...)` und zeigt das Ergebnis mit `st.iframe(html, height="content")` (Streamlit 1.64 oder neuer; die Seite meldet ihre Höhe selbst mit der Nachricht `streamlit:iframe:setSize`). Hell und Dunkel: `seite(felder, dunkel)` mit `rsr_layout.dunkles_design()`.

## 2. Funktionen von `rsr_szene.py`

| Funktion | Zweck |
|---|---|
| `szene(par, res, von, dauer, kopf=None)` | Szene für den Ausschnitt `[von, von + dauer)` aus `par` (L, C, k, g, q, cpos, spos) und dem Ergebnis `res` des Laufs. `kopf` ergänzt Angaben zur Anzeige. Wirft `ValueError`, wenn das Protokoll sich widerspricht (Entnahme passt nicht zu Eingabe, Abstand und Verpassern) oder Stelle und Rutsche am selben Ort liegen. |
| `szene_live(L, q, s, r, art, rho, seed, von, dauer)` | rechnet den Lauf bis zum Ende des Ausschnitts (Eingaben wie `rsr_live.lauf_offen`, Messfenster ab `von`) und ruft `szene`. |
| `raeumbeginne(res, rutschen)` | Beginn der Räumung je Paket (aus Entnahme und Verladung des Vorgängers). |
| `seite(felder, dunkel)` | HTML mit eingebetteten Szenen; `felder` ist eine Liste von `(Titel, Szene)`, ein oder zwei Felder. |
| `szene_text(sz)`, `szene_hash(sz)` | kanonische Textform (Schlüssel sortiert, ohne Leerzeichen) und ihr SHA-256. |
| Konstanten `SZENE_AB`, `SZENE_DAUER` | Ausschnitt der App: 300 Ticks ab Beginn des Messfensters. |

Alles ist ganzzahlig (kein `**`, kein pow, exp, log, kein math): dieselbe Szene auf jeder Plattform. Ein Test prüft das am Syntaxbaum.

## 3. Format der Szene (`format` = 1)

Alle Ticks sind Ticks des Laufs, nicht auf den Beginn des Ausschnitts bezogen. Gezeigt werden die Stände **am Ende** der Ticks `von − 1` (Anfangsstand, alle Zähler 0) bis `bis − 1`. `null` heißt: nie oder erst ab `bis` (Ereignisse ab `bis` stehen nicht in der Szene, damit sie nicht von der Länge des Laufs abhängt).

| Feld | Inhalt |
|---|---|
| `format` | Versionsnummer des Formats |
| `kopf` | `L`, `C` (Rutschen), `k` (Stellen), `g`, `q` (Kapazität; `unbegrenzt` = wahr bei q ab 1 000 000), dazu die Angaben, die der Aufrufer mitgibt (hier `r`, `art`, `s`, `rho`, `seed`); nur zur Anzeige |
| `von`, `bis` | Ausschnitt `[von, bis)` |
| `ring` | `L`, `cpos` (Ort jeder Rutsche), `spos` (Ort jeder Eingabestelle) |
| `pakete` | Liste der Pakete des Ausschnitts (jedes genau einmal, nach Nummer): alle, die vor `bis` ankommen und nicht schon vor `von` verladen sind |
| `fuell` | `fuell[c][j]` = Pakete in Rutsche `c` (einschließlich des Pakets in Räumung) am Ende des Ticks `von − 1 + j`, `j = 0 … dauer` |
| `raeumer` | je Rutsche die Räumungen als `[Beginn, Verladung, Paketnummer]`, nach Beginn; Verladung `null`, wenn sie nach dem Ausschnitt endet |
| `summe` | Zähler am Ende des Ausschnitts (nur Ereignisse in `[von, bis)`): `aufgegeben`, `abgenommen`, `verpasser`, `verladen`, `rutschen_ticks_voll` (Summe über alle Rutschen und Ticks, in denen die Rutsche voll ist) |
| `ende` | Stand am Ende des Ausschnitts: `schlange`, `ring`, `rutschen` (Füllstand je Rutsche); gleich den Zählern des Laufs, wenn `bis` das Laufende ist |

Ein Paket (`pakete[i]`):

| Feld | Bedeutung | Herkunft |
|---|---|---|
| `nr` | Nummer im Lauf | Protokoll |
| `ziel` | Zielrutsche (0 …) | Protokoll (`chute_of`) |
| `an` | Ankunft in der Warteschlange | Protokoll (`arr`; im gesättigten Lauf gleich `ein`) |
| `ein` | Eingabe auf den Ring, sonst `null` | `ind` |
| `stelle` | Eingabestelle | `stat` |
| `platz` | Platz (Tray) auf dem Ring: `(spos[stelle] − ein) mod L`. Im Tick t steht das Paket am Ort `(platz + t) mod L` | abgeleitet |
| `ab` | Abnahme in die Rutsche, sonst `null` | `disc` |
| `rb` | Beginn der Räumung: Maximum aus `ab` und der Verladung des Vorgängers in der FIFO-Liste der Rutsche | abgeleitet |
| `ve` | Verladung (Ende der Räumung) | `loaded` |
| `vp` | Ticks jeder Vorbeifahrt an der vollen Rutsche (Verpasser): `ein + Abstand + k · L`; `ab = ein + Abstand + L · Zahl der Verpasser` | abgeleitet aus `miss` |

Reihenfolge der Ereignisse je Paket: `an ≤ ein < vp[0] < … < ab ≤ rb < ve`. Die Ticks stimmen mit den Schritten von `KERN.md` Abschnitt 3 überein: eine Räumung endet in Schritt 1 des Ticks, eine Entnahme geschieht in Schritt 3, eine Eingabe in Schritt 4; der Stand eines Ticks ist der nach Schritt 6.

## 4. Was die Seite zeichnet (und aus welchem Feld)

* Ring mit den Plätzen (drehen mit der Zeit, Platz 0 markiert), Pakete auf dem Ring bei `(platz + t) mod L`, eingefärbt nach `ziel`, mit der Nummer der Zielrutsche im Paket (ab einer Mindestgröße), rotem Rand und Zahl bei `vp`-Einträgen bis jetzt.
* Rutschen außen bei `cpos`: ein Kästchen je Platz (`fuell`), volle Rutsche mit dickem Rand und Schraffur, Räumer als Kreis (leer = frei, gefüllt mit Fortschritt `(t − rb) / (ve − rb)` = arbeitet), Kreuz für drei Ticks nach einem Verpasser.
* Eingabestellen innen bei `spos`, Warteschlange in der Mitte (Pakete mit `an ≤ t` und `ein` später).
* Gleiten zwischen zwei Ticks (Paket von der Warteschlange auf den Ring, vom Ring in die Rutsche) ist nur Darstellung; mit reduzierter Bewegung (Systemeinstellung) entfällt es.
* Zähler (`aufgegeben`, `abgenommen`, `Verpasser`, `verladen`, `Rutschen-Ticks voll`) und Stand (volle Rutschen, Warteschlange, Pakete auf dem Ring); Bedienung mit Knöpfen, Schieber, Tempo, Hervorheben und Tastatur (Leertaste, Pfeile, Pos1, Ende, Plus, Minus).

## 5. Wiederverwendung in den Schwesterdemos

Die Dateien werden kopiert und umbenannt (Präfix der Demo statt `rsr_`); `rsr_szene.py` importiert nur `rsr_algorithm`, `rsr_constants` und `rsr_scenario` der eigenen Demo, die Seite importiert nichts.

**Unverändert übernehmbar:** das Szenenformat und `seite`; im Skript Auswertung (`auswerten`), Zeitschleife, Regler, Tastatur, reduzierte Bewegung, Meldung der Höhe an Streamlit, Legende, Kachel-Zähler; `tests/draufsicht_pruefen.js` und die Teile von `test_draufsicht.py`, die nur die Seite betreffen (selbstgenügend, einbettbar).

**Je Demo anzupassen:**

| Was | Wo | Hinweis |
|---|---|---|
| Farbe nach Ziel oder Rutsche | `FARBEN` und `farbe(ziel)` im Skript, Beschriftung `"R" + (c + 1)` | Die Palette hat zwölf Farben (eine je Rutsche). Wird nach etwas anderem eingefärbt (Zuordnungsregel, Frist, Paketklasse), muss `ziel` in der Szene dieses Merkmal ausdrücken, oder die Szene bekommt ein Feld `klasse` und `farbe(...)` liest es; Legende (`farben`-Liste) und Hervorheben-Auswahl folgen aus `kopf.C`. Die Nummer im Paket bleibt, damit Farbe nicht allein unterscheidet. |
| Hervorgehobene Rutsche | `S.hervor` (Auswahl „Hervorheben“) | andere Pakete und Rutschen werden abgedunkelt. Soll die Demo eine Rutsche von sich aus hervorheben (die heißeste, die Überlaufrutsche), setzt `ui` den Anfangswert aus einem Feld `kopf.hervor`. |
| Spitzenfenster statt Messfenster | `SZENE_AB`, `SZENE_DAUER` und der Lauf in `szene_live` | `szene(par, res, von, dauer)` nimmt jedes Fenster. Soll das Fenster am Spitzenbeginn liegen, bestimmt der Aufrufer `von` aus dem Protokoll (zum Beispiel erster Tick, an dem die Schlange eine Grenze überschreitet) und gibt es an `szene`; die Szene selbst ändert sich nicht. |
| Zähler | `KACHELN` im Skript, `summe` und `ende` in `szene` | Zähler anderer Demos (Fristverletzungen, Überlauf) kommen in `summe` und als Kachel dazu; der Test gegen die unabhängige Zählung (`zaehle` in `draufsicht_pruefen.js`) wird entsprechend erweitert. |
| Ereignisse anderer Läufe | `szene(...)` | Läufe mit Überlaufrutsche oder Rundenobergrenze brauchen weitere Felder je Paket (zum Beispiel `ueberlauf`) und eine Zeichenregel; der Rest bleibt. |
| Zwei Läufe nebeneinander | `seite([(Titel A, Szene A), (Titel B, Szene B)], dunkel)` | zwei Felder sind eingebaut, sie laufen mit einem Schieber (die kürzere Dauer gilt). |
| Ausschnitt und Nennung in der App | Text in `app.py`, Abschnitt „🗺️ Draufsicht“ | feste Sätze der Referenz: „Die Draufsicht rechnet nichts, sie spielt das Protokoll des Laufs ab; Zähler gelten nur für diesen Ausschnitt.“ Zahlen im Text kommen aus den Konstanten und den Reglern, nie fest im Satz. |

**Regeln, die die Tests der Referenz durchsetzen** (in der Kopie mitnehmen): jedes Paket des Ausschnitts genau einmal; Ort = `(platz + t) mod L` zu jedem Tick; Füllstand höchstens q und gleich der Zählung aus den Zeitstempeln; Verpasser nur bei voller Rutsche; Zähler der Szene gleich den Zählern des Laufs und dem Prüfer; Szene unabhängig von der Länge des Laufs; Hash einer Referenzszene gegen Plattformabweichungen; kein `**`, pow, exp, log im Szenenbau.

## 6. Stand der Prüfungen

Windows: alle Tests der Demo grün (Zahlen im Bericht der Sitzung). Linux (Docker, Python 3.12, 2026-12-08): Suite grün, darunter der Hash der Referenzszene; die Skriptprüfung mit Node wurde dort übersprungen (kein Node im Container). Nicht geprüft: echter Browser außer einer Sichtprüfung im Browser-Pane (Standardring, schmale Breite), Lesbarkeit der Palette für Farbblinde (die Nummer im Paket und die Beschriftung der Rutschen stehen zusätzlich da; eine Simulation der Farbwahrnehmung wurde nicht gerechnet).
