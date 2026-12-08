# Baustand drehkreuz-ringsorter-demo (P1a, Präfix `rsr_`, Port 11301, Claim `hub-p1`)

Stand 2026-12-08, Abschnitt S0 „Kern und Tests“. Alles lokal, nichts committet.

## Festgehalten vor jedem Messlauf
* `BAU_HYPOTHESEN.md`: SHA-256 (LF-Zeilenenden) **10b5a9f3dc7cb3a7654adef414c4222e200a8c1222490b30c0b3cdcd27239323**, geschrieben vor dem ersten Lauf und danach nicht geändert
  (ein Test, `tests/test_bau_hypothesen.py`, prüft den Hash).

## Stand nach S0 (2026-12-08)
Alles lokal, nichts committet, kein `gh`, keine Downloads. Claim `hub-p1` ist gesetzt und nicht freigegeben. Testbefehl `pytest drehkreuz-ringsorter-demo\tests -q -x` (Test-venv, `OMP_NUM_THREADS=1`):
**171 Tests grün in 72 s** (149 neue, 22 des Gerüsts: App, Layout, Footer, Presets, Laufzeit-Importe), selbst ausgeführt.

**Kern:** `rsr_takt.py` (Kopie von `ts_takt.py`, Prüfsumme in `tests/kern_pruefsummen.json`, Test überspringt sich, wenn die Quelle fehlt), `rsr_rng.py` (SplitMix64, Strom je Zufalls-Seed, Zweck, Nummer),
`rsr_scenario.py` (Orte, Zielgewichte, Regel G mit Zählgrenze 3, Eingaben), `rsr_algorithm.py` (Ring-Simulator auf `Takt` und `Plaetze`), `rsr_pruefer.py` (11 Prüfarten aus Zeitstempeln), `rsr_kette.py`
(exakte Kette: Brüche und numpy), `rsr_evaluation.py` (Kennzahlen, Verdikte als reine Funktionen), `rsr_constants.py` (Konstanten und Seed-Blöcke). `rsr_geruest.py` hält das alte Gerüst am Leben, damit
App und ihre Tests weiterlaufen; S3 entfernt es mit seinen Tests.
**Beschreibung und Abgleich:** `KERN.md` (ohne Code, Abschnitt 9: Abgleich), `kern_abgleich_konfigs.json` (220 Konfigurationen, Zufalls-Seeds 32000 bis 32219), `kern_abgleich_erwartet.json` (SHA-256 je Konfiguration,
Kennzahlen, zehn kurze Läufe mit vollen Zeitstempeln); `tests/test_kern_abgleich.py` rechnet sie nach. Eine zweite Umsetzung nach KERN.md gibt es noch nicht; ob die Beschreibung ausreicht, ist damit **nicht
unabhängig geprüft**.
**Werkzeuge:** `tools/kern_abgleich.py` (Kopien gegen Quellen, `--kopieren`), `tools/kern_abgleich_erzeugen.py`, `tools/rsr_kette_float.py` (scipy, Potenzverfahren ab 30 000 Zuständen),
`tools/eingangspruefung.py`; Messung gespeichert in `data/eingangspruefung.json`, geprüft von `tests/test_eingangspruefung.py`. `requirements.txt` hat `simpy>=4.1`, `requirements-dev.txt` hat `scipy>=1.11`.

## Erwartungen gegen Messung (BAU_HYPOTHESEN.md, Hash oben unverändert)
| Nr. | Ergebnis | Messwert |
|---|---|---|
| K1 | bestätigt | 300 Konfigurationen, 0 Abweichungen gegen `hub_sim` (offen, bis leer, gesättigt, voller Start) |
| K2 | bestätigt | 200 Konfigurationen mit q = ∞, 0 Abweichungen gegen die Lindley-Rekursion, über 50 000 Pakete, nie ein Verpasser |
| K3 | bestätigt | Negativkontrolle: 60 von 60 Konfigurationen mit q ≤ 2 und Last ≥ 0,8 weichen ab (Vormessung: 293 von 300) |
| K4 | bestätigt | 300 Läufe, Hash der Eingaben unabhängig von L, q, k, g |
| K5, K6 | bestätigt | 150 richtige Läufe ohne Fund, alle 11 Prüfarten finden ihre Verfälschung |
| K7 | bestätigt | 100 von 100 Läufen leeren sich vollständig |
| K8 | bestätigt, mit Einschränkung | das eingefrorene Skript läuft mit 47 Prüfungen; 35 Handwerte stehen als Tests gegen den Kern, **12 gehören zu P1b** (Rundenobergrenze R) und sind nicht gebaut |
| K9 | bestätigt | X = 6093/9334, 43 Zustände |
| K10 | bestätigt (enger als N3) | 13 Fälle mit je 200 Zufalls-Seeds: größte Abweichung 0,070 % (N3: 0,078 %), größtes \|z\| = 1,89, gepoolt +0,007 ± 0,011 % (z = 0,66), 13 von 13 mit \|z\| ≤ 2 |
| K11 | **verschoben** | 0,38 bis 0,42 s für 30 000 Ticks statt etwa 0,25 s; unter der Schwelle 2 s |
| K12, K13 | bestätigt | Räumzeit ohne Logarithmus geometrisch mit Mittel r; heißeste Rutsche bei s = 0,5: Anteil 0,1257, 66,3 % der Nennkapazität |
| Schranke „Ring voll“ | bestätigt | 70,2 / 89,4 / 98,4 % für q = 1 / 2 / 4 bei r = 24 |
| Rauchprobe Plateau | in der Größenordnung | q = 1 / 2 / 4 (3 Zufalls-Seeds, T = 12 000, ρ = 1,2): 64,9 / 80,4 / 87,4 % der Nennkapazität (Vormessung 65,0 / 80,2 / 86,6); die Messung selbst ist Aufgabe von S2 |
Kleinster gültiger Ring bei C = 12, k = 4: L = 16. Widerlegt wurde keine Erwartung.

