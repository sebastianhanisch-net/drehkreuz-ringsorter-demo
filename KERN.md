# KERN.md: Modellbeschreibung des Ringsorters (ohne Code)

Diese Beschreibung genügt, um den Kern in einer anderen Sprache nachzubauen und Bit für Bit dieselben Zeitstempel zu erhalten. Der Python-Kern (`rsr_algorithm.py`,
`rsr_scenario.py`) ist eine Umsetzung davon, nicht die Quelle. Modellannahmen, keine Branchendaten. Stand: Stück P1 ohne Rundenobergrenze und ohne Überlaufrutsche
(das ist Stück P1b und nicht gebaut). Abgleichsdateien: `kern_abgleich_konfigs.json` (Konfigurationen), `kern_abgleich_erwartet.json` (erwartete Hashes und Kennzahlen),
`tests/test_kern_abgleich.py` (rechnet sie nach).

## 1. Zeit und Ring

* Die Zeit ist ganzzahlig: Ticks t = 0, 1, 2, … Ein Tick ist die Zeit, die der Ring für einen Platz braucht.
* Der Ring hat L Plätze (Trays), nummeriert 0 … L−1, und dreht sich je Tick um einen Ort. Orte p = 0 … L−1. Tray j steht im Tick t am Ort (j + t) mod L; am Ort p steht
  also im Tick t der Tray (p − t) mod L. Ein Paket bleibt auf seinem Tray, bis eine Rutsche es nimmt; sonst fährt es weiter.
* Rutschen c = 0 … C−1 (Standard C = 12) stehen an festen Orten `cpos[c]`, Eingabestellen s = 0 … k−1 (Standard k = 4) an festen Orten `spos[s]`.
* Orte nach Regel `orte_ring(L, C, k)`: `spos[s] = ⌊s·L/k⌋`; `cpos[c] = (⌊c·L/C⌋ + a) mod L` mit dem ersten Wert a aus der Reihenfolge (2, 1, 3, 4, 5), bei dem die C Rutschenorte
  verschieden sind und keine Stelle treffen; gibt es keinen, ist die Anordnung ungültig. Standardring L = 60: Rutschen bei 5c + 2, Stellen bei 0, 15, 30, 45.
  Zusätzlich dürfen Tests und Handbeispiele Orte frei vorgeben.

## 2. Parameter

| Name | Bedeutung | Standard |
|---|---|---|
| L | Plätze des Rings | 60 |
| C | Rutschen | 12 |
| k | Eingabestellen | 4 |
| g | Mindestabstand einer Stelle zwischen zwei Eingaben (Ticks) | 4 |
| q | Kapazität einer Rutsche in Paketen, einschließlich des Pakets in Räumung; „unbegrenzt“ = 10^9 | 1 … 4 |
| r | mittlere Räumzeit (Ticks) | 24 |
| Art | Räumzeit `geo` (geometrisch, Mittel r, Werte ≥ 1) oder `det` (immer r, r ganzzahlig) | geo |
| λ | Ankunftsrate (Pakete je Tick), nur offene Läufe | aus der Last, Abschnitt 4 |
| s | Zipf-Exponent der Zielgewichte, s = 0 gleichverteilt | 0 |
| D | Zahl der Ziele | 36 |
| Zählgrenze | höchste Zahl der Ziele je Rutsche | 3 |

## 3. Ablauf eines Ticks t (feste Reihenfolge)

Ein Lauf besteht aus den Ticks 0 … `grenze` − 1 (Abschnitt 5). In jedem Tick:

1. **Räumungen enden.** Jede Räumung, deren Endtick t ist, endet: die Rutsche gibt den Platz frei (Belegung n sinkt um 1), das Paket ist verladen (`loaded` = t). Zählt t ins
   Messfenster [warm, Tend), steigt der Zähler `fenster` um 1.
2. **Ankünfte.** Alle Pakete mit Ankunftstick t stellen sich in der Reihenfolge ihrer Nummer hinten an die gemeinsame FIFO-Schlange an. (Im gesättigten Lauf gibt es keine
   Ankünfte und keine Schlange: die Stellen nehmen die Pakete der Reihe nach.)
3. **Rutschen c = 0, 1, …, C−1 in dieser Reihenfolge.** Steht am Ort `cpos[c]` im Tick t ein Paket mit Zielrutsche c (Tray (cpos[c] − t) mod L): ist die Belegung n[c] < q, nimmt
   die Rutsche es (Entnahme, `disc` = t, n[c] += 1, das Paket reiht sich in die FIFO-Liste der Rutsche ein, der Platz am Ring wird leer); sonst ist das ein **Verpasser**
   (`miss` des Pakets += 1) und das Paket fährt weiter. Pakete mit anderem Ziel bleiben unberührt.
