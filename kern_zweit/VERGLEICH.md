# Vergleich Kern gegen blinde Zweitumsetzung (2026-12-08)

Verglichen: `kern_abgleich_erwartet.json` (Kern) gegen `zweit_ergebnis.json` (nur aus `KERN.md` gebaut, ohne Einsicht in `rsr_*.py`, Tests und Erwartungsdatei), Felder `hash_eingaben`, `hash_ergebnis`, `fenster`, `summe_n`, `t_ende`, `in_ring`, `queue`.

* Erster Durchlauf: 207 von 220 Konfigurationen identisch, 13 abweichend (alle Modus `start_voll`, nur `in_ring` und dadurch `hash_ergebnis`). Ursache: `KERN.md` sagte nicht, dass die Vorlast-Pakete auf den Trays in `in_ring` zählen (Lücke der Zweitumsetzung). Die Dynamik (fenster, summe_n, t_ende) war in allen 220 gleich.
* Nach der Klarstellung in `KERN.md` (eine Zählregel, keine Änderung am Ablauf) und Neurechnen: siehe Ergebnis unten.
Vergleich durch den Aufrufer, nicht durch den Bau-Helfer.

**Ergebnis nach Nachrechnen: 220 von 220 Konfigurationen identisch, 0 Abweichungen.** Die Nachbesserung betraf nur die Zählregel von `in_ring` bei `start_voll`; sie ist in `KERN.md` ergänzt.
