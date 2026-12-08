"""Exakte Kette des kleinsten Falls (rsr_kette.py): Brüche, Gleitkomma, Gleichheit mit der eingefrorenen Handrechnung, Eigenschaften."""

from fractions import Fraction as F

import pytest

import rsr_kette as K
from ref_handbeispiel_p1 import kette_exakt as kette_ref

HALB = [F(1, 2), F(1, 2)]


def test_l3_ist_genau_6093_durch_9334_mit_43_zustaenden():
    X, T, nz = K.kette_bruch(3, [1, 2], [0], 1, F(1, 2), HALB)
    assert (X, nz) == (F(6093, 9334), 43)
    assert X == T                                            # Flussbilanz: Räumungen je Tick = Entnahmen je Tick


def test_die_kette_gleicht_der_eingefrorenen_handrechnung_in_mehreren_faellen():
    faelle = [(3, [1, 2], [0], 1, F(1, 2), HALB), (3, [1, 2], [0], 2, F(1, 2), [F(1, 3), F(2, 3)]), (4, [1, 3], [0], 1, F(1, 3), [F(1, 3), F(2, 3)])]
    for L, cpos, spos, q, pc, an in faelle:
        assert K.kette_bruch(L, cpos, spos, q, pc, an, max_zustaende=2000) == kette_ref(L, cpos, spos, q, pc, an), (L, q)


def test_dichte_kette_gleicht_der_bruchkette_auf_1e_12():
    for L, cpos, q, pc in [(3, [1, 2], 1, F(1, 2)), (3, [1, 2], 2, F(1, 3)), (4, [1, 3], 1, F(1, 3))]:
        X, T, nz = K.kette_bruch(L, cpos, [0], q, pc, HALB, max_zustaende=2000)
        xd, td, nzd, rest = K.kette_dicht(L, cpos, [0], q, pc, HALB)
        assert nzd == nz and abs(xd - float(X)) < 1e-12 and abs(td - float(T)) < 1e-12 and rest < 1e-12


def test_dichte_kette_l6_r3_gibt_0_48439():
    xd, td, nz, rest = K.kette_dicht(6, [2, 5], [0], 1, 1 / 3, [0.5, 0.5])
    assert nz == 727 and round(xd, 5) == 0.48439 and abs(xd - td) < 1e-12 and rest < 1e-12


def test_eigenschaften_x_wachst_mit_q_und_bleibt_unter_der_kapazitaet():
    pc = 0.5
    xs = [K.kette_dicht(3, [1, 2], [0], q, 0.5, [0.5, 0.5])[0] for q in (1, 2, 3)]
    assert xs[0] < xs[1] < xs[2] < 2 * pc                    # zwei Rutschen, je höchstens pc Räumungen je Tick
    ungleich = K.kette_dicht(3, [1, 2], [0], 1, pc, [0.9, 0.1])[0]
    assert ungleich < xs[0]                                  # ungleiche Zielanteile senken den Durchsatz


def test_zu_viele_zustaende_werden_gemeldet():
    with pytest.raises(ValueError):
        K.kette_bruch(6, [2, 5], [0], 1, F(1, 3), HALB, max_zustaende=100)