4. **Stellen s = 0, 1, …, k−1 in dieser Reihenfolge.** Eine Stelle gibt ein Paket auf, wenn t − `last[s]` ≥ g (mit `last[s]` = −10^9 vor der ersten Eingabe) und der Tray am Ort
   `spos[s]` (Tray (spos[s] − t) mod L) leer ist, und wenn die Schlange nicht leer ist (gesättigt: wenn noch ein Paket übrig ist). Dann kommt das erste Paket der Schlange auf den Tray,
   `ind` = t, `stat` = s, `last[s]` = t. Eine später gewählte Stelle sieht die Belegung nach den früheren Stellen und nach den Entnahmen dieses Ticks (ein Tray, den eine Rutsche
   eben geleert hat, ist für die Stelle am selben Ort frei).
5. **Räumungen beginnen.** Jede Rutsche c in der Reihenfolge 0 … C−1, die mindestens ein Paket in ihrer FIFO-Liste hat und gerade nicht räumt, beginnt, das erste Paket der
   Liste zu räumen: die nächste Räumzeit d ≥ 1 ihrer Folge (Abschnitt 4) wird gezogen, die Räumung endet im Tick t + d. Räumzeit und Annahme im selben Tick sind möglich.
   Eine Rutsche räumt höchstens ein Paket zugleich; das Paket in Räumung zählt zur Belegung n.
6. **Messung am Tickende.** `summe_n` wächst um die Zahl der Pakete im System (angekommen beziehungsweise im gesättigten Lauf aufgegeben, noch nicht verladen).

Räumungen, die erst im Tick ≥ `grenze` enden würden, werden nie ausgeführt; Ankünfte mit Tick ≥ `grenze` werden nicht aufgenommen.

## 4. Zufallsströme und Eingaben

**Generator SplitMix64** (64 Bit, alle Rechnungen modulo 2^64): Zustand z; Schritt: z ← z + 0x9E3779B97F4A7C15; w = z; w ← (w xor (w >> 30))·0xBF58476D1CE4E5B9;
w ← (w xor (w >> 27))·0x94D049BB133111EB; Ausgabe w xor (w >> 31). Gleichverteilte Zahl in [0, 1): (Ausgabe >> 11) / 2^53.

**Strom je (Zufalls-Seed, Zweck, Nummer):** Z0 = erste Ausgabe von SplitMix64 mit Anfangszustand `Zufalls-Seed`; Z1 = erste Ausgabe von SplitMix64 mit Anfangszustand
Z0 xor Zweck; Z2 = erste Ausgabe von SplitMix64 mit Anfangszustand Z1 xor Nummer; der Strom ist SplitMix64 mit Anfangszustand Z2. Zwecke: 1 Ankünfte (Nummer 0), 2 Ziele (Nummer 0),
3 Räumzeiten (Nummer = Rutsche c). Jeder Strom hängt nur von seinem Tripel ab, nicht von L, q, k, g, r oder anderen Strömen; die Eingaben ändern sich nie durch einen Lauf.

**Ankünfte (offener Lauf).** Je Tick t = 0 … T−1 genau eine Gleichverteilte u aus dem Strom (Zufalls-Seed, 1, 0). Die Zahl der Ankünfte im Tick ist die Zahl der Einträge der
Summentabelle c_0 ≤ c_1 ≤ … mit Eintrag ≤ u. Tabelle der Poisson-Verteilung mit Mittel λ: p_0 = e^(−λ) mit 45 Dezimalstellen gerechnet und einmal auf double gerundet;
p_k = p_(k−1)·λ/k und c_k = c_(k−1) + p_k in IEEE-double (c_0 = p_0); Abbruch, sobald c_k ≥ 1 − 2^(−53) oder k = 2000. Alle Pakete eines Ticks bekommen den Ankunftstick t und aufeinanderfolgende
Nummern. Bei gleichem Zufalls-Seed und größerem λ sind die Ankünfte in jedem Tick nicht weniger (gekoppelt über die Lasten).

