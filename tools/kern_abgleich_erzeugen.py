"""Schreibt kern_abgleich_konfigs.json und kern_abgleich_erwartet.json (Konfigurationen und erwartete Hashes/Kennzahlen des Kerns). Danach prüft tests/test_kern_abgleich.py,
dass der Kern sie reproduziert; eine zweite Umsetzung (andere Sprache) rechnet dieselben Konfigurationen nach KERN.md und vergleicht.

    <test-python> tools/kern_abgleich_erzeugen.py"""

import json
import pathlib
import sys

DEMO = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(DEMO), str(DEMO / "tests")]
import abgleich as AB  # noqa: E402


def schreibe(name, obj):
    (DEMO / name).write_text(json.dumps(obj, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    konfigs = AB.erzeuge_konfigs()
    schreibe("kern_abgleich_konfigs.json", {"beschreibung": "Konfigurationen für den Abgleich des Kerns (KERN.md Abschnitt 9). q = 1000000000 heißt unbegrenzt. modus: offen, bis_leer (kappe %d), saturiert, start_voll." % AB.KAPPE,
                                           "konfigurationen": konfigs})
    schreibe("kern_abgleich_erwartet.json", {"beschreibung": "Erwartete Hashes (SHA-256 über die kanonische Textform, KERN.md Abschnitt 9) und Kennzahlen je Konfiguration; die Konfigurationen 0 bis 9 enthalten zusätzlich die vollen Zeitstempel.",
                                             "erwartungen": [AB.erwartung(c) for c in konfigs]})
    print(len(konfigs), "Konfigurationen geschrieben")