## Entscheidungen und Abweichungen vom Plan
1. **Ankünfte:** je Tick eine Gleichverteilte und Inversion einer Poisson-Summentabelle statt Ankunftszeiten über `exact_log` (0,93 s je Lauf, jetzt 0,055 s). Die Verteilung der Ankunftsticks ist dieselbe wie bei abgerundeten Zeiten
   eines Poisson-Prozesses, die Zahlen im Einzelnen aber nicht dieselben wie in der Vormessung; verglichen wird statistisch.
2. **Räumzeit** aus einer Schwellentabelle (nur Multiplikationen) statt Versuchen bis `below(r) == 0`.
3. **Zufalls-Seeds:** der Block 12400 bis 12499 hat 100 Werte; die Eingangsprüfung braucht 2 600 verschiedene (130000 + 200·i + j), die 300-Konfigurationen-Tests und die Abgleichsdatei eigene (6000 +, 8000 +, 31000 +, 32000 +).
   Die Seeds der Tests liegen in 12450 bis 12499, wo ein Test nur eine Handvoll braucht.
4. **Eingangsprüfung:** 13 statt 21 Fälle (8 Fälle mit Überlauf sind P1b). Brüche nur bis rund 120 Zustände sinnvoll (L = 4, q = 1: 2 s; 215 Zustände: 13 s); darüber Gleitkomma (numpy bis 3 000, scipy dünn
   besetzt bis 92 359 Zustände). `spsolve` scheiterte bei L = 10 an der Auffüllung (kein Ergebnis in 115 s), daher das Potenzverfahren; Rest der Stationärgleichung höchstens 1e-12 in allen Fällen (geprüft im Werkzeug).
5. **Orakel-Test** (`tests/test_oracle_drehkreuz_ringsorter.py`) hat ein weites Band (1 %, \|z\| ≤ 4, gepoolt ≤ 3, je 10 Zufalls-Seeds zu 8 000 Ticks); das enge Band steht in der gespeicherten Eingangsprüfung.
   Eine Erlang-Gegenprobe als eigener Orakel-Test fehlt: die Formelseite (Verlust, Wiederholungs-Fixpunkt, Schranke) steckt in `tests/test_handbeispiel.py` und `tests/test_verdicts.py`.
6. Der Name „E4“: `verdikt_warten` und die Zähler (`zaehle=True`) sind gebaut. Meint „E4“ im Plan die Überlauf-/Rundenobergrenze-Seite, ist das P1b und fehlt.

## Offen
* S1 bis S3: App, Sweeps und Raster (S2), README-Zahlen, Presets, Entfernen von `rsr_geruest.py` und seinen Tests; README und App nennen noch keine Messzahl.
* Zweite Umsetzung nach KERN.md (Gegenleser) gegen `kern_abgleich_*.json`.
* P1b (Rundenobergrenze, Überlaufrutsche, die 12 Handwerte, die 8 Eingangsfälle mit Überlauf) nicht gebaut.
* Claim `hub-p1` freigeben erst am Ende des letzten Abschnitts; Erklärseite, Website-Einbindung und alle Freigaben (Commit, Push, Deploy) stehen aus.