**Ziele.** Paket i (Nummer in Ankunftsreihenfolge, gesättigt in Aufgabenreihenfolge) zieht im Strom (Zufalls-Seed, 2, 0) die i-te Gleichverteilte u; Ziel = Zahl der Einträge der
kumulierten Gewichte (fortlaufende Summe der Gewichte w_0, w_1, … in double) mit Eintrag ≤ u, höchstens D − 1. Gesättigte Läufe haben T + 20 Pakete. Zuerst werden alle Ankünfte erzeugt (ihre
Zahl bestimmt, wie viele Ziele gezogen werden).

**Zielgewichte.** w_d proportional zu 1/(d+1)^s, d = 0 … D−1: roh_d = 1/(d+1)^s als Dezimalzahl mit 45 Stellen gerechnet, einmal auf double gerundet (für s = 0: roh_d = 1.0);
Summe fortlaufend in double; w_d = roh_d / Summe.

**Regel G (Ziel → Rutsche).** Ziele nach (Gewicht absteigend, Zielnummer aufsteigend) sortiert; der Reihe nach kommt jedes Ziel zu der Rutsche mit der kleinsten bisherigen Summe der Gewichte
unter den Rutschen, die noch weniger als Zählgrenze (3) Ziele haben; bei gleicher Summe gewinnt die kleinste Rutschennummer. Zielrutsche des Pakets = Rutsche des Ziels. Voraussetzung:
Zählgrenze·C ≥ D. Größter Anteil m einer Rutsche = größte Summe der Gewichte einer Rutsche.

**Last und Rate.** Die Last ρ bezieht sich auf die am stärksten belastete Rutsche: ρ = λ·m·r, also λ = ρ / (r·m). Nennkapazität = C / r Räumungen je Tick.

**Räumzeiten.** Rutsche c zieht für ihre n-te Räumung (n = 0, 1, …) die n-te Gleichverteilte u des Stroms (Zufalls-Seed, 3, c).
* `geo`: Schwellen-Tabelle a_k = −(1 − 1/r)^k für k = 0, 1, 2, …, wobei (1 − 1/r)^k durch fortgesetzte Multiplikation in double entsteht (t ← 1.0; Faktor f = 1.0 − 1.0/r; t ← t·f; ab t < 2^(−54) Abbruch,
  der Eintrag zu diesem t gehört noch dazu). Räumzeit = Zahl der Tabelleneinträge < −u (also Zahl der k ≥ 0 mit u < (1 − 1/r)^k). Das ist geometrisch mit Erfolgswahrscheinlichkeit 1/r je Tick und Mittel r, Werte ≥ 1.
* `det`: immer r (r ganzzahlig).

## 5. Läufe und Ausgaben

Aufruf `lauf(E, par, Tend, warm, bis_leer, kappe, saturiert, start_voll, zaehle)`:

* E: Ankunftstick je Paket (aufsteigend), Zielrutsche je Paket, Räumzeitfolgen je Rutsche. par: L, C, k, g, q, cpos, spos.
* **Offener Lauf:** Ticks 0 … Tend − 1. Messfenster [warm, Tend).
* **`bis_leer`:** der Lauf geht weiter, bis das System leer ist (alle Pakete angekommen, Ring leer, Schlange leer, keine Rutsche räumt, geprüft am Ende von Schritt 5), höchstens bis zum Tick `kappe` − 1;
  `grenze` = `kappe` (ohne `kappe`: Tend), das Fenster bleibt [warm, Tend). `leer` meldet, ob die Leerung erreicht wurde. Ende: `t_ende` = Tick der Leerung + 1.
* **Gesättigt:** keine Ankünfte; die Stellen nehmen Paket 0, 1, 2, … der Reihe nach, sobald sie dürfen. `grenze` = Tend, `insys` zählt ab Aufgabe auf den Ring.
* **`start_voll`** (nur endliches q): vor Tick 0 hat jede Rutsche q Vorlast-Pakete in ihrer FIFO-Liste (Belegung q), und auf jedem der L Trays liegt ein Vorlast-Paket mit Zielrutsche (Tray-Nummer mod C);
  Vorlast-Pakete haben keine Zeitstempel in den Listen je Paket (`loaded_dummy` hält ihre Verladezeiten).
  **Zählregel (Präzisierung nach der Zweitumsetzung):** die L Vorlast-Pakete auf den Trays zählen von Anfang an in `in_ring` (Startwert L) und verlassen ihn wie jedes andere Paket beim Entnehmen; die Vorlast-Pakete in den Listen zählen in `n_rutsche`.
