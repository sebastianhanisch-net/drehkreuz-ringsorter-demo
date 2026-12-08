"""Abgleich des Kerns mit kern_abgleich_konfigs.json und kern_abgleich_erwartet.json (erzeugt von tools/kern_abgleich_erzeugen.py): jede Konfiguration reproduziert ihre Hashes und Kennzahlen."""

import json
import pathlib


import abgleich as AB
import rsr_constants as C
from hilfen import abweichungen

WURZEL = pathlib.Path(__file__).resolve().parent.parent
KONFIGS = json.loads((WURZEL / "kern_abgleich_konfigs.json").read_text(encoding="utf-8"))["konfigurationen"]
ERWARTET = {e["id"]: e for e in json.loads((WURZEL / "kern_abgleich_erwartet.json").read_text(encoding="utf-8"))["erwartungen"]}


def test_die_dateien_haben_mindestens_200_konfigurationen_und_alle_modi_und_alle_q():
    assert len(KONFIGS) >= 200 and set(ERWARTET) == {c["id"] for c in KONFIGS}
    assert {c["modus"] for c in KONFIGS} == {"offen", "bis_leer", "saturiert", "start_voll"}
    assert {c["q"] for c in KONFIGS} == {1, 2, 3, 4, C.UNENDLICH} and {c["art"] for c in KONFIGS} == {C.ART_GEO, C.ART_KONSTANT}
    assert {c["s"] for c in KONFIGS} == {0.0, 0.5, 1.0} and {c["k"] for c in KONFIGS} >= {1, 2, 4}


def test_keine_konfiguration_benutzt_einen_zufalls_seed_des_baublocks():
    seeds = [c["seed"] for c in KONFIGS]
    assert len(set(seeds)) == len(seeds) and not any(12400 <= s <= 12499 for s in seeds) and min(seeds) >= 31000


def test_die_konfigurationen_sind_die_erzeugten():
    assert AB.erzeuge_konfigs(len(KONFIGS)) == KONFIGS


def test_alle_konfigurationen_reproduzieren_hashes_und_kennzahlen():
    schlecht = []
    for c in KONFIGS:
        e = AB.erwartung(c)
        soll = ERWARTET[c["id"]]
        if e != soll:
            schlecht.append((c["id"], [k for k in soll if e.get(k) != soll[k]]))
    assert schlecht == []


def test_die_kurzen_konfigurationen_haben_volle_zeitstempel_und_sind_nicht_leer():
    kurz = [c for c in KONFIGS if c.get("kurz")]
    assert len(kurz) == 10
    for c in kurz:
        e = ERWARTET[c["id"]]
        assert len(e["zeitstempel"]["ind"]) == e["pakete"] >= 5 and e["ankuenfte"] and sum(1 for x in e["zeitstempel"]["loaded"] if x >= 0) > 0


def test_negativkontrolle_eine_andere_konfiguration_gibt_andere_hashes():
    c = dict(KONFIGS[20])
    soll = ERWARTET[c["id"]]
    for feld, wert in (("seed", c["seed"] + 1), ("r", c["r"] + 8), ("L", 240 if c["L"] != 240 else 120)):
        e = AB.erwartung(dict(c, **{feld: wert}))
        assert e["hash_ergebnis"] != soll["hash_ergebnis"], feld
    assert abweichungen({"a": 1}, {"a": 2}, ("a",)) == ["a"]
