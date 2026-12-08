"""Gespeicherte Messung der Eingangsprüfung (data/eingangspruefung.json, erzeugt von tools/eingangspruefung.py): 13 Fälle gegen die exakte Kette, Band vorab in BAU_HYPOTHESEN.md."""

import json
import pathlib

import rsr_constants as C
import rsr_evaluation as V

DATEI = pathlib.Path(__file__).resolve().parent.parent / "data" / "eingangspruefung.json"
M = json.loads(DATEI.read_text(encoding="utf-8"))


def test_13_faelle_mit_je_200_zufalls_seeds_und_dem_exakten_bruch_fuer_l3():
    fs = M["faelle"]
    assert M["n_faelle"] == 13 and [f["i"] for f in fs] == list(range(13)) and all(f["n"] == 200 for f in fs)
    assert fs[0]["bruch"] == "6093/9334" and fs[0]["zustaende"] == 43 and abs(fs[0]["x_exakt"] - 6093 / 9334) < 1e-15
    assert {(f["L"], f["q"], f["p0"]) for f in fs[1:]} == {(L, q, p) for L in (6, 8, 10) for q in (1, 2) for p in (0.5, 0.7)}


def test_das_vorab_festgelegte_band_haelt():
    assert M["groesste_rel_abweichung"] <= C.EINGANG_BAND_REL, M["groesste_rel_abweichung"]
    assert M["groesster_abs_z"] <= C.EINGANG_Z_MAX and abs(M["z_gepoolt"]) <= 2.0
    assert M["urteil"] == "success"


def test_das_urteil_ist_aus_den_gespeicherten_zahlen_neu_berechenbar():
    fs = M["faelle"]
    art, text = V.verdikt_nachpruefen([f["rel"] for f in fs], [f["z"] for f in fs], M["z_gepoolt"], M["rel_gepoolt"], M["rel_gepoolt_se"])
    assert (art, text) == (M["urteil"], M["text"])
    for f in fs:
        assert abs(f["rel"] - (f["x_sim"] - f["x_exakt"]) / f["x_exakt"]) < 1e-12 and abs(f["z"] - (f["x_sim"] - f["x_exakt"]) / f["se"]) < 1e-9