* **`zaehle`** (nicht mit `start_voll`): Zähler im Messfenster. Je Tick des Fensters, nach Schritt 4, je Rutsche: belegt (n > 0), frei mit Paket im Ring (n = 0 und mindestens ein Paket für sie im Ring),
  frei ohne Paket; dazu Summe der Ringbelegung und Summe der Schlangenlänge. Wartezeit: bei einer Entnahme im Fenster durch eine Rutsche mit n = 0 zählt t − `idle_seit` (Tick der letzten Räumung, die
  sie leerte; Anfangswert 0), Anzahl dieser Fälle `wait_n`.

Ausgabefelder: `ind`, `disc`, `loaded`, `miss`, `stat` je Paket (−1 = nie; `miss` 0 = kein Verpasser), `fenster`, `summe_n`, `t_ende`, `leer`, `in_ring`, `queue`, `n_rutsche` (Belegung je Rutsche)
und `insys` (alle am Laufende), `arr`, `chute_of`, `z`.

Kennzahlen (rsr_evaluation.py): Durchsatz X = `fenster` / (Tend − warm) Räumungen je Tick; in Prozent der Nennkapazität: 100·X / (C/r); Rezirkulationsanteil f = Anteil der im Fenster
[warm, Tend − Tail] aufgegebenen Pakete mit mindestens einem Verpasser; Plateau = Mittel von X über die Lasten 1,10 / 1,15 / 1,20 / 1,25 / 1,30 je Zufalls-Seed, danach Mittel und Standardfehler über die Zufalls-Seeds.

## 6. Der kleinste Fall als Markov-Kette (Orakel)

Eine gesättigte Stelle (k = 1, g = 1), zwei Rutschen, geometrische Räumzeit mit pc = 1/r. Zustand am Tickanfang: Inhalt je Ort (0 leer, c + 1 = Paket für Rutsche c) und Belegung je Rutsche. Je Tick:
jede belegte Rutsche beendet ihre Räumung unabhängig mit Wahrscheinlichkeit pc; jede Rutsche mit einem Paket für sie am eigenen Ort und danach n < q nimmt es; ist der Ort der Stelle leer, bekommt er ein Paket
für Rutsche c mit Wahrscheinlichkeit `anteile[c]`; danach rückt der Inhalt von Ort p nach p + 1 (mod L). Räumungen je Tick im Gleichgewicht sind gleich den Entnahmen je Tick. Für L = 3, Orte der
Rutschen 1 und 2, Stelle 0, q = 1, pc = 1/2, Anteile 1/2: X = 6093/9334 mit 43 Zuständen.

## 7. Prüfer aus Zeitstempeln (rsr_pruefer.py)

Prüft einen Lauf nur aus den Zeitstempeln, den Zählern und den Eingaben, ohne den Simulator zu benutzen; jede Art hat einen Test mit eingebauter Verfälschung (`tests/test_pruefer.py`):
ZEIT (Zeitstempel in der Reihenfolge Ankunft ≤ Eingabe ≤ Entnahme ≤ Verladung), BILANZ (Pakete in Schlange, Ring und Rutschen gleich den Zählern), TRAY (ein Tray hält zur selben Zeit höchstens ein Paket),
ORT (Eingabe und Entnahme geschehen am Ort der Stelle beziehungsweise der Rutsche), BELEGUNG (höchstens q Pakete je Rutsche, höchstens eine Entnahme je Rutsche und Tick), VERPASSER (ein Verpasser nur bei voller Rutsche, die Zahl stimmt),
RAEUMZEIT (Verladung genau eine Räumzeit der Folge nach Beginn), STELLE (Abstand mindestens g je Stelle), REIHENFOLGE (Eingaben in Ankunftsfolge, FIFO), ARBEIT (keine Stelle bleibt bei freiem Tray und
nicht leerer Schlange untätig), LITTLE (Summe der Verweildauern gleich `summe_n`).

## 8. Schnittstelle zur App

Die App ruft `rsr_scenario` (Orte, Gewichte, Regel G, Eingaben), `rsr_algorithm.lauf`, `rsr_evaluation` (Kennzahlen, Verdikte) und zeigt die Texte der Verdikte; der Kern kennt weder Streamlit noch Plotly.
Die Taktmaschine (`rsr_takt.py`, Kopie aus dem Kern des Containerterminals, Prüfsumme in `tests/kern_pruefsummen.json`) liefert nur die Reihenfolge der Ereignisse eines Ticks: Gerät „Ring“ vor Gerät „Räumer“ vor
Gerät „Ankunft“; danach die sofortigen Übergänge (Schritte 3 und 4), dann die beginnenden Vorgänge (Schritt 5), dann die Messung am Tickende (Schritt 6).

