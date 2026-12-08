"""Orakel-Test drehkreuz-ringsorter-demo (Kern rsr_algorithm): ein ANDERER Rechenweg als der Kern.

* Exakte Markov-Kette (rsr_kette, in Brüchen und Gleitkomma, aus den Tick-Regeln neu aufgestellt) gegen den Durchsatz des Simulators im kleinsten Fall.
  Hier ein weites Band (relative Abweichung höchstens 1 %, |z| ≤ 4 je Fall, gepoolt |z| ≤ 3) mit wenigen Läufen; das enge Band (0,3 %) und 200 Zufalls-Seeds je Fall
  stehen in tools/eingangspruefung.py (BAUSTAND.md).
* Lindley-Rekursion (eingefrorener Vorgänger, anderer Rechenweg) gegen den Kern für q = ∞.
* Unabhängiger Prüfer aus Zeitstempeln (rsr_pruefer) in den Läufen: keine Funde.
* Erhaltung: Entnahmen = Räumungen + Belegung (Flussbilanz) in gesättigten Läufen."""

import math
from fractions import Fraction as F


import rsr_algorithm as A
import rsr_constants as C
import rsr_kette as K
import rsr_pruefer as P
import rsr_scenario as S
from hilfen import par_zu, zufallskonfig, eingaben_zu
from ref_v0_vorgaenger import v0_lauf
from rsr_rng import SplitMix64

T, WARM = 8000, 800
FAELLE = [  # (L, cpos, spos, q, r)
    (3, [1, 2], [0], 1, 2), (3, [1, 2], [0], 2, 2), (4, [1, 3], [0], 1, 3), (5, [1, 3], [0], 1, 3), (6, [2, 5], [0], 1, 3),
]


def _sim(L, cpos, spos, q, r, seeds):
    par = {"L": L, "C": 2, "k": 1, "g": 1, "q": q, "cpos": cpos, "spos": spos}
    xs, entnahmen = [], []
    for sd in seeds:
        E = {"arr": [], "ziel": S.ziele(sd, T + 20, [0.5, 0.5]), "svc": S.raeumzeiten(sd, 2, r, C.ART_GEO)}
        E["chute"] = list(E["ziel"])
        res = A.lauf(E, par, T, warm=WARM, saturiert=True)
        xs.append(res["fenster"] / (T - WARM))
        entnahmen.append(sum(1 for d in res["disc"] if WARM <= d < T) / (T - WARM))
    return xs, entnahmen


def _stat(xs):
    m = sum(xs) / len(xs)
    se = math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1) / len(xs))
    return m, se


def test_kern_gegen_exakte_kette_fuenf_faelle():
    zs = []
    for i, (L, cpos, spos, q, r) in enumerate(FAELLE):
        xd, td, nz, rest = K.kette_dicht(L, cpos, spos, q, 1.0 / r, [0.5, 0.5])
        assert rest < 1e-12 and abs(xd - td) < 1e-12
        xs, ent = _sim(L, cpos, spos, q, r, range(31000 + 20 * i, 31000 + 20 * i + 10))
        m, se = _stat(xs)
        z = (m - xd) / se
        assert abs(z) <= 4 and abs(m - xd) / xd <= 0.01, (L, q, r, m, xd, z)
        # Entnahmen und Räumungen im selben Fenster unterscheiden sich nur um die Belegung (höchstens 2 q Pakete)
        assert abs(_stat(ent)[0] - m) <= 2 * q / (T - WARM) * 2
        zs.append(z)
    assert abs(sum(zs)) / math.sqrt(len(zs)) <= 3            # gepoolt


def test_l3_exakter_bruch_ist_die_untere_der_beiden_nachbarn():
    # Plausibilität des Orakels selbst: X(L = 3) = 0,65277… liegt über dem Wert für q = 1 mit nur einer Rutsche (pc = 1/2) und unter der Kapazität 1
    X = K.kette_bruch(3, [1, 2], [0], 1, F(1, 2), [F(1, 2), F(1, 2)])[0]
    assert F(1, 2) < X < 1 and X == F(6093, 9334)


def test_lindley_gegen_kern_fuer_q_unendlich_in_30_konfigurationen():
    rng = SplitMix64(12450)
    for i in range(30):
        cfg = zufallskonfig(rng, T=1200)
        par = par_zu(cfg, q=C.UNENDLICH)
        E = eingaben_zu(cfg, 12451 + i)
        res = A.lauf(E, par, cfg["T"], bis_leer=True, kappe=200000)
        assert res["leer"] and res["loaded"] == v0_lauf(E, par), cfg


def test_der_pruefer_findet_nichts_in_den_orakellaeufen():
    rng = SplitMix64(12485)
    for i in range(12):
        cfg = zufallskonfig(rng, T=1500)
        par = par_zu(cfg)
        E = eingaben_zu(cfg, 12486 + i)
        res = A.lauf(E, par, cfg["T"], bis_leer=True, kappe=200000)
        assert res["leer"] and P.pruefe(E, par, res) == [], cfg


def test_erhaltung_in_gesaettigten_laeufen_ohne_verlorene_pakete():
    par = {"L": 6, "C": 2, "k": 1, "g": 1, "q": 1, "cpos": [2, 5], "spos": [0]}
    E = {"arr": [], "ziel": S.ziele(31500, 5020, [0.5, 0.5]), "svc": S.raeumzeiten(31500, 2, 3, C.ART_GEO)}
    E["chute"] = list(E["ziel"])
    res = A.lauf(E, par, 5000, saturiert=True)
    eingegeben = sum(1 for t in res["ind"] if t >= 0)
    entnommen = sum(1 for t in res["disc"] if t >= 0)
    verladen = sum(1 for t in res["loaded"] if t >= 0)
    assert eingegeben == entnommen + res["in_ring"] + res["queue"] and entnommen - verladen == sum(res["n_rutsche"])


def test_negativkontrolle_die_kette_mit_anderem_q_passt_nicht_zur_simulation():
    xs, _ = _sim(3, [1, 2], [0], 1, 2, range(31200, 31210))
    m, se = _stat(xs)
    falsch = K.kette_dicht(3, [1, 2], [0], 2, 0.5, [0.5, 0.5])[0]
    assert abs(m - falsch) / se > 10