## Vormessung gegen Bau (Abschnitt S2, 2026-12-08)
Vorgerechnet mit `tools/rsr_make_*.py` (Rahmen `rsr_make_lib.py`), Ergebnisse unter `data/*.json`, deterministisch ohne Zeitstempel (Zellen mit Ganzzahlen je Zufalls-Seed, Auswertung daraus). Jedes Werkzeug hat `--liste`, `--teil K/N`
(je Aufruf unter 8 Minuten), `--zusammen N`, `--auswerten` (Auswertung aus den gespeicherten Zellen neu) und `--check [--teil K/N] [--stichprobe M]` (Läufe neu rechnen, Ganzzahl für Ganzzahl gleich, Auswertung gleich). Gelaufen mit höchstens zwei
Python-Prozessen; Kern `rsr_*.py` **nicht geändert**. `BAU_HYPOTHESEN.md` unverändert (Hash oben; Test grün). Tests: **216 grün in 82 s** (171 aus S0, 45 neu in `tests/test_vorgerechnet.py`), selbst ausgeführt.
`--check` gelaufen: Warten vollständig (12 Zellen), Kurve, Ring, Hysterese, Räumer je 10 Zellen (Stichprobe), Nachprüfen Teil 4/13 (2 Zellen): überall 0 Abweichungen, Auswertung gleich. Ein vollständiges Neu-Rechnen geht nur teilweise
(Teilung steht im Kopf jedes Werkzeugs; Größenordnung der Rechenzeit auf einem Kern, geschätzt: Kurve 45 Minuten, Räumer 25, Nachprüfen 35, Ring 10, Hysterese 8).

| Datei | Experiment | Zellen / Läufe | Zufalls-Seeds |
|---|---|---|---|
| `kurve.json` | E1 (und Raster A für E2): 12 Einstellungen L × q, dazu L = 60 mit q = 3 und q = ∞, Zipf s = 0,5 (9 Einstellungen), 17 Lasten, bei ρ = 1,0 und 1,1 auch voller Start | 435 / 6 960 | 12400 bis 12415 (16) |
| `ring.json` | E2: Bestätigung der 12 Einstellungen (fünf Plateau-Lasten) und große Ringe L = 240, 480, 960 (q = 4, 17 Lasten) | 111 / 1 536 | Bestätigung 12428 bis 12439 (12), große Ringe 12400 bis 12415 |
| `hysterese.json` | E1: leerer gegen voller Start, L = 60 und 240, q = 1, 2, 4, 12 Lasten (0,5 bis 1,1 mit den Knien) | 144 / 1 440 | 12440 bis 12449 (10) |
| `raeumer.json` | E3: Teil a L = 60, zwei Räumzeitarten × 5 r × 3 q × 8 Lasten; Teil b Ringgröße bei r = 12 und 48 | 312 / 4 416 | Teil a 12400 bis 12415 (16), Teil b 12428 bis 12435 (8) |
| `warten.json` | E4 „Warum nicht 100 %?“ (Rutschen-Ticks), ρ = 1,3 | 12 / 144 | 12416 bis 12427 (12) |
| `nachpruefen.json` | E5: 13 Fälle, `eigene` je 200 Zufalls-Seeds (130000 + 200·i + j, wie die Eingangsprüfung, Bit für Bit gleich) und `gemeinsam` 40 Zufalls-Seeds in allen Fällen | 26 / 3 120 | 130000 bis 132599; 133000 bis 133039 (neuer Block, frei) |
Abweichung vom Plan, wie in S0: Zufalls-Seeds der Eingangsprüfung und des Abgleichs liegen außerhalb 12400 bis 12499; die Sweeps benutzen die Blöcke aus `BAU_HYPOTHESEN.md`, E5 `gemeinsam` den Block 133000. **Auslegung des Auftrags:** „E4“ meint hier die
Überlaufrutsche (P1b, nicht gebaut); die Wartemessung (im Plan Abschnitt 7 „E4“) ist gebaut, weil A6, A6b und A7 sie brauchen. Lasten: 0,50 bis 1,30 (Regler der App also nicht 0,3 bis 1,5, wie der Plan nennt). Eine Fehlersuche an der eigenen Auswertung: derselbe
Schlüssel (L, q, ρ) kam in `ring.json` und `raeumer.json` in zwei Zufalls-Seed-Blöcken vor und überschrieb sich; behoben (Index je Block, Prüfung auf doppelte Schlüssel), die Zellen waren davon nicht betroffen.