## 9. Abgleich mit einer zweiten Umsetzung

`kern_abgleich_konfigs.json` listet 220 Konfigurationen (Felder: `id`, `modus`, `L`, `k`, `g`, `q` (1000000000 = unbegrenzt), `r`, `art`, `s`, `rho`, `T`, `warm`, `seed`, bei den kurzen Läufen `kurz`);
Orte nach Abschnitt 1, Zielgewichte, Regel G, Last und Rate nach Abschnitt 4 (Gewicht der heißesten Rutsche m aus Regel G), Läufe nach Abschnitt 5 (`bis_leer`: `kappe` 100000; `saturiert`: T + 20 Pakete;
`start_voll`: wie beschrieben; offen: Ticks 0 … T − 1, Fenster [warm, T)). `kern_abgleich_erwartet.json` nennt je Konfiguration `cpos`, `spos`, `zuordnung` (Rutsche je Ziel), die Kennzahlen und zwei SHA-256-Werte
über eine kanonische Textform (UTF-8, Zeilenenden und Leerzeichen nicht vorhanden):

* Eingaben: `arr:` Ankunftsticks, `ziel:` Zielnummern, `chute:` Zielrutschen je Paket, dann `svc0:` … `svc11:` die ersten 60 Räumzeiten je Rutsche; jede Liste als `name:` plus Ganzzahlen mit Komma getrennt, die Listen
  mit Semikolon getrennt (im gesättigten Lauf ist `arr:` leer).
* Ergebnis: `ind:`, `disc:`, `loaded:`, `miss:`, `stat:` je Paket in Paketreihenfolge (−1 = nie), dann `fenster:N`, `summe_n:N`, `t_ende:N`, `in_ring:N`, `queue:N`, `n_rutsche:` (Liste), `insys:N`, `leer:0` oder `leer:1`,
  alles mit Semikolon getrennt.

Die Konfigurationen 0 bis 9 sind kurz (T = 150) und enthalten in der Erwartung die vollen Zeitstempel, Ankunftsticks und Ziele, damit ein Fehler bei der Umsetzung sich einkreisen lässt, bevor die Hashes verglichen werden.

## 10. Präzisierungen (aus der blinden Zweitumsetzung)

Die Zweitumsetzung (`kern_zweit/`, nur nach dieser Beschreibung gebaut) musste an 21 Stellen etwas annehmen, was der Text oben offenlässt; die Liste steht mit Stufen in `kern_zweit/LUECKEN.md`.
Hier stehen die Festlegungen, die der Kern einhält und an denen sich eine weitere Umsetzung ausrichten kann. Stufe **H**: kann die Hashes ändern; **K**: nur Kennzahlen oder Format; **U**: unwahrscheinlich folgenreich.
Nach der Klarstellung zu Punkt 4 (Zählregel von `in_ring`) sind alle 220 Konfigurationen identisch (`kern_zweit/VERGLEICH.md`). Dieser Abschnitt ändert den Ablauf nicht.

