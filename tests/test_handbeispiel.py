"""Handbeispiel P1 (Plan Abschnitt 5): die von Hand hergeleiteten Tabellen als Tests.

* Das eingefrorene Skript `ref_handbeispiel_p1.py` (Kopie, Prüfsumme in test_kern_kopie.py) läuft vollständig: 47 Prüfungen mit seinem eigenen Mini-Simulator.
  12 davon gehören zur Rundenobergrenze R und zur Überlaufrutsche (hier nicht gebaut): 7 in Teil A (Spalte R = 1) und 2 (Zeile R = 2) sowie 3 in Teil B (R = 2).
* Die übrigen 35 stehen unten als eigene Tests gegen den Kern dieser Demo: Teil A für q = 1 und q = 2, Teil B als Formeln, Teil C als Brüche (test_kette.py)."""

import ref_handbeispiel_p1 as HB

import rsr_algorithm as A
import rsr_evaluation as V

L, CPOS, SPOS = 6, [2, 5], [0]
ZIELE = [0, 0, 0, 1, 0, 0]
HAND_Q1 = {0: (2, 0, 6), 1: (15, 2, 19), 2: (10, 1, 14), 3: (8, 0, 12), 4: (6, 0, 10), 5: (19, 2, 23)}       # (Entnahme, Verpasser, Verladung)
HAND_Q2 = {0: (2, 0, 6), 1: (3, 0, 10), 2: (10, 1, 18), 3: (8, 0, 12), 4: (6, 0, 14), 5: (19, 2, 23)}
ERSTANKUNFT = [2, 3, 4, 8, 6, 7]


def _lauf(q):
    E = {"arr": [0] * 6, "ziel": ZIELE, "chute": ZIELE, "svc": [[4] * 20, [4] * 20]}
    par = {"L": L, "C": 2, "k": 1, "g": 1, "q": q, "cpos": CPOS, "spos": SPOS}
    return A.lauf(E, par, 40)


def test_das_eingefrorene_handbeispiel_laeuft_mit_47_pruefungen(capsys):
    HB.N_PRUEFUNGEN = 0
    HB.teil_a()
    HB.teil_b()
    HB.teil_c()
    assert HB.N_PRUEFUNGEN == 47


def test_teil_a_eingabe_und_erstankunft_von_hand():
    res = _lauf(1)
    assert res["ind"] == [0, 1, 2, 3, 4, 5]
    assert [res["ind"][i] + ((CPOS[ZIELE[i]] - SPOS[0]) % L) for i in range(6)] == ERSTANKUNFT


def test_teil_a_q_gleich_1_tabelle_von_hand():
    res = _lauf(1)
    for i, hand in HAND_Q1.items():
        assert (res["disc"][i], res["miss"][i], res["loaded"][i]) == hand, i
        assert res["disc"][i] == ERSTANKUNFT[i] + 6 * res["miss"][i]                 # Entnahme = Erstankunft + 6 · Verpasser
    assert max(res["loaded"]) == 23 and sum(res["miss"]) == 5 and sum(res["loaded"]) == 84        # Little: 6 + 19 + 14 + 12 + 10 + 23
    belegt0 = sorted((res["disc"][i], res["loaded"][i]) for i in (0, 4, 2, 1, 5))
    assert belegt0 == [(2, 6), (6, 10), (10, 14), (15, 19), (19, 23)]                # 20 von 21 Ticks belegt, Lücke Tick 14 bis 15
    assert sum(b - a for a, b in belegt0) == 20 and belegt0[-1][1] - belegt0[0][0] == 21


def test_teil_a_q_gleich_2_tabelle_von_hand():
    res = _lauf(2)
    for i, hand in HAND_Q2.items():
        assert (res["disc"][i], res["miss"][i], res["loaded"][i]) == hand, i
    assert sum(res["miss"]) == 3 and max(res["loaded"]) == 23                        # der letzte Verpasser (P5) bestimmt das Ende


def test_teil_a_ueberholen_p4_vor_p1_und_p2():
    res = _lauf(1)
    assert res["disc"][4] < res["disc"][2] < res["disc"][1]                          # Tick 6 gegen 10 gegen 15


def test_teil_b_verlust_der_schlange_in_bruechen():
    from fractions import Fraction as F
    a = F(1, 2)
    assert (V.verlust_q(a, 1), V.verlust_q(a, 2), V.verlust_q(a, 4)) == (F(1, 3), F(1, 7), F(1, 31))


def test_teil_b_fixpunkt_q_gleich_1_ist_b_gleich_rho():
    assert abs(V.wiederholungs_fixpunkt(0.5, 1) - 0.5) < 1e-12
    b = 0.5
    assert abs(b / (1 - b) - 1.0) < 1e-12                                            # mittlere Verpasser je Paket ρ/(1 − ρ) = 1


def test_teil_b_ringfuellung_und_schranke_ring_voll_fuer_q_gleich_1():
    assert abs(V.ringfuellung(0.5, 1, 24) - 3 / 8) < 1e-9                            # φ(1/2) = 1/2 · 1/2 · 3/2
    rho_p = (41 ** 0.5 - 5) / 2
    assert abs(V.schranke_ring_voll(1, 24) - rho_p) < 1e-9 and abs(rho_p - 0.7016) < 5e-5
    assert abs(rho_p ** 2 + 5 * rho_p - 4) < 1e-12
    assert abs(V.ringfuellung(rho_p, 1, 24) - 1.0) < 1e-9