### Je Hypothese aus `BAU_HYPOTHESEN.md`
| Nr. | Urteil | Messwert (Standardfehler in Klammern, alles Prozent der Nennkapazität 12/r, wenn nicht anders genannt) |
|---|---|---|
| A1 Kein Kippen | **bestätigt** | K-a in 0 von 23 Einstellungen in `kurve` (12 + 2 + 9 Zipf), 0 von 30 in `raeumer`, 0 von 2 neuen großen Ringen; K-b in 0 von 23 und 0 von 2; K-c: voller gegen leerer Start 0 von 72 Zellen in `hysterese` (davon 48 mit ρ ≤ 0,9), größter Unterschied **0,65 %** (L = 240, q = 1, ρ = 0,9; Schwelle 1,5 %), in `kurve` bei ρ = 1,0 und 1,1 größter 0,35 %. 9 der 72 Zellen haben ≥ 2 SE. Kleinstes X(1,30)/Xmax 0,983 (Zipf, L = 120, q = 4) |
| A1b K-b knapp | **bestätigt, Wert verschoben nach unten** | größter f-Schritt q = 4: 0,072 / 0,078 / 0,084 / 0,086 für L = 30 / 60 / 120 / 240 (Vormessung 0,077 / 0,081 / 0,088 / 0,095), L = 480 / 960: 0,081 / 0,074 (0,087 / 0,073); alle unter 0,10. „Knapp“ ist damit weniger knapp als in der Vormessung |
| A2 Plateau L = 60, r = 24 geometrisch, s = 0 | **bestätigt** | q = 1 / 2 / 4: **65,0 (0,2) / 80,3 (0,2) / 86,7 (0,3)** (Bänder 63 bis 67 / 78 bis 82,5 / 84 bis 89); frische Zufalls-Seeds 12428 bis 12439: 65,0 (0,2) / 79,8 (0,3) / 86,0 (0,3). Zusatz q = 3: 84,9 (0,3); q = ∞: 100,3 (0,1) ohne Verpasser |
| A2b Plateau hängt an r und Art | **bestätigt, zwei Randwerte verschoben** | geometrisch L = 60: q = 1: 51,8 bis 74,8 (r = 12 bis 48), q = 4: 76,8 bis 89,3; absolut q = 4: 0,768 bis 0,223 Räumungen je Tick; steigend in 6 von 6 Reihen (24 von 24 Schritten). Konstant minus geometrisch (gepaart): q = 1 −0,8 bis **−2,6** (Vormessung −0,8 bis −2,5), q = 2 +6,5 bis +8,9, q = 4 **+4,5** bis +7,0 (Vormessung +5,2 bis +7,1): die Aussage „um 5 bis 9 Pp höher“ gilt für q = 4 bei r = 48 nicht mehr (+4,5), Vorzeichen alle richtig, Beträge im Band ± 3 Pp |
| A3 Plateau steigt mit L | **bestätigt** | q = 4: 81,7 / 86,7 / 90,4 / 92,5 (L = 30 bis 240), q = 2: 75,6 / 80,3 / 82,3 / 82,5 (streng steigend, letzter Schritt +0,25 ± 0,07); q = 1: 63,1 bis 65,3, Spannweite **2,2 Pp** (unter 5) |
| A3b „kein Puffer“, „kleiner Ring besser“ nicht eingetreten | **bestätigt (Erwartungen widerlegt wie vorhergesagt)** | P(120) − P(60) = +0,18 (0,07) / +1,96 (0,09) / +3,73 (0,11) Pp für q = 1 / 2 / 4; P(30) − P(60) bei q = 1: **−1,92** (0,06) Pp (Vormessung −1,72); q = 2 und 4: −4,74 und −4,95. Bestätigungsblock: +0,24 / +1,88 / +3,76 und −1,77 |
| A4 unter der Schranke „Ring voll“ | **bestätigt** | 27 von 27 (12 in `kurve`, 15 in `raeumer`), Abstand −4,3 bis −16,7 Pp; r = 24: 70,2 / 89,4 / 98,4 % Schranke, Abstand −5,1 / −9,1 / −11,8 (q = 1 / 2 / 4) |
| A5 Zipf s = 0,5, heißeste Rutsche | **bestätigt, aber höher als die Vormessung** | q = 2: 100,5 / 102,0 / 103,8 % der Kapazität der heißesten Rutsche (L = 30 / 60 / 120), q = 4: 102,3 / 103,1 / **105,9** (Vormessung q = 2: 99,0 / 100,2 / 101,7; q = 4: 100,3 / 100,9 / 103,2): **1,5 bis 2,7 Pp höher**, der Höchstwert liegt 0,1 unter der Bandgrenze 106; Auslastung der Rutsche 99,7 bis 101,4 %, belegt 0,983 bis 1,000 (Band ≥ 0,97). q = 1: 89,5 / 91,1 / 91,3 (Vormessung 88,1 bis 90,2), belegt nur 0,876 bis 0,892. Ursache der Überschreitung weiter offen, nicht untersucht; 100 % der heißesten Rutsche = 66,3 % der Nennkapazität (Anteil 0,1257) |
| A6 frei, aber Paket im Ring | **bestätigt** | ρ = 1,3, Rutschen-Ticks: L ≥ 120: **0,902 bis 1,000** (q = 4, L = 120: 0,902, q = 2: 0,967 / 1,000, q = 1: 0,993 / 1,000; Band ≥ 0,88, Vormessung ≥ 0,905); L = 30: q = 2: 0,432, q = 4: 0,379 (Band < 0,55); L = 60: 0,894 / 0,767 / 0,659 |
| A6b belegt = X · r / C | **bestätigt** | größte Abweichung **0,0042** (Grenze 0,02; Vormessung 0,0032) |
| A6c „Warten auf die Vorbeifahrt“ = Lesart | **nicht gemessen** (bleibt Lesart); Leerzeit q = 1, L = 240: 12,8 Ticks, q = 4, L = 240: 19,0 |
| A7 Ringbelegung bei Überlast | **bestätigt** | 0,855 bis 0,935 (12 Einstellungen; Band 0,83 bis 0,95; kleinster Wert **0,855 liegt 0,005 über der Schwelle 0,85**) |
| §4 N1-f q = 1 bei r = 48 | **bestätigt (knapp)** | P(240) − P(30) = +5,10 (0,41) Pp, Band 4,0 bis 6,5; r = 12: +0,16 / +1,92 / +5,55 (Vormessung +0,13 / +2,01 / +5,33); r = 48: q = 2: +11,22, q = 4: +12,26 |
| K10 Kette gegen Simulation (E5) | **bestätigt, enger als N3** | 13 Fälle, 200 eigene Zufalls-Seeds je Fall: größte Abweichung **0,070 %** (Band 0,3 %), größtes \|z\| 1,89, 13 von 13 mit \|z\| ≤ 2, 6 von 13 negativ, gepoolt +0,007 ± 0,011 % (z = 0,66); die Gruppe ist Bit für Bit die der Eingangsprüfung |
| K13 heißeste Rutsche | bestätigt (S0), in `kurve` erneut: Anteil 0,1257 |
Nicht neu gemessen (stehen in S0): K1 bis K9, K11, K12.