1. (K) **Ausgabeformat der Zweitumsetzung:** Wurzel `konfigurationen` (Liste, Feld `id`), Felder `cpos`, `spos`, `zuordnung`, `X`, `pct_nenn`, `f_rezirkulation_tail0`, `fenster`, `summe_n`, `t_ende`, `in_ring`, `queue`, `n_rutsche`, `insys`, `leer`, `N`, `hash_eingaben`, `hash_ergebnis`; bei `kurz` zusätzlich `arr`, `ziel`, `ind`, `disc`, `loaded`, `miss`, `stat`.
2. (K) **Tail in f:** die Beschreibung der Zweitumsetzung nannte den Abschnitt am Laufende nicht, der aus f ausgenommen wird; sie rechnete mit Tail = 0 (Fenster [warm, T)), daher das Feld `f_rezirkulation_tail0`. Der Kern rechnet f mit dem Tail aus Abschnitt 5.
3. (H) **Hash-Textform:** Listen als `name:` plus Ganzzahlen mit Komma, Listen untereinander mit Semikolon; `n_rutsche:` als Komma-Liste; eine leere Liste heißt `arr:`; Reihenfolge der Eingabelisten `arr`, `ziel`, `chute`, `svc0` bis `svc11`, des Ergebnisses `ind`, `disc`, `loaded`, `miss`, `stat`, `fenster`, `summe_n`, `t_ende`, `in_ring`, `queue`, `n_rutsche`, `insys`, `leer`. SHA-256 in Kleinbuchstaben. Nach dem letzten Teil steht kein Semikolon.
4. (H) **Vorlast bei `start_voll`:** die L Vorlast-Pakete auf den Trays zählen von Anfang an in `in_ring` (Startwert L) und verlassen ihn beim Entnehmen wie jedes andere Paket; die Vorlast-Pakete in den Listen der Rutschen zählen in `n_rutsche` (Belegung). Zu `insys`, `queue` und `summe_n` zählen nur echte Pakete.
5. (H) **`fenster` bei `start_voll`:** Räumungen von Vorlast-Paketen zählen im Fenster mit (Durchsatz der Rutsche, nicht des Pakets).
6. (H) **Räumzeiten der Vorlast:** auch für Vorlast-Pakete wird die Räumzeit aus dem Strom gezogen (n-te Räumung der Rutsche, gleich ob Vorlast) und bei jeder Räumung, die beginnt, auch wenn sie erst nach `grenze` endet (folgenlos).
7. (H) **Poisson-Tabelle:** die Abbruchbedingung wird nach dem Anhängen des Eintrags geprüft (der auslösende Eintrag gehört zur Tabelle); p_k = (p_(k−1)·λ)/k in dieser Reihenfolge; die Zahl der Ankünfte eines Ticks ist die Zahl der Einträge ≤ u (`bisect_right`). „k = 2000“ heißt: Tabelle mit den Einträgen c_0 bis c_2000.
8. (H) **Erster Wert und Zipf:** p_0 ist `Decimal(−λ)` exakt aus dem double, exp mit Präzision 45, einmal auf double gerundet. Für Zipf: `Decimal(d+1) ** Decimal(s)` (s exakt als double), dann 1/Potenz in 45 Stellen, einmal gerundet.
9. (H) **Geometrische Räumzeit:** der Eintrag −t wird angehängt, danach der Abbruchtest `t < 2^−54`, erst dann t ← t·f; die Räumzeit ist die Zahl der Einträge < −u (`bisect_left` auf der aufsteigenden Tabelle).
10. (H) **Summen der Zielgewichte** (Normierung, kumulierte Gewichte, Rutschensummen) in double von links nach rechts; Normierung w = roh/Summe; ein Gleichstand der Rutschensumme wird exakt (==) verglichen.
11. (H) **`orte_ring`:** „keine Stelle treffen“ heißt: kein `cpos` ist gleich irgendeinem `spos`.
12. (H) **Zielzahl bei Poisson:** höchstens D − 1, also `min(bisect_right(cum, u), D − 1)`.
13. (H) **Messung am Tickende (Schritt 6):** Pakete im System = (angekommen bzw. aufgegeben) − verladen, einschließlich der Schlange; eine Verladung im selben Tick (Schritt 1) zählt schon als verladen.
14. (H) **`bis_leer`:** die Leerprüfung steht nach Schritt 5; Schritt 6 wird im Leertick noch ausgeführt (addiert 0). „Alle Pakete angekommen“ heißt: alle N Pakete mit Tick ≤ t sind aufgenommen. Bei N = 0 wäre der Lauf in Tick 0 leer.
15. (K) **`t_ende` ohne Leerung:** wird die Leerung bis `kappe` nicht erreicht, ist `t_ende` gleich `grenze` (der Fall trat in den Konfigurationen nicht auf).
16. (H) **Ankünfte im selben Tick:** ein Paket, das im Tick t ankommt, ist in Schritt 4 sofort aufgebbar (Schritt 2 vor 4).
17. (H) **Stelle und Tray im selben Tick:** räumt die Rutsche den Tray in diesem Tick, sieht die Stelle ihn frei; ein im selben Tick aufgegebenes Paket wird erst im nächsten Tick von einer Rutsche betrachtet (Schritt 3 vor 4).
18. (K) **Zähler von `zaehle`** (Abschnitt 5) sind für den Abgleich nicht gefordert; die Zweitumsetzung hat sie nicht umgesetzt.
19. (U) **Orte:** „spos[s] = ⌊s·L/k⌋“ und `cpos` mit ganzzahliger Division; bei L = 30 und k = 4 trifft a = 2 die Stelle 7, daher a = 1.
20. (U) **Ziel der Vorlast-Trays:** Tray-Nummer mod C; die Tray-Nummer ist der Trayindex j, nicht der Ort.
21. (K) **Zahlenformat von X:** Python-float, JSON-Standarddarstellung.
