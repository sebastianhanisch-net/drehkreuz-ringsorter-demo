# Bau-Hypothesen drehkreuz-ringsorter-demo (P1a): Erwartungen vor dem ersten Messlauf des Baus

Stand 2026-12-08, geschrieben in Abschnitt S0 **vor** jedem Messlauf und jedem Test mit Ergebnis. Danach unverändert; der SHA-256 dieser Datei steht in `BAUSTAND.md`
(Windows- und Linux-Zeilenenden werden vor dem Hash zu LF vereinheitlicht). Es gibt hier **keine** Zahl aus eigener Messung der Demo: jede Zahl ist eine **Erwartung** aus
dem Plan (`lagersimulation-planung\plaene\PLAN-P1-ringsorter.md`, Fassung 2, kurz „Plan“), den Vormessungen (`plaene\messungen\out_p1_*.txt`, kurz „M“ und „N“,
sowie `vormessung\v2\`) oder einer Formelrechnung, jeweils mit Fundstelle. Alles gilt für das ausgedachte Hub-Modell (keine Branchendaten). **Die Vormessungen liefen mit
numpy-Zufallszahlen; der Bau nutzt SplitMix64.** Alle Plateau- und Wartezahlen sind deshalb neu zu messen; ein Abstand zur Erwartung wird als *bestätigt*, *verschoben*
oder *widerlegt* berichtet (Regel unten), nie still übernommen.

**Regel für das Urteil.** *Bestätigt*: der neue Wert liegt in dem Band, das bei der Erwartung steht. *Verschoben*: außerhalb des Bandes, aber dieselbe Aussage (Richtung,
Rangfolge, Ja/Nein) gilt. *Widerlegt*: die Aussage selbst (Richtung, Rangfolge, Schwelle) gilt nicht. Bänder sind **vorab** gesetzt (Zeile „Band“); sie sind
größer als die Standardfehler der Vormessung, weil sich Zufallsgenerator, Räumzeit-Erzeugung und Zufalls-Seeds ändern.

**Zufalls-Seeds des Baus (alle frei von den Vormessungen und von anderen Demos der Linie).** 12400 bis 12415 Raster (E1 bis E3), 12416 bis 12427 Warten (E4), 12428 bis 12439
Bestätigung auf frischen Zufalls-Seeds, 12440 bis 12449 Hysterese (leerer gegen voller Start), 12450 bis 12499 Tests und Stichproben von S0. Die Eingangsprüfung (Abschnitt 5)
braucht 4 200 verschiedene Zufalls-Seeds (21 Fälle zu je 200, kein Zufalls-Seed in zwei Fällen) und liegt deshalb **außerhalb** dieses Blocks bei 130000 + 200·i + j
(i = Fall 0 bis 20, j = 0 bis 199); das ist eine Abweichung von Plan Z3, in `BAUSTAND.md` festgehalten. Die Konfigurationen für den Abgleich mit einer zweiten
Umsetzung (`kern_abgleich_konfigs.json`) benutzen Zufalls-Seeds ab 31000.

## 1. Kern und Technik (S0 prüft diese Punkte selbst)

| Nr. | Erwartung | Fundstelle | Band / Schwelle |
|---|---|---|---|
| K1 | Der Kern auf `Takt` und `Plaetze` ist bitgleich zur eingefrorenen Referenz (`hub_sim.lauf`): Zeitstempel je Paket, Zähler, Durchsatz | Plan Abschnitt 8 und Z4; V2 K2: 40 Konfigurationen, 0 Abweichungen | in **mindestens 300** Konfigurationen **0** Abweichungen |
| K2 | q = ∞ ist bitgleich zum Vorgänger (Lindley-Rekursion, `v0_vorgaenger.py`) | Plan Abschnitt 8, M5-c: 200 Konfigurationen, 0 Abweichungen | **200** Konfigurationen, **0** Abweichungen |
| K3 | Negativkontrolle: mit endlichem q (1 oder 2) weicht der Kern vom Vorgänger in fast allen Konfigurationen ab | M5-b (dort R = 1: 293 von 300) als Vergleichswert für den Aufbau | mindestens **90 %** der Konfigurationen mit q ≤ 2 und ρ ≥ 0,8 |
| K4 | Stromtrennung: Hash der Eingaben (Ankünfte, Ziele, Räumzeiten) ist unabhängig von L, q, k, g und der Rutschenzahl | Plan Abschnitt 8, M5-d: 300 Läufe, 0 Abweichungen | **300** Läufe, **0** Abweichungen |
| K5 | Der unabhängige Prüfer aus Zeitstempeln findet in unveränderten Läufen nichts | M5-e: 150 Läufe, 0 Funde | **150** Läufe, **0** Funde |
| K6 | Der Prüfer findet jede der eingebauten Verfälschungen (je Prüfart mindestens eine) | M5-e: Probe 8 von 8 | je Prüfart **alle** Verfälschungen gefunden |
| K7 | Keine Verklemmung: Läufe bis zur Leerung leeren sich | M5-f: 100 von 100; V2 K4: 300 von 300 | **100 von 100** |
| K8 | Handbeispiel Teil A (q = 1 und q = 2), Teil B (Brüche), Teil C (X = 6093/9334): die Handwerte stehen als Tests | `plaene\handbeispiele_P1.py`: 47 Prüfungen | alle Handwerte exakt (ganze Zahlen, Brüche) |
| K9 | Die exakte Kette in Brüchen für L = 3 liefert genau 6093/9334 mit 43 Zuständen | Plan Abschnitt 5 Teil C | Gleichheit der Brüche |
| K10 | Die Simulation (Kern, eigener Zufallsgenerator) stimmt im Durchsatz mit der exakten Kette überein (Eingangsprüfung) | Plan Abschnitt 8 „Eingangsprüfung“; N3: größte relative Abweichung 0,078 %, 19 von 21 mit \|z\| ≤ 2 | **Band 0,3 %** relative Abweichung je Fall, \|z\| ≤ 4 je Fall; gepoolt \|z\| ≤ 2; **kein** Test auf „Anteil \|z\| ≤ 2“ |
| K11 | Zeit: ein offener Lauf mit T = 30 000 Ticks braucht auf dem Takt-Kern etwa 0,25 s (die frühere Umsetzung ohne `Takt` etwa 0,05 s) | Plan Abschnitt 8, Gegenleser P1-9 (nur Dauer, kein Befund) | unter **2 s** auf dem Entwicklungsrechner; Messwert wird berichtet |
| K12 | Die Räumzeit ohne Logarithmus (Schwellentabelle aus wiederholter Multiplikation) ist geometrisch mit Mittel r | eigener Entwurf nach Plan Abschnitt 8 (Alternativen dort: Versuche bis `below(r) == 0`, `exact_log`) | Mittel in r ± 4 SE, Anteil \> k gleich (1 − 1/r)^k in ± 4 SE für k = r, 2r (je 2 · 10^5 Ziehungen) |
| K13 | Heißeste Rutsche bei Zipf s = 0,5 und Regel G (Zählgrenze 3): größter Anteil 0,1257; 100 % dieser Rutsche sind 66,3 % der Nennkapazität | Plan Abschnitt 2.2 Raster B, A5 | Anteil auf 4 Stellen; 66,3 % auf eine Stelle |

## 2. Plateau und Kippen (S2 misst; in S0 nur eine Rauchprobe der Größenordnung)

| Nr. | Erwartung | Fundstelle | Band / Schwelle |
|---|---|---|---|
| A1 | Kein Kippen: K-a (Durchsatz fällt ab), K-b (f-Sprung ≥ 0,10 je 0,05 in ρ), K-c (Hysterese ≥ 5 % und ≥ 2 SE) greifen in **keiner** Einstellung; die Hysterese ist unterhalb der Grenze ebenfalls 0 | Plan A1: K-a 0 von 54, K-b 0 von 24, K-c 0 von 72 Zellen, größter Unterschied 0,43 % | 0 Treffer; größter Unterschied voll gegen leer unter 1,5 % |
| A1b | K-b ist **knapp**: größter f-Schritt bei q = 4 liegt dicht unter 0,10 (0,093 bei L = 240; 0,095 bei L = 240 in M1) | Plan 2.2 M1 und 2.3 N2 | Wert unter 0,10; ein Wert darüber ist *verschoben* (Schwelle knapp), nicht automatisch *widerlegt* |
| A2 | Plateau bei L = 60, r = 24 Ticks, geometrische Räumzeit, gleichverteilte Ziele, % der Nennkapazität 12/r: q = 1: 65,0; q = 2: 80,2; q = 4: 86,6 | Plan A2, M1 (SE 0,2 bis 0,4; Bestätigung 64,5 / 79,7 / 85,9) | Band q = 1: 63,0 bis 67,0; q = 2: 78,0 bis 82,5; q = 4: 84,0 bis 89,0 |
| A2b | Das Plateau steigt mit r (geometrisch, L = 60, q = 4: 77,0 bis 88,7 % für r = 12 bis 48; q = 1: 51,9 bis 74,7 %); der absolute Durchsatz fällt (q = 4: 0,770 bis 0,222 Räumungen je Tick); konstante Räumzeit liegt bei q = 2 und 4 um 5 bis 9 Pp höher, bei q = 1 um 0,8 bis 2,5 Pp niedriger | Plan 2.3 N1, A2b | Richtung in allen 6 Reihen (steigend) und in allen drei q (Vorzeichen); Beträge in ± 3 Pp |
| A3 | Plateau q = 4 steigt mit L: 81,7 / 86,6 / 90,4 / 92,5 % (L = 30 / 60 / 120 / 240); q = 1 hängt bei r = 24 kaum an L (63,3 bis 65,4) | Plan A3, M1 | Reihenfolge streng steigend für q = 2 und q = 4; q = 1: Spannweite unter 5 Pp |
| A3b | „Ring ist kein Puffer“ und „kleiner Ring ist besser“ treten **nicht** ein: P(120) − P(60) > 1 Pp bei q = 2 und 4; P(30) − P(60) < 0 bei q = 1 | Plan 2.2 M1-b, M1-c (nicht erfüllt, d. h. Erwartung widerlegt) | die beiden Vorzeichen wie in der Vormessung |
| A4 | Das Plateau liegt unter der Schranke „Ring voll“ (r = 24: 70,2 / 89,4 / 98,4 %; gerechnet aus ρ_P) | Plan A4: 27 von 27 | alle Einstellungen unter der Schranke |
| A5 | Zipf s = 0,5: die heißeste Rutsche arbeitet bei q ≥ 2 mit etwa 100 bis 104 % ihrer Kapazität und ist zu 99 bis 100 % der Zeit belegt; die Überschreitung bleibt nur teilweise erklärt | Plan A5, N4, N4b | 97 bis 106 % (Kapazität der heißesten Rutsche), Belegung ab 0,97 |
| A7 | Ringbelegung bei Überlast (ρ = 1,3, r = 24 geometrisch): 0,852 bis 0,935 über 12 Einstellungen | Plan A7, M3-b; **kleinster Wert 0,852 liegt dicht an der Schwelle 0,85** | Band 0,83 bis 0,95; ein Wert unter 0,85 ist *verschoben*, nicht *widerlegt* |

## 3. Warten (E4)

| Nr. | Erwartung | Fundstelle | Band / Schwelle |
|---|---|---|---|
| A6 | Anteil „frei, aber ein Paket für diese Rutsche ist im Ring“ an allen freien Rutschen-Ticks (ρ = 1,3, r = 24 geometrisch): bei L ≥ 120 mindestens 0,90 (q = 1: 0,994 / 1,000; q = 2: 0,968; q = 4: 0,905 / 0,995); bei L = 30 und q = 2, 4 deutlich darunter (0,43 / 0,38) | Plan 2.2 M3-a (10 von 12, Schwelle 10: **knapp**) | L ≥ 120: ≥ 0,88 in allen 6 Einstellungen; L = 30, q ∈ {2, 4}: < 0,55 |
| A6b | Belegte Rutschen-Ticks sind gleich 2 · X (allgemein X · r/C, Zeitanteil) | Plan 2.2 M3 Eigenschaft: größte Abweichung 0,0032 | höchstens 0,02 |
| A6c | „Warten auf die Vorbeifahrt“ ist eine **Lesart**: die Messung unterscheidet nicht zwischen „gerade vorbeigefahren“ und „kommt gleich“ | Plan 2.2 M3-a | kein Messergebnis, Formulierung im Verdikt |

## 4. Nicht gemessen (S2 oder später), aus der Vormessung übernommene Randbefunde

* N1-f (q = 1 hängt bei r = 48 um +5,17 Pp an L: die Schwelle 5 wurde knapp verfehlt): Erwartung „knapp“, Band 4,0 bis 6,5 Pp.
* Hysterese und K-b für r ≠ 24 und konstante Räumzeit: nicht gemessen, bleibt in der README unter „Nicht gemessen“.
* Die Überschreitung von 100 % bei Zipf s = 0,5 hat einen offenen Rest (Plan 2.3 N4b).
* P1b (Rundenobergrenze und Überlaufrutsche: Messungen M2, M4-b, M5-a bis M5-e) wird **nicht** gebaut.

## 5. Eingangsprüfung (vorab festgelegt, Plan Abschnitt 8)

21 Fälle wie N3 (12 ohne Überlauf: L = 6, 8, 10 · q = 1, 2 · p0 = 0,5, 0,7, Räumzeit geometrisch mit Mittel 3; das Handbeispiel Teil C: L = 3, Mittel 2); die **8 Fälle mit
Überlauf entfallen** (P1b abgetrennt), also **13 Fälle**. 200 Zufalls-Seeds je Fall, kein Zufalls-Seed in zwei Fällen (130000 + 200·i + j), T = 60 000, Einschwingzeit 2 000,
gesättigte Stelle (g = 1), zwei Rutschen. Erwartung: relative Abweichung des Durchsatzes höchstens **0,3 %** je Fall (N3: 0,078 %), \|z\| ≤ 4 je Fall, gepoolte relative
Abweichung mit \|z\| ≤ 2 (N3: −0,003 ± 0,007 %), kein Test auf die Richtung der z-Werte. Fälle mit L = 10 brauchen die Kette bis 92 359 Zuständen: sie werden mit der
Gleitkomma-Kette gerechnet (nicht in Brüchen); Fälle mit L = 3 in Brüchen.

## 6. Was nicht behauptet wird

Dieselben Sperren wie der Plan („Nicht behaupten“, Abschnitt 9): „Ringsorter kippen nie“, reale Durchsätze, Zeiten in Minuten, „65 % ist typisch“, „das Plateau hängt kaum an L“
(nur bei q = 1 und r ≤ 24), „stimmt auf 0,1 %“ (vorab 0,3 %). Eine Plateauzahl steht nur mit L, r und Räumzeitart im selben Satz.