### Je Aussage des Plans (Fassung 2), soweit hier gemessen
| Aussage | Urteil | Messwert |
|---|---|---|
| Kernbotschaft „0 von 54 K-a, 0 von 24 K-b, 0 von 72 K-c“ | **bestätigt in der Richtung, Zahlen neu zu zählen** | Zählung anders (andere Raster): K-a 0 von 55 (23 + 30 + 2), K-b 0 von 25, K-c 0 von 72 (`hysterese`). In der README nur diese Zahlen mit Voraussetzung, nie „54, 24, 72“ |
| Rezirkulationsanteil f bei ρ = 1,30, ρ*_f | **bestätigt** | q = 1 / 2 / 4, L = 30 bis 240: 0,60 / 0,62 / 0,62 / 0,62; 0,47 / 0,50 / 0,52 / 0,52; 0,35 / 0,39 / 0,42 / 0,44 (gleich der Vormessung); ρ*_f bei q = 4: 0,65 / 0,65 / 0,70 / 0,70 |
| M1 gepaarte Differenzen P(240) − P(120) | **bestätigt** | +0,10 / +0,25 / +2,12 Pp (Vormessung +0,09 / +0,33 / +2,08) |
| E2-Verdikt „bis L = 960 weiter auf 93,4 %“ | **verschoben** | q = 4: L = 480: 93,2 (0,2), L = 960: **93,8** (0,1); P(960) − P(240) = +1,23 (0,16) Pp (Vormessung +1,18). Die Zahl 93,4 gilt nicht mehr, die Aussage „sättigt unter der Schranke 98,4“ schon |
| E2-Verdikt „r = 48, q = 4: von 84,3 auf 96,4“ | **verschoben** | 8 Zufalls-Seeds: 82,9 auf 95,1 (jeweils −1,3 bis −1,4 Pp gegen die Vormessung, SE etwa 0,5 bis 0,6); r = 12, q = 4: 73,6 auf 79,1 (Vormessung 73,9 auf 79,2) |
| E3-Verdikt „q = 1: 51,9 bis 74,7, q = 4: 77,0 bis 88,7“ | **verschoben (Rand)** | 51,8 bis 74,8 und 76,8 bis 89,3; absolut 0,768 → 0,223 (Vormessung 0,770 → 0,222) |
| N1-a Spannweite über r (geometrisch) | **bestätigt** | 22,9 / 18,6 / 12,5 Pp für q = 1 / 2 / 4 (Vormessung 22,9 / 18,2 / 11,6; Schwellen 15 / 10 / 8) |
| N1-d konstante Räumzeit q = 2 an der Schranke | **bestätigt** | konstant minus Schranke −3,9 bis −0,1 (Vormessung −3,9 bis +0,1); in 15 von 15 geometrischen Zellen darunter |
| N1-e kleinstes X(1,3)/Xmax | **bestätigt** | 0,9967 (Vormessung 0,996), K-a 0 von 30 |
| E4-Satz „0,90 bis 1,00 ab L = 120“ | **bestätigt** | 0,902 bis 1,000; der Wert 0,902 hängt an L = 120, q = 4 und liegt 0,002 über der Schwelle; die README darf „mindestens 0,90“ nur mit dieser Zeile sagen |
| E5-Falle „gemeinsame Zufalls-Seeds“ | **bestätigt, Vorzeichen gedreht** | 40 gemeinsame Zufalls-Seeds in allen 13 Fällen: alle 13 z-Werte **positiv** (+0,42 bis +1,55), gepoolt z = **+3,33** (+0,069 ± 0,021 %), obwohl jeder einzelne Fall \|z\| ≤ 1,6 hat; in der Vormessung waren alle Durchsatz-z negativ. Die Richtung hängt von den Zufalls-Seeds ab, die Aussage „viele Fälle mit gemeinsamen Zufalls-Seeds sind eine Ziehung“ gilt. Bei eigenen Zufalls-Seeds je Fall sind 6 von 13 negativ |
Widerlegt wurde keine Hypothese und keine Aussage; verschoben sind die Zahlen oben (A1b, A2b-Ränder, A5, Plan: 93,4, 84,3 bis 96,4, 51,9 / 88,7). Unveränderte Lücken: A6c, Ursache der Überschreitung von 100 % (A5), Hysterese und K-b für r ≠ 24 und
konstante Räumzeit (nur K-a für r ≠ 24 gemessen), Auslastung bei Zipf nur für L ≤ 120.

