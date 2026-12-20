# Wann verliert ein Ringsorter Durchsatz? Plateau, Ringgröße, Räumzeit – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-drehkreuz-ringsorter-demo.streamlit.app/)**

Fall-Demo für die Website „Sebastian Hanisch – Operations Research und Machine Learning“ (`demos.html`).
Sie misst in einem **ausgedachten Modell** eines Ringsorters (keine Branchendaten, Parameter selbst gesetzt, nicht an eine reale Anlage angebunden), was bei Überlast passiert, wovon das Durchsatz-Plateau abhängt und warum es unter der Nennkapazität bleibt.
Alle Zahlen sind Ergebnisse dieses Modells bei den genannten Einstellungen; sie sagen nichts über reale Anlagen.

## Kernfrage

Wenn mehr Pakete kommen, als ein Ringsorter abfertigen kann: Fällt der Durchsatz ab (der Ring kippt), oder bleibt er auf einem Plateau, und wovon hängt dessen Höhe ab?

## Kern in drei Sätzen

Im Modell kippt der Ring bei Überlast nicht, er sättigt (Voraussetzung: diese Bauart mit festen Plätzen, 12 Rutschen, 4 Eingabestellen und Lasten von 0,5 bis 1,3; K-a in 0 von 52 Einstellungen, K-b in 0 von 25 Einstellungen (nur r = 24 Ticks, geometrisch), K-c in 0 von 72 Zellen (nur L = 60 und 240, Lasten 0,5 bis 1,1, r = 24 Ticks, geometrisch).
Bei gleichverteilten Zielen liegt das Plateau bei L = 60, r = 24 Ticks, geometrisch bei 65,0 / 80,3 / 86,7 % der Nennkapazität für q = 1 / 2 / 4, wächst mit L (q = 4: 81,7 % bei L = 30 und 92,5 % bei L = 240, jeweils r = 24 Ticks, geometrisch) und steigt in Prozent mit r, während der absolute Durchsatz fällt.
Dass es unter 100 % bleibt, zeigt die Zählung der Rutschen-Ticks: bei großem Ring (L ≥ 120) fallen 0,90 bis 1,00 der freien Rutschen-Ticks (Last 1,3, r = 24 Ticks, geometrisch) auf Rutschen, für die ein Paket im Ring kreist (warum es dort nicht ankommt, ist eine Lesart, kein Messwert); mehrere Zahlen weichen von der Vormessung ab und stehen unter „Nicht bestätigt“.

## Aufbau der App

* **Kopf:** Hinweis „ausgedachtes Modell, keine Branchendaten, Parameter selbst gesetzt, nicht an eine reale Anlage angebunden“, Annahmen (aufgeklappt), die Kernfragen mit gemessenen Verdikten.
* **🗺️ Draufsicht:** ein Lauf mit den Reglern der Seitenleiste als Animation, die das Protokoll abspielt (Abschnitt „Draufsicht“ unten).
* **Reiter E1 bis E5**, je mit gespeicherter Messung und einer Live-Rechnung (Spinner, gecacht, kleinere Fassung der Vorrechnung): E1 Kippt der Ring? (Kurve über die Last, Plateau, Schranke „Ring voll“, Einzellauf und Live-Plateau), E2 Ringgröße (Plateau über L für q = 1, 2, 4 bis L = 960), E3 Räumzeit (Plateau über r, geometrisch und konstant, in Prozent und absolut), E4 Warten (Anteile der Rutschen-Ticks: belegt, frei mit Paket im Ring, frei ohne), E5 kleiner Fall (Handtabelle, exakte Kette, 13 gespeicherte Fälle gegen die Simulation).
* **Bestätigung auf anderen Zufalls-Seeds**, **Abschaltprüfung und Prüfer**, **Nicht bestätigt**, **Bewusst nicht enthalten**, 📐 **Mathematische Formulierung**, Schnellstart-Presets und Permalink in der Seitenleiste.
* Eine Überlaufrutsche gibt es hier nicht (siehe „Bewusst nicht enthalten“); E4 ist in dieser Demo die Wartemessung.

## Draufsicht

Die Draufsicht spielt das Protokoll eines Laufs ab, den Lauf zu den Reglern der Seitenleiste. Der Ring dreht sich im Uhrzeigersinn um einen Platz je Tick; die 12 Rutschen liegen außen (ein Kästchen je Platz der Rutsche, dazu der Zustand ihres Räumers), die Eingabestellen und die Warteschlange innen. Pakete sind nach ihrer Zielrutsche eingefärbt (Palette nach Okabe und Ito, ergänzt aus Tol, nicht auf Farbenblindheit geprüft; die Nummer der Zielrutsche steht zusätzlich im Paket, sobald es groß genug ist); ein Paket, das an einer vollen Rutsche vorbeifährt (Verpasser), bekommt einen roten Rand mit der Zahl seiner Verpasser, die Rutsche zeigt kurz ein Kreuz, und eine volle Rutsche hat einen dicken roten Rand mit Schraffur. Bedienung: Abspielen und Pause, Einzelschritt in beide Richtungen, Neustart, Tempo, Tick-Schieber, Hervorheben einer Rutsche und Tastatur; reduzierte Bewegung wird respektiert, Hell und Dunkel folgen dem Streamlit-Design.

* **Die Draufsicht rechnet nichts**, sie spielt das Protokoll des Laufs ab. Die Szene (`rsr_szene.py`) liest nur die Zeitstempel je Paket und leitet daraus ab, was aus ihnen folgt: den Platz auf dem Ring (der Ort eines Pakets im Tick t ist (Platz + t) mod L), die Ticks der Verpasser, den Beginn jeder Räumung und den Füllstand jeder Rutsche am Ende jedes Ticks. Der Kern bleibt unverändert; `ANIMATION.md` beschreibt Format und Schnittstelle.
* **Ausschnitt:** 300 Ticks ab dem Beginn des Messfensters (Tick 6000), ein Zufalls-Seed (der erste des Rasters, 12400), die Last aus dem Regler. Zähler (aufgegeben, abgenommen, Verpasser, verladen, Rutschen-Ticks voll) gelten nur für diesen Ausschnitt; ein Ausschnitt ist eine Probe, kein Plateau.
* **Tests:** `tests/test_szene.py` prüft die Szene gegen den Lauf (jedes Paket genau einmal, Reihenfolge der Ereignisse, Ort jedes Pakets zu jedem Tick, Füllstand höchstens q und gleich der Zählung aus den Zeitstempeln, Zähler gleich den Zählern des Laufs und dem Prüfer, Hash der Referenzszene, Randfälle); `tests/test_draufsicht.py` prüft die Seite (selbstgenügend, einbettbar, das Skript mit Node gegen eine unabhängige Zählung, Bedienung und reduzierte Bewegung; ohne Node überspringt sich die Skriptprüfung) und die Einbindung in die App.

## Modell und Annahmen

Der vollständige Ablauf je Tick steht in `KERN.md`; eine zweite, nur nach dieser Beschreibung gebaute Umsetzung lieferte erst nach einer Klarstellung der Beschreibung (erster Durchlauf: 207 von 220 Konfigurationen) in 220 von 220 Konfigurationen dieselben Ergebnisse (`kern_zweit/VERGLEICH.md`, Lücken der Beschreibung in `kern_zweit/LUECKEN.md`).

* **Ring:** L Plätze (30, 60, 120 oder 240; Standard 60), ein Ringschritt je Tick; 12 Rutschen gleichmäßig am Ring; 4 Eingabestellen mit mindestens 4 Ticks zwischen zwei Eingaben derselben Stelle und gemeinsamer Warteschlange.
* **Ziele:** 36 Ziele, gleichverteilt oder nach Zipf mit s = 0,5; Regel G: höchstens 3 Ziele je Rutsche, Last gleichmäßig verteilt.
* **Rutschen:** Kapazität q (1, 2, 4; q = 3 und ∞ nur bei L = 60), ein Räumer je Rutsche, Räumzeit geometrisch verteilt oder konstant mit Mittel r = 12, 16, 24, 32 oder 48 Ticks; ist die Rutsche voll, fährt das Paket eine Runde weiter (Verpasser).
* **Zufluss:** Poisson-Ankünfte je Tick aus einer Summentabelle; Last ρ in Einheiten der Nennkapazität der heißesten Rutsche (ρ = λ · m · r); Lauflänge 30000 Ticks, davon 6000 Ticks Einschwingzeit.
* **Nennkapazität** 12/r Räumungen je Tick; **Plateau** = Mittel des Durchsatzes über die Lasten 1,10 bis 1,30 je Zufalls-Seed, dann Mittel und Standardfehler über die Zufalls-Seeds, in Prozent der Nennkapazität. Bei verschiedenen r ist das eine andere Bezugsgröße.
* **Schranke „Ring voll“:** Näherung mit unabhängigen Durchfahrten, nur für geometrische Räumzeit; sie liegt über dem gemessenen Plateau.
* **Zufalls-Seeds:** Raster (Hauptlauf) 12400 bis 12415, Warten 12416 bis 12427, Bestätigung 12428 bis 12439, Hysterese 12440 bis 12449, Tests 12450 bis 12499; Eingangsprüfung 130000 bis 132599, gemeinsame Zufalls-Seeds der Kette 133000 bis 133039.
* **Zählungen** zählen Einstellungen (L, q, Zipf-Schiefe s, r, Räumzeitart), Zellen oder Fälle, nie Läufe.

## Gemessene Kernfragen

* **Kippt der Ring bei Überlast?** Der Ring kippt nicht, er sättigt: Durchsatz fällt bei Überlast ab in 0 von 52 Einstellungen, Rezirkulationsanteil springt in 0 von 25, Hysterese (voller gegen leerer Start) in 0 von 72 Zellen. Das gilt für diese Bauart und dieses Raster. Gezählt werden verschiedene Einstellungen (L, q, Zipf-Schiefe s, r, Räumzeitart), nicht Läufe; K-b ist nur für r = 24 Ticks, geometrisch gemessen, K-c nur für L = 60 und 240, q = 1, 2, 4, Lasten 0,5 bis 1,1, r = 24 Ticks, geometrisch; von den 72 Zellen der Hysterese haben 9 einen Unterschied von mindestens zwei Standardfehlern, der größte ist 0,65 % (Schwelle 5 %).
* **Wo liegt das Plateau?** Bei Überlast bleibt der Durchsatz bei 65 / 80 / 87 % der Nennkapazität (L = 60, r = 24 Ticks, geometrisch, gleichverteilte Ziele; q = 1 / 2 / 4).
* **Hängt das Plateau an der Ringgröße (q = 4)?** Bei q = 4 liegt das Plateau bei L = 30 bei 81,7 % und bei L = 240 bei 92,5 % der Nennkapazität (r = 24 Ticks, geometrisch). Erwartung „der Ring ist kein Puffer“ nicht eingetreten: P(120) − P(60) = 3,73 Pp (der größere Ring wirkt hier als kleiner Puffer); Erwartung „ein kleiner Ring ist besser“ nicht eingetreten: P(30) − P(60) = -4,95 Pp.
* **Hängt das Plateau an der Ringgröße (q = 1)?** Bei q = 1 liegt das Plateau bei L = 30 bei 63,1 % und bei L = 240 bei 65,3 % der Nennkapazität (r = 24 Ticks, geometrisch). Der größere Ring wirkt bei q = 1 nicht als Puffer: P(120) − P(60) = 0,18 Pp; Erwartung „ein kleiner Ring ist besser“ nicht eingetreten: P(30) − P(60) = -1,92 Pp.
* **Hängt das Plateau an der Räumzeit?** Das Plateau liegt bei q = 4 (L = 60, geometrisch) bei r = 12 bei 76,8 % und bei r = 48 bei 89,3 % der Nennkapazität; der absolute Durchsatz geht von 0,768 auf 0,223 Räumungen je Tick. Das Plateau in Prozent steigt, der absolute Durchsatz fällt: die Bezugsgröße (Nennkapazität C/r) sinkt mit r, ein Vergleich in Prozent über verschiedene r verschweigt das.
* **Zähleinheit bei schiefen Zielen** 100 % der Kapazität der heißesten Rutsche (Anteil 12,57 % aller Pakete) sind 66,3 % der Nennkapazität; wer beide Zähleinheiten mischt, sieht bei schiefer Zielverteilung „mehr Plateau“.
* **Warum nicht 100 % der Nennkapazität?** Bei großem Ring (L ≥ 120) steht eine freie Rutsche fast immer, während ein Paket für sie im Ring kreist: 0,90 bis 1,00 der freien Rutschen-Ticks (Zähleinheit: Rutschen-Ticks, Last 1,3, r = 24 Ticks, geometrisch). Nicht so im kleinen Ring: L = 30, q = 1: 0,61, L = 30, q = 2: 0,43, L = 30, q = 4: 0,38, L = 60, q = 1: 0,89, L = 60, q = 2: 0,77, L = 60, q = 4: 0,66 (eine Deutung, nicht gemessen: dort fehlt zusätzlich der Vorrat). Dass die Pakete gerade vorbeigefahren sind, ist eine Lesart, kein Messwert.
* **Stimmt die Simulation mit der exakten Rechnung?** Simulation und exakte Kette stimmen im Durchsatz auf weniger als 0,3 % überein (13 Fälle, größte Abweichung 0,07 %, gepoolt 0,007 ± 0,011 %). Die Fälle sind klein: L = 3 bis 10, zwei Rutschen, eine gesättigte Stelle, q = 1 und 2, geometrische Räumzeit mit Mittel 2 oder 3 Ticks.

## Zahl und Test: alle Hypothesen

Die Bänder standen vor der Messung fest (`BAU_HYPOTHESEN.md`, SHA-256 in `BAUSTAND.md`). Die „Vormessung“ ist eine frühere Messung mit einem verwandten Rechenskript vor dem Bau; ihre Zahlen dienten nur als Erwartung, keine ist übernommen. Urteil „bestätigt“ (im Band), „knapp bestätigt“ (im Band, dicht an einer genannten Schwelle), „verschoben“ (außerhalb des Bandes, die Richtung gilt) oder „Lesart“ (nicht gemessen).
Jede Zahl der Tabelle steht in `data/*.json` (Vorrechnung mit `tools/rsr_make_*.py`); `tests/test_claims.py` prüft jede Zeile gegen diese Daten und die Verdikt-Funktionen der App. Widerlegt wurde keine Aussage.

| Nr | Aussage | Gemessen | Urteil |
|---|---|---|---|
| A1 | Kein Kippen: K-a (Durchsatz fällt bei Überlast), K-b (Rezirkulationsanteil springt), K-c (Hysterese) greifen nicht (K-a: L = 30 bis 960, q = 1 bis ∞, r = 12 bis 48, beide Räumzeitarten; K-b: r = 24 Ticks, geometrisch; K-c: L = 60 und 240, q = 1, 2, 4, Lasten 0,5 bis 1,1, r = 24 Ticks, geometrisch) | K-a in 0 von 52 Einstellungen, K-b in 0 von 25, K-c in 0 von 72 Zellen (größter Unterschied voller gegen leerer Start 0,65 %) | bestätigt |
| A1b | K-b ist knapp: der größte Sprung des Rezirkulationsanteils je 0,05 Last bleibt unter 0,10 (q = 4, L = 30 bis 960, r = 24 Ticks, geometrisch) | größter Sprung 0,086 (Vormessung 0,095); weniger knapp als dort | bestätigt |
| A2 | Plateau bei L = 60, r = 24 Ticks, geometrisch, gleichverteilte Ziele, in Prozent der Nennkapazität, q = 1 / 2 / 4 | 65,0 / 80,3 / 86,7 (Bänder 63 bis 67 / 78 bis 82,5 / 84 bis 89); andere Zufalls-Seeds: 65,0 / 79,8 / 86,0 | bestätigt |
| A2b | Das Plateau steigt mit r, die konstante Räumzeit liegt bei q = 2 und 4 um 5 bis 9 Pp höher, bei q = 1 niedriger (L = 60, r = 12 bis 48 Ticks, Plateau in Prozent der Nennkapazität) | geometrisch q = 1: 51,8 bis 74,8, q = 4: 76,8 bis 89,3, steigend in 6 von 6 Reihen; konstant minus geometrisch (Pp): q = 1 −2,6 bis −0,8 / q = 2 +6,5 bis +8,8 / q = 4 +4,5 bis +7,0; bei q = 4 liegt der kleinste Wert unter 5 | verschoben |
| A3 | Das Plateau steigt mit L bei q = 2 und q = 4, bei q = 1 hängt es kaum an L (Spannweite unter 5 Pp; L = 30 bis 240, r = 24 Ticks, geometrisch) | q = 4: 81,7 / 86,7 / 90,4 / 92,5; q = 2: 75,6 / 80,3 / 82,3 / 82,5; q = 1: Spannweite 2,2 Pp | bestätigt |
| A3b | „Der Ring ist kein Puffer“ tritt bei q = 2 und 4 nicht ein (bei q = 1 gilt es), „ein kleiner Ring ist besser“ tritt bei q = 1 nicht ein (r = 24 Ticks, geometrisch) | P(120) − P(60) = +0,18 / +1,96 / +3,73 Pp für q = 1 / 2 / 4 (L = 60, r = 24 Ticks, geometrisch); P(30) − P(60) bei q = 1: −1,92 Pp | bestätigt |
| A4 | Das Plateau liegt unter der Schranke „Ring voll“ (Näherung, nur geometrische Räumzeit; L = 30 bis 240, r = 12 bis 48 Ticks) | 24 von 24 Einstellungen, Abstand −16,7 bis −4,3 Pp | bestätigt |
| A5 | Zipf-Ziele s = 0,5, Regel G: das Plateau, umgerechnet auf die heißeste Rutsche (Plateau × Anteil ihrer Pakete × 12), liegt bei q = 2 und 4 rechnerisch bei 97 bis 106 % ihrer Kapazität, und sie ist zu mindestens 0,97 der Zeit belegt (L = 30 / 60 / 120, r = 24 Ticks, geometrisch) | q = 2: 100,5 / 102,0 / 103,8, q = 4: 102,3 / 103,1 / 105,9 % der Kapazität der heißesten Rutsche (rechnerisch zugeteilt, nicht gemessen); belegt 0,983 bis 1,000; 1,5 bis 2,7 Pp über der Vormessung, Höchstwert 105,9 gegen die Bandgrenze 106; gemessene eigene Auslastung der heißesten Rutsche (Räumungen × r) 99,7 bis 101,4 %, bei einem Anteil an allen Räumungen von 12,04 bis 12,47 % statt 12,57 %; warum, ist nicht untersucht | knapp bestätigt |
| A6 | Freie Rutsche, während ein Paket für sie im Ring ist, als Anteil der freien Rutschen-Ticks (Last 1,3, r = 24 Ticks, geometrisch): bei L ≥ 120 mindestens 0,88, bei L = 30 und q = 2, 4 unter 0,55 | L = 120 und 240: 0,902 bis 1,000 (der kleinste Wert liegt bei L = 120, q = 4, 0,002 über 0,90); L = 30: q = 2 0,432, q = 4 0,379 | knapp bestätigt |
| A6b | Belegte Rutschen-Ticks als Zeitanteil sind im Mittel über die Zufalls-Seeds gleich X · r/C (Last 1,3, r = 24 Ticks, geometrisch) | größte Abweichung des Mittels 0,0042 (Grenze 0,02) | bestätigt |
| A6c | „Warten auf die Vorbeifahrt“ als Erklärung des freien Anteils | nicht gemessen: die Zähler unterscheiden nicht zwischen „gerade vorbeigefahren“ und „kommt gleich“ | Lesart |
| A7 | Ringbelegung bei Überlast in Plätzen je Ringplatz (Last 1,3, r = 24 Ticks, geometrisch, 12 Einstellungen), Band 0,83 bis 0,95 | 0,855 bis 0,935; der kleinste Wert liegt 0,005 über der Schwelle 0,85 | knapp bestätigt |
| N1-f | Bei q = 1 hängt das Plateau bei r = 48 Ticks um 4,0 bis 6,5 Pp an L (L = 30 gegen 240, geometrisch, acht Zufalls-Seeds) | P(240) − P(30) = +5,10 ± 0,41 Pp; die Schwelle 5 wird erreicht, die Überschreitung ist innerhalb des Standardfehlers nicht abgesichert | knapp bestätigt |
| E2-L960 | Erwartung vor dem Bau: Plateau bei q = 4, L = 960 (r = 24 Ticks, geometrisch) sättigt bei 93,4 % | 93,8 (0,1); die Zahl 93,4 gilt nicht, die Aussage „sättigt unter der Schranke 98,4“ schon | verschoben |
| E2-r48 | Erwartung vor dem Bau: Plateau bei q = 4, r = 48 Ticks, geometrisch, von 84,3 bei L = 30 auf 96,4 bei L = 240 | acht Zufalls-Seeds: von 82,9 auf 95,1 (L = 30 und 240, q = 4, r = 48 Ticks, geometrisch) | verschoben |
| E3-Rand | Erwartung vor dem Bau: Plateau über r = 12 bis 48 (L = 60, geometrisch) bei q = 1 von 51,9 bis 74,7, bei q = 4 von 77,0 bis 88,7 | q = 1: 51,8 bis 74,8, q = 4: 76,8 bis 89,3 (L = 60, geometrisch) | verschoben |
| K10 | Die Simulation stimmt im Durchsatz mit der exakten Kette überein: relative Abweichung höchstens 0,3 % je Fall, Betrag von z höchstens 4 je Fall, gepoolt höchstens 2 (13 Fälle, L = 3 bis 10) | größte Abweichung 0,07 %, größter Betrag von z 1,89, gepoolt z = 0,66; 6 von 13 z-Werten negativ | bestätigt |
| E5-Falle | Gemeinsame Zufalls-Seeds: 13 Fälle mit denselben Zufalls-Seeds sind eine Ziehung; die Vormessung hatte alle z-Werte negativ | 13 von 13 z-Werte positiv, gepoolt z = +3,33 | verschoben |

## Abschaltprüfung und Prüfer

**Abschaltprüfung** (Baustein ausgeschaltet gleich Vorgänger): 300 zufällige Konfigurationen, Zeitstempel und Zähler bitgleich zur eingefrorenen Referenz, 0 Abweichungen; 200 Konfigurationen mit q = ∞ bitgleich zur Lindley-Rekursion des Vorgängers, 0 Abweichungen und nie ein Verpasser. Negativkontrolle: mit q = 1 oder 2 und Last ab 0,8 weichen 60 von 60 Konfigurationen vom Vorgänger ab. Stromtrennung: 300 Läufe, der Hash der Eingaben (Ankünfte, Ziele, Räumzeiten) ändert sich nicht mit L, q, k und g, 0 Abweichungen. Keine Verklemmung: 100 von 100 Läufen bis zur Leerung leeren sich vollständig. Eine zweite Umsetzung, nur aus `KERN.md` gebaut (21 Lücken der Beschreibung, `kern_zweit/LUECKEN.md`), war im ersten Durchlauf in 207 von 220 Konfigurationen identisch; nach einer Klarstellung der Zählregel von `in_ring` bei vollem Start in `KERN.md` ist sie in 220 von 220 Konfigurationen identisch. Handbeispiel: 35 Handwerte stehen als Tests gegen den Kern; die exakte Kette des Rings der Länge 3 liefert 6093/9334 mit 43 Zuständen.

**Prüfer:** ein Protokollprüfer, der nur die Zeitstempel je Paket, die Zähler und die Eingaben liest und den Simulator nicht benutzt, findet in 150 richtigen Läufen 0 Funde. Er kennt 11 Prüfarten (Zeit, Bilanz, Ort, Tray, Belegung, Verpasser, Räumzeit, Stelle, Reihenfolge, Arbeit, Little); für jede ist eine Verfälschung eingebaut, und er findet 11 von 11. Eingangsprüfung: 13 Fälle der exakten Kette mit je 200 eigenen Zufalls-Seeds, Band 0,3 % vorab festgelegt (siehe Kernfragen).

| Prüfart | angesehen in 150 Läufen | Zähleinheit |
|---|---|---|
| `ZEIT` | 90669 | Pakete mit Verladung |
| `BILANZ` | 104969 | Pakete |
| `ORT` | 171978 | Eingaben und Verpasser |
| `TRAY` | 96412 | eingegebene Pakete |
| `BELEGUNG` | 92209 | Pakete mit Entnahme |
| `VERPASSER` | 75566 | Verpasser |
| `RAEUMZEIT` | 92209 | Pakete mit Entnahme |
| `STELLE` | 96412 | eingegebene Pakete |
| `REIHENFOLGE` | 96412 | eingegebene Pakete |
| `ARBEIT` | 934000 | Stellen-Ticks |
| `LITTLE` | 50 | Läufe bis zur Leerung |

## Nicht bestätigt

Diese Erwartungen aus der Vormessung sind im Bau nicht eingetreten, liegen ohne Spielraum auf einer Schwelle oder bleiben offen. Sie stehen hier, weil sie die Aussagen oben begrenzen.

* **A5:** Bei Zipf-Zielen mit s = 0,5 (Regel G, L = 30 bis 120, r = 24 Ticks, geometrisch) liegt die heißeste Rutsche 1,5 bis 2,7 Pp über der Vormessung; der Höchstwert 105,9 % ihrer Kapazität liegt 0,1 unter der Bandgrenze 106. Die Umrechnung auf die heißeste Rutsche (Plateau × Anteil ihrer Pakete × 12) nimmt an, dass sie den Anteil 12,57 % aller Räumungen macht; gemessen sind 12,04 bis 12,47 %, und ihre eigene Auslastung (Räumungen × r) liegt bei 99,7 bis 101,4 %. Warum ihr Anteil kleiner ist, ist nicht geklärt und nicht untersucht; die Zahlen gelten nur für L ≤ 120 und q = 2, 4.
* **A2b:** Die Formel „konstant liegt um 5 bis 9 Pp höher“ gilt bei q = 4 nicht durchgehend: konstant minus geometrisch ist +4,5 bis +7,0 Pp (L = 60, r = 12 bis 48 Ticks), der kleinste Wert liegt bei r = 48. Das Vorzeichen stimmt in allen drei q.
* **Knapp:** A6: kleinster Anteil „frei, Paket im Ring“ bei L ≥ 120 (L = 120, q = 4, Last 1,3, r = 24 Ticks, geometrisch): 0,902 gegen die Schwelle 0,90 (Abstand 0,002); A7: kleinste Ringbelegung (Last 1,3, r = 24 Ticks, geometrisch): 0,855 gegen die Schwelle 0,85 (Abstand 0,005); A5: Höchstwert 105,9 gegen die Bandgrenze 106; N1-f: P(240) − P(30) bei q = 1, r = 48 Ticks ist +5,10 Pp gegen die Schwelle 5.
* **A6c:** „Warten auf die Vorbeifahrt“ ist eine Lesart. Die Zähler trennen nicht zwischen „das Paket ist gerade vorbeigefahren“ und „es kommt gleich“; gemessen ist nur der Anteil der freien Rutschen-Ticks mit einem Paket für diese Rutsche im Ring.
* **Verschoben:** Plateau bei q = 4, L = 960, r = 24 Ticks, geometrisch: 93,8 statt 93,4; Plateau bei q = 4, r = 48 Ticks, geometrisch, von 82,9 bei L = 30 auf 95,1 bei L = 240 statt 84,3 auf 96,4; Ränder über r bei L = 60: 51,8 bis 74,8 (q = 1) und 76,8 bis 89,3 (q = 4) statt 51,9 bis 74,7 und 77,0 bis 88,7. Die Zahlen dieser Erwartungen gelten nicht; die Richtungen gelten.
* **Gemeinsame Zufalls-Seeds:** 13 Fälle mit denselben 40 Zufalls-Seeds geben 13 von 13 positive z-Werte und gepoolt z = +3,33; weil alle Fälle dieselben Zufalls-Seeds teilen, ist das eine Ziehung und keine 13 unabhängigen Prüfungen. Das Vorzeichen ist gegenüber der Vormessung gedreht.
* **Lasten:** Vorgerechnet sind die Lasten 0,5 bis 1,3 (vor dem Bau vorgesehen: 0,3 bis 1,5). Der Regler der App geht nicht darüber hinaus; Lasten außerhalb sind nicht vorgerechnet und nicht gemessen.
* **Nicht gemessen:** Hysterese und K-b nur für r = 24 Ticks und geometrische Räumzeit (für andere r und konstante Räumzeit nur K-a); Zipf-Ziele nur bis L = 120, q = 4 und q = 2 (bei L = 240 nicht gerechnet); q = 3 und q = ∞ nur bei L = 60; bei r = 12 geben die vier Eingabestellen höchstens ein Paket je Tick auf, gleich der Nennkapazität, ob die Eingabe dort das Plateau mitbestimmt, ist nicht getrennt gemessen.
* **Zufalls-Seeds:** Die Zufalls-Seeds weichen vom vorab festgelegten Block 12400 bis 12499 ab: die Eingangsprüfung nutzt 130000 bis 132599, der Abgleich ab 31000, die gemeinsamen Zufalls-Seeds der exakten Kette 133000 bis 133039.
* **Grenzen des Kerns:** Ankünfte kommen je Tick aus einer Poisson-Tabelle, nicht aus Ankunftszeiten, daher sind die Zahlen nur statistisch mit der Vormessung vergleichbar. Die exakte Kette in Brüchen reicht bis etwa 120 Zustände; L = 10 (bis 92 359 Zustände) rechnet in Gleitkomma mit dem Potenzverfahren, der Rest der Stationärgleichung ist höchstens 1e-12. Ein Lauf mit 30 000 Ticks braucht auf dem Entwicklungsrechner länger als die erwarteten 0,25 s; getestet wird nur eine großzügige Obergrenze von 10 Sekunden.

Mit denselben 40 Zufalls-Seeds in allen 13 Fällen sind 13 von 13 z-Werten positiv, jeder einzelne mit |z| höchstens 1,55, gepoolt z = +3,33 (+0,069 ± 0,021 %). Das ist kein Beweis einer Abweichung: die 13 Fälle teilen die Zufalls-Seeds und sind eine Ziehung; mit eigenen Zufalls-Seeds je Fall sind 6 von 13 z-Werte negativ, gepoolt z = 0,66. Die Vormessung hatte alle z-Werte negativ: das Vorzeichen hängt an den Zufalls-Seeds.

## Bewusst nicht enthalten

* **Überlaufrutsche und Rundenobergrenze** (höchstens R Verpasser je Paket, danach eine Überlaufstelle) fehlen: sie brauchen ein eigenes Prüfgerüst und sind nicht gebaut; 12 der 47 Prüfungen des eingefrorenen Handbeispiels gehören dazu und sind hier nicht als Tests gebaut.
* **Keine Branchendaten, keine Zeiten in Minuten**, keine Aussage über reale Anlagen; „Ringsorter kippen nie“ wird nicht behauptet, nur für diese Bauart (feste Plätze, Rutsche als Tor, Rückkehr nach einer Runde, Schlange ohne Platzgrenze vor dem Ring) und dieses Raster.
* **Nicht modelliert:** mehr als 12 Rutschen oder 4 Stellen, ungleiche Rutschenabstände, Räumzeiten mit größerer Streuung als geometrisch, Lasten unter 0,5 und über 1,3.

## Quellenstufen

* Alle Zahlen des Modells: eigene Messung mit diesem Modell (Stufe: gemessen), Zählweise je Aussage genannt; kein Wert stammt aus Branchendaten.
* Die Schranke „Ring voll“ beruht auf dem Verlust einer Bedienstelle mit q Plätzen (Lehrbuchstoff, Stufe G, nicht belegt) und ist eine Näherung.
* Quellenfunde zu Ringsortern in der Planung vor dem Bau sind Behauptungen von Quellenberichten (Stufe K oder S, nichts am Original gelesen); aus ihnen stammt keine Zahl der Demo.

## Verifikation

* **Kern gegen Referenz und Vorgänger:** Ring-Simulator auf dem Kern-Takt gegen die eingefrorene Referenz, gegen den Vorgänger (q = ∞) und gegen eine zweite Umsetzung; Prüfsummen der kopierten Kernteile (`tests/test_kern_kopie.py`).
* **Prüfer:** unabhängiger Protokollprüfer aus Zeitstempeln, 0 Funde in 150 richtigen Läufen, 11 von 11 Verfälschungen gefunden.
* **Handbeispiel und exakte Kette:** 35 Handwerte als Tests, Kette in Brüchen (6093/9334, 43 Zustände) gegen die eingefrorene Handrechnung und gegen die Gleitkomma-Kette.
* **Eingangsprüfung:** 13 Fälle der exakten Kette gegen die Simulation mit je 200 eigenen Zufalls-Seeds (`tools/eingangspruefung.py`, `data/eingangspruefung.json`).
* **Aussagen:** `tests/test_claims.py` prüft jede Zahl dieser README gegen `data/*.json`, die Verdikt-Funktionen und die Testkonstanten; `tests/test_verdicts.py` prüft jede Schwelle an ihrer Grenze und verbotene Wörter.
* **Vorrechnung:** jedes Werkzeug unter `tools/` hat `--check` (Läufe neu rechnen, Ganzzahl für Ganzzahl gleich); `tests/test_vorgerechnet.py` prüft Struktur und Zufalls-Seeds der Dateien.
* **Presets und Oberfläche:** Presets vollständig und gültig, AppTest-Rauchtest (jeder Button, jeder Regler an beiden Rändern), aktives Preset hervorgehoben, Footer.
* **Draufsicht:** Szene gegen das Protokoll des Laufs (`tests/test_szene.py`), Seite und Skript (`tests/test_draufsicht.py`, `tests/draufsicht_pruefen.js`), Einbindung in die App.
* **Orakel:** `tests/test_oracle_drehkreuz_ringsorter.py` (unabhängige Kette gegen die Simulation).

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App: Kernfragen, Draufsicht, Reiter E1 bis E5, Bestätigung, Prüfung, Nicht bestätigt |
| `rsr_algorithm.py`, `rsr_takt.py`, `rsr_rng.py` | Kern: Ring-Simulator auf dem Kern-Takt, Takt, Zufallsströme (SplitMix64) |
| `rsr_scenario.py` | Ring, Zuordnung, Zipf-Gewichte, Eingaben eines Laufs |
| `rsr_szene.py`, `rsr_draufsicht.html` | Draufsicht: Szene (JSON) aus dem Protokoll eines Laufs; selbstgenügende Seite mit Skript, die sie abspielt |
| `rsr_pruefer.py`, `rsr_kette.py` | Prüfer aus Zeitstempeln, exakte Markow-Kette |
| `rsr_evaluation.py` | Kennzahlen, Verdikte und Urteile als reine Funktionen |
| `rsr_daten.py`, `rsr_live.py` | gespeicherte Messungen für App und Tests; Live-Rechnungen |
| `rsr_constants.py`, `rsr_presets.py`, `rsr_layout.py`, `rsr_visualization.py` | Konstanten und Regler, Permalink und Presets, fester Kopf, Plotly-Abbildungen |
| `KERN.md`, `kern_abgleich_*.json` | Beschreibung des Kerns, Abgleichszeilen |
| `ANIMATION.md` | Schnittstelle der Draufsicht: Format der Szene, Funktionen, was je Demo anzupassen ist |
| `kern_zweit/` | Lücken und Vergleich der blinden Zweitumsetzung |
| `BAU_HYPOTHESEN.md`, `BAUSTAND.md` | Hypothesen mit Bändern (vor der Messung festgeschrieben), Stand des Baus |
| `data/` | vorgerechnete Messungen |
| `tools/` | Messläufe (`rsr_make_*.py`), Eingangsprüfung, Abgleich |
| `requirements.txt`, `requirements-dev.txt` | Laufzeit-Bibliotheken; Laufzeit plus pytest |
| `modul_frisch.py` | lädt geänderte Hilfsmodule nach einem Update neu (nur Standardbibliothek) |
| `tests/` | 321 Tests: Kern, Prüfer, Handbeispiel, Kette, Eingangsprüfung, Vorrechnung, Orakel, Claims, Presets, Layout, Oberfläche, Szene und Draufsicht, Neuladen der Hilfsmodule |

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Die Skriptprüfung der Draufsicht braucht Node und überspringt sich ohne.

Gebaut mit Streamlit, Plotly, NumPy und SimPy.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
