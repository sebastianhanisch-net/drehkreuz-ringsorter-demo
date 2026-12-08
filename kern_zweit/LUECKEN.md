# Lücken in KERN.md (blinde Zweitumsetzung) und die jeweils getroffene Annahme

Mit Stufe: (H) kann Hashes ändern, (K) nur Kennzahlen/Format, (U) unwahrscheinlich folgenreich.

1. (K) Ausgabeformat von `zweit_ergebnis.json` ist nicht festgelegt (Feldnamen der Kennzahlen und der beiden Hashes). Annahme: Wurzel `konfigurationen` (Liste, Feld `id`), Felder `cpos`, `spos`, `zuordnung`, `X`, `pct_nenn`, `f_rezirkulation_tail0`, `fenster`, `summe_n`, `t_ende`, `in_ring`, `queue`, `n_rutsche`, `insys`, `leer`, `N`, `hash_eingaben`, `hash_ergebnis`; bei `kurz` zusätzlich `arr`, `ziel`, `ind`, `disc`, `loaded`, `miss`, `stat`.
2. (K) „Tail“ in der Definition von f ist nicht angegeben. Annahme: Tail = 0 (Fenster [warm, T)); Feld heißt deshalb `f_rezirkulation_tail0`.
3. (H) Hash-Textform: Listen `name:` plus Ganzzahlen mit Komma, Listen mit Semikolon; `n_rutsche:` als Komma-Liste; leere Liste = `arr:`; Reihenfolge der Eingabelisten arr, ziel, chute, svc0..svc11; Ergebnis ind, disc, loaded, miss, stat, fenster, summe_n, t_ende, in_ring, queue, n_rutsche, insys, leer. SHA-256 als Kleinbuchstaben-Hex. Ob nach dem letzten Teil ein Semikolon steht, ist offen (Annahme: nein).
4. (H) Was bei `start_voll` zu `in_ring`, `insys`, `queue`, `summe_n` zählt: Annahme: Vorlast-Pakete zählen nicht (nur echte Pakete); in `n_rutsche` zählen sie (Belegung).
5. (H) `fenster` bei `start_voll`: Räumungen von Vorlast-Paketen zählen im Fenster mit (Durchsatz der Rutsche, nicht des Pakets).
6. (H) Räumzeiten werden auch für Vorlast-Pakete aus dem Strom gezogen (n-te Räumung der Rutsche, gleich ob Vorlast) und bei jeder Räumung, die beginnt, auch wenn sie erst ≥ `grenze` endet (folgenlos).
7. (H) Poisson-Tabelle: Abbruchbedingung wird nach dem Anhängen des Eintrags geprüft (der auslösende Eintrag gehört dazu); p_k = (p_(k−1)·λ)/k in dieser Reihenfolge; Anzahl = Einträge ≤ u (bisect_right). k = 2000 heißt: Tabelle mit Einträgen c_0..c_2000.
8. (H) p_0: `Decimal(-λ)` exakt aus dem double, exp mit Präzision 45, einmal auf double gerundet. Dasselbe für Zipf: `Decimal(d+1) ** Decimal(s)` (s exakt als double), dann 1/Potenz in 45 Stellen, einmal gerundet.
9. (H) Geo-Tabelle: Eintrag −t angehängt, danach Abbruch-Test `t < 2^−54`, erst dann t ← t·f. Räumzeit = Zahl der Einträge < −u (bisect_left auf der aufsteigenden Tabelle).
10. (H) Summen der Zielgewichte (Normierung, kumulierte Gewichte, Rutschensummen) in double von links nach rechts; Normierung w = roh/Summe; Gleichstand der Rutschensumme exakt (==) verglichen.
11. (H) „keine Stelle treffen“ bei `orte_ring`: kein cpos gleich irgendeinem spos.
12. (H) Zielzahl bei Poisson: höchstens D−1 über `min(bisect_right(cum,u), D−1)`.
13. (H) Messung am Tickende (Schritt 6): Pakete im System = (angekommen bzw. aufgegeben) − verladen, einschließlich der Schlange; Verladung im selben Tick (Schritt 1) zählt schon als verladen.
14. (H) `bis_leer`: Leerprüfung nach Schritt 5; Schritt 6 wird im Leertick noch ausgeführt (addiert 0). „Alle Pakete angekommen“ = alle N Pakete mit Tick ≤ t aufgenommen. Bei N = 0 wäre der Lauf in Tick 0 leer.
15. (K) `t_ende`, wenn die Leerung bis `kappe` nicht erreicht wird: Annahme `grenze` (kam im Satz nicht vor, Fall trat nicht auf).
16. (H) Ankünfte im selben Tick `t` sind in Schritt 4 sofort aufgebbar (Schritt 2 vor 4).
17. (H) Stelle im Tick, in dem die Rutsche den Tray räumte, sieht den Tray frei (laut Text); ein im selben Tick aufgegebenes Paket wird erst im nächsten Tick von einer Rutsche betrachtet (Schritt 3 vor 4).
18. (K) Ausgabe der Zähler von `zaehle` (Abschnitt 5) ist für den Abgleich nicht gefordert; nicht umgesetzt.
19. (U) „Spos[s] = ⌊s·L/k⌋“ und „cpos“ mit ganzzahliger Division; bei L=30,k=4 trifft a=2 die Stelle 7, daher a=1.
20. (U) Die Vorlast-Trays haben das Ziel (Tray-Nummer mod C); Tray-Nummer = Trayindex j (nicht Ort).
21. (K) Das Format der Zahlen bei X (Python-float, JSON-Standarddarstellung).

## Nachtrag
Lücke 4 (Vorlast-Pakete und `in_ring`) ist durch eine Klarstellung in KERN.md geschlossen: Die L Vorlast-Pakete auf den Trays zählen von Anfang an in `in_ring` (Startwert L) und verlassen ihn beim Entnehmen wie jedes andere Paket; die Vorlast-Pakete in den Listen zählen in `n_rutsche`. Umgesetzt, Ergebnis neu gerechnet. Der Teil von Lücke 4 zu `insys`, `queue`, `summe_n` bleibt wie angenommen (nur echte Pakete).
