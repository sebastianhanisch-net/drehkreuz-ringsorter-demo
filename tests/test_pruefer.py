"""Protokollprüfer aus Zeitstempeln: findet nichts in richtigen Läufen, findet jede Verfälschung (je Prüfart mindestens eine), Abdeckung je Prüfart (KERN.md Abschnitt 8)."""

import copy

import pytest

import hilfen as HI
import rsr_algorithm as A
import rsr_pruefer as P

N_LAEUFE = 150


def test_der_pruefer_findet_nichts_in_150_richtigen_laeufen_und_jede_art_wird_wirklich_geprueft():
    funde, abdeckung = HI.pruefer_richtige_laeufe(N_LAEUFE)
    assert funde == 0
    assert all(v > 0 for v in abdeckung.values()), abdeckung
    assert abdeckung["VERPASSER"] > 1000 and abdeckung["LITTLE"] >= 40


@pytest.fixture(scope="module")
def basis():
    cfg = dict(L=60, q=2, k=4, g=4, r=24, art="geo", s=0.0, rho=1.2, T=1500)
    par = HI.par_zu(cfg)
    E = HI.eingaben_zu(cfg, 12471)
    res = A.lauf(E, par, 1500, bis_leer=True, kappe=100000)
    assert res["leer"] and P.pruefe(E, par, res) == []
    return E, par, res


def _arten(E, par, res):
    return {a for a, _ in P.pruefe(E, par, res)}


def _verfaelsche(res, art, par):
    r2 = copy.deepcopy(res)
    p2 = dict(par)
    n = len(r2["ind"])
    ein = [i for i in range(n) if r2["ind"][i] >= 0]
    mit_verpasser = next(i for i in range(n) if r2["miss"][i] > 0 and r2["disc"][i] >= 0)
    if art == "ZEIT":
        i = next(j for j in range(n) if r2["loaded"][j] >= 0)
        r2["loaded"][i] = r2["disc"][i]
    elif art == "BILANZ":
        r2["queue"] += 1
    elif art == "ORT":
        i = next(j for j in range(n) if r2["disc"][j] >= 0)
        r2["disc"][i] += 1
    elif art == "TRAY":
        a = mit_verpasser
        b = next(j for j in ein if j != a and r2["stat"][j] == r2["stat"][a] and j > a)
        r2["ind"][b] = r2["ind"][a] + p2["L"]
    elif art == "BELEGUNG":
        p2["q"] = 1
    elif art == "VERPASSER":
        r2["miss"][mit_verpasser] += 1
    elif art == "RAEUMZEIT":
        i = next(j for j in range(n) if r2["loaded"][j] >= 0)
        r2["loaded"][i] += 1
    elif art == "STELLE":
        a = ein[0]
        b = next(j for j in ein if j != a and r2["stat"][j] == r2["stat"][a])
        r2["ind"][b] = r2["ind"][a] + 1
    elif art == "REIHENFOLGE":
        r2["ind"][0], r2["ind"][1] = r2["ind"][1], r2["ind"][0]
        r2["stat"][0], r2["stat"][1] = r2["stat"][1], r2["stat"][0]
    elif art == "ARBEIT":
        i = ein[len(ein) // 2]
        r2["ind"][i] += 1
    elif art == "LITTLE":
        r2["summe_n"] += 1
    return r2, p2


@pytest.mark.parametrize("art", P.ARTEN)
def test_der_pruefer_findet_eine_verfaelschung_je_pruefart(basis, art):
    E, par, res = basis
    r2, p2 = _verfaelsche(res, art, par)
    assert art in _arten(E, p2, r2)


def test_jede_verfaelschung_wird_ueberhaupt_gefunden_und_der_originallauf_bleibt_sauber(basis):
    E, par, res = basis
    gefunden = 0
    for a in P.ARTEN:
        r2, p2 = _verfaelsche(res, a, par)
        gefunden += a in _arten(E, p2, r2)
    assert gefunden == len(P.ARTEN)
    assert P.pruefe(E, par, res) == []


def test_der_pruefer_benutzt_den_simulator_nicht():
    import ast
    import pathlib
    quelle = pathlib.Path(P.__file__).read_text(encoding="utf-8")
    importiert = {n.module or a.name for n in ast.walk(ast.parse(quelle)) for a in (getattr(n, "names", None) or [None])
                  if isinstance(n, (ast.Import, ast.ImportFrom)) for _ in [0]}
    assert not any(m and m.startswith("rsr_") for m in importiert) and "simpy" not in quelle