## Prüfen (Abschnitt S4, 2026-12-08)
**Linux (Docker, `python:3.12`, frische Installation, Stand der Pakete 2026-12-08: numpy 2.5.5, scipy 1.18.1, simpy 4.1.2, streamlit 1.68.0, pytest 9.2.0):** `tools/demo_linux_check.py` nach den Textänderungen unten: **276 bestanden, 5 übersprungen, 0 rot** (281 Tests); übersprungen sind die Kern-Kopie-Tests, weil die Quelldateien im Container fehlen (so vorgesehen). Keine Letztes-Bit-Falle getroffen (Zipf-Gewichte, Räumzeit ohne `log`, Poisson-Tabelle, Hashes bitgleich). Windows: 281 grün (OMP_NUM_THREADS=1).
**`--check` vollständig im Linux-Container** (je Aufruf `--teil K/N`, höchstens zwei Container zugleich, Läufe Ganzzahl für Ganzzahl gegen die unter Windows erzeugten `data/*.json`; die Auswertung wird aus den gespeicherten Zellen neu gebildet):
| Datei | Teile | Zellen neu gerechnet | Ergebnis |
|---|---|---|---|
| `kurve.json` | 12 | 435 von 435 | bitgleich, Auswertung gleich |
| `ring.json` | 6 | 111 von 111 | bitgleich, Auswertung gleich |
| `hysterese.json` | 6 | 144 von 144 | bitgleich, Auswertung gleich |
| `raeumer.json` | 8 | 312 von 312 | bitgleich, Auswertung gleich |
| `warten.json` | 1 | 12 von 12 | bitgleich (auch unter Windows) |
| `nachpruefen.json` | 13 | 26 von 26 | bitgleich, Auswertung gleich |
Damit gilt für alle sechs Dateien: 0 Abweichungen, Windows (Stichproben aus S2) und Linux (vollständig) liefern dieselben Ganzzahlen. Dauer je Teil 1 bis 3 Minuten.
**Werkzeuge:** `requirements_check.py --pip` 0 Fehler, `text_lint.py` 0 Funde, `readme_links.py` 0 Fehler (7 Links), `readme_test_counts.py` ok (281), `claims_drift.py` und `legal_check.py` betreffen die Website-Karten (Demo noch nicht eingebunden), nicht gelaufen. Orakel-Test vorhanden (`tests/test_oracle_drehkreuz_ringsorter.py`).
**Ergänzt:** `modul_frisch.py` und `tests/test_modul_frisch.py` (16 Tests, byteweise aus `drehkreuz-gesamt-demo` kopiert, dort gleich `kai-gesamt-demo`), zwei Aufrufe in `app.py` (DEMO-PLAYBOOK §3, Standard für neue Demos).

### Aussagenprüfung (README, App-Texte, `rsr_daten.py`; jede Zahl der README steht in `data/*.json`, einem Test oder `STRUKTUR`)
Klasse A (Zahl ohne Beleg, Zahl falsch): **keine gefunden**. Die Tabelle, Kernfragen, „Nicht bestätigt“, Abschaltprüfung und Prüfer der README sind wortgleich aus den Funktionen erzeugt (Test). Kein Treffer der Verbotswortliste (Test `test_keine_verbotenen_woerter_in_quelltexten_readme_und_app`), keine Neuheitsaussage, keine Zahlen aus `kai-gesamt-demo` oder V1.
Klasse B (behoben, Text an die Messung angepasst, nichts erfunden):
1. **A5, `rsr_daten.py` (A5-Zeile, „Nicht bestätigt“), README Tabelle A5:** „die heißeste Rutsche arbeitet mit 97 bis 106 % ihrer Kapazität“ war die Umrechnung Plateau × Anteil × 12, nicht ihre Auslastung. Aus `kurve.json`: eigene Auslastung (Räumungen × r) 99,7 bis 101,4 %; ihr Anteil an allen Räumungen 12,04 bis 12,47 % statt 12,57 % (gepoolt über Lasten 1,10 bis 1,30); die Umrechnung mal Anteil/m ergibt die eigene Auslastung (neuer Test). Die Überschreitung von 100 % ist damit **zum großen Teil Umrechnung**; warum der Anteil kleiner ist, bleibt ungeklärt (nicht untersucht, steht so in der README). Das Urteil „knapp bestätigt“ bleibt (Band war auf die umgerechnete Größe gesetzt). App-Zeile in E1 nennt jetzt beide Größen.
2. **A1 / Kern-Satz / Kernfrage „Kippt“ (README Z. 15, 41, 57; `rsr_daten.py`):** Reichweite fehlte: K-b nur r = 24 Ticks, geometrisch; K-c nur L = 60 und 240, q = 1, 2, 4, Lasten 0,5 bis 1,1, r = 24 Ticks, geometrisch (nicht 0,5 bis 1,3, nicht r = 12 bis 48). Ergänzt.
3. **Zweitumsetzung (README Z. 28, 78; `abschalt_text`):** „220 von 220“ ohne den ersten Durchlauf (207 von 220) und die 21 Lücken (`kern_zweit/LUECKEN.md`, nach Klarstellung der Zählregel von `in_ring` bei vollem Start). Ergänzt.
4. **Kern-Satz 3 (README Z. 17):** „Unter 100 % bleibt es, weil …“ war eine Ursachenaussage; jetzt „zeigt die Zählung“, Lesart ausdrücklich (A6c).
5. **App E1 (`app.py`):** Definition von K-a und K-c ohne „mindestens zwei Standardfehler“ (der Code verlangt es). Ergänzt; Hysterese-Zeile nennt ihren Messbereich.
6. **Bezug „Ziele“** (gleichverteilt oder Zipf) fehlte in Plateau-Sätzen: Kernfrage „Wo liegt das Plateau?“, README Kern-Satz 2, App E1/E2/E3 live (`voraus_z`).
7. **Kernfrage „Stimmt die Simulation …?“:** Voraussetzung (kleine Fälle, L = 3 bis 10, zwei Rutschen, eine gesättigte Stelle, q = 1 und 2, Räumzeit Mittel 2 oder 3) ergänzt.
8. **Namen unveröffentlichter Stücke/Linien:** „P1b“ und „späteres Stück“ (README, `rsr_daten.py`), „Linie Paket-Hub, Stück P1“ (`app.py` Kopf), „P1“ (`rsr_constants.py`), „P1b“ (`tests/test_handbeispiel.py`) entfernt; `test_claims.py` verbietet sie jetzt (statt sie zu verlangen).
9. **Verweise auf den unveröffentlichten Plan** („Plan-Verdikt“, „Zahlen des Plans“, „Planblock“, „Plan der Linie“): ersetzt durch „Erwartung vor dem Bau“ und so weiter; „Vormessung“ wird in der README einmal erklärt.
10. **Preset-Hilfen (`rsr_constants.py`):** „am höchsten“ ohne Bezug, „etwa 100 %“ bei Zipf (gemessen 102 bis 106 % umgerechnet) berichtigt.
Klasse C (offen, nicht geändert): `BAUSTAND.md`, `BAU_HYPOTHESEN.md`, `KERN.md` und Kommentare nennen interne Namen (`hub-p1`, P1b, Plan A1); vor einer Veröffentlichung des Repos entscheiden. S2 oben nennt „0 von 55“ K-a-Einstellungen, die README „0 von 52“ (gleiche Zellen, verschiedene Einstellungen gezählt: drei Einstellungen standen in zwei Dateien; README zählt richtig). Die Hysterese-Schwelle der Hypothese war „unter 1,5 %“ als Erwartung, das Kriterium K-c ist 5 %; die App nennt 5 %. Die Zahlenliste `STRUKTUR` in `tests/test_claims.py` ist großzügig (kleine Zahlen wie 2, 3, 5 sind pauschal erlaubt).
**Nicht geprüft (Auftrag S4 des Aufrufers):** Browser-Prüfung der App.

## Draufsicht mit Animation (Sitzung hub-anim, 2026-12-08)
Neu, lokal, nicht committet: `rsr_szene.py` (Szene aus dem Protokoll), `rsr_draufsicht.html` (Seite mit Skript), `ANIMATION.md` (Schnittstelle), `tests/test_szene.py`, `tests/test_draufsicht.py`, `tests/draufsicht_pruefen.js`; Abschnitt „🗺️ Draufsicht“ in `app.py` und `README.md`; `requirements.txt` verlangt Streamlit ab 1.64 (`st.iframe`). Der Kern (`rsr_algorithm.py`, `rsr_scenario.py`, `rsr_pruefer.py`, `rsr_takt.py`, `rsr_rng.py`) ist unverändert. Offen: Linux-Prüfung (Docker, Hash der Referenzszene in `tests/test_szene.py`), Prüfung im echten Browser außerhalb des Browser-Panes, Farbwahrnehmung der Palette.

### Linux, Prüfwerkzeuge und Aussagenprüfung der Draufsicht (Sitzung `hub-pruef`, 2026-12-08)
* **Linux (`demo_linux_check.py`, Docker, Python 3.12, frische Installation):** grün, 308 bestanden, 13 übersprungen (8 Skriptprüfungen der Draufsicht, weil der Container kein Node hat; 5 Kopiertests, weil der Quellordner im Container fehlt, wie in der CI). Der Hash der Referenzszene in `tests/test_szene.py` stimmt auch unter Linux. Ein Fehler wurde nicht gefunden, nichts am Code geändert.
* **Windows nach den Textänderungen:** 321 bestanden. `requirements_check.py --pip`, `text_lint.py --demos`, `readme_links.py` und `readme_test_counts.py check`: ohne Befund.
* Befunde der Textprüfung (nur neue Texte; A = falsche oder unbelegte Sachaussage, B = irreführend oder ohne Beleg, C = Schönheit): keine A-Befunde. B behoben: die Aussage „farbblind-taugliche Palette“ war nicht belegt (Farbwahrnehmung nicht simuliert) und steht nun als „Palette nach Okabe und Ito, ergänzt aus Tol, nicht auf Farbenblindheit geprüft; die Nummer steht zusätzlich im Paket, sobald es groß genug ist“ (README, Kommentar in der HTML-Seite). Docstring „rund 0,1 s“ in `app.py` durch „Bruchteil einer Sekunde“ ersetzt (Messung 0,07 s, aber nicht als Zahl belegt); `ANIMATION.md` Abschnitt 6 um das Linux-Ergebnis ergänzt. Geprüft ohne Befund: keine verbotenen Wörter der Projektregeln (Wortlisten der Sprachtests), „bewiesen/kippt“ in den neuen Texten, keine lokalen Pfade oder Benutzernamen in den neuen Dateien (nur die Standard-Fußzeile mit dem Namen des Portfolios), keine Aussage, die aus der Animation abgeleitet wird (die Texte sagen: ein einzelner Lauf, rechnet nichts). Barrierefreiheit (Lesen des Codes, kein Screenreader- oder Farbtest): Beschriftung zusätzlich zur Farbe (Nummer im Paket, Rand, Kreuz, Schraffur), Tastatur (Leertaste, Pfeile, Pos1, Ende, Plus, Minus; alle Bedienelemente erreichbar, sichtbarer Fokus), Reduce-Motion (kein Gleiten, Tempo 2), Hell und Dunkel mit eigener Palette, Absatz für Screenreader (Stand wird nicht laufend angesagt, `aria-live="off"`). 
* **Offen (B/C):** (1) Die Seite läuft nur in Node und im Browser-Pane geprüft, nicht im Dauerlauf mit Bildschirmausgabe, nicht auf Touch-Geräten. (2) Farbwahrnehmung der zwölf Farben nicht simuliert; bei zwölf Rutschen sind nicht alle Farben für Farbenblinde sicher zu trennen, die Nummer im Paket fehlt, solange das Paket zu klein ist (C). (3) Die Zeichenfläche ist per Tab fokussierbar (`tabindex=0`, `role="img"`), hat aber keine eigene Tastenbedienung; die Tasten gelten für die ganze Seite (C).
* Nicht getan: Commit, Push, Deploy.
