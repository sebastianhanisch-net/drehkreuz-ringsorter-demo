"""Exakte Markov-Kette des kleinsten Falls (Orakel und Handrechnung, E5 „Nachprüfen“): eine gesättigte Eingabestelle (g = 1), Ring in Raumlage, Rutschen mit
Kapazität q, geometrische Räumzeit (jeden Tick endet eine belegte Rutsche mit Wahrscheinlichkeit pc = 1/r, solange sie belegt ist).

Unabhängig vom Simulator aus den Tick-Regeln geschrieben (KERN.md): Zustand am Tickanfang = (Inhalt je Ring-Ort: 0 leer, c+1 Paket für Rutsche c; Belegung je Rutsche).
Je Tick: Räumungen enden unabhängig mit pc; die Rutschen nehmen das Paket an ihrem Ort, wenn danach Platz ist (n < q); die Stelle füllt einen leeren Ort mit einem
Paket für Rutsche c mit Wahrscheinlichkeit anteile[c]; der Ring dreht um einen Ort (Inhalt von Ort p nach p + 1).

`kette_bruch` rechnet in Brüchen (`fractions.Fraction`, Gauß-Verfahren) und ist für wenige Dutzend bis einige hundert Zustände gedacht; `kette_dicht` löst dieselbe
Gleichung in Gleitkomma mit numpy (bis rund 3 000 Zustände). Größere Ketten (L = 8, 10) rechnet tools/rsr_kette_float.py mit scipy."""

import itertools
from fractions import Fraction

import numpy as np


def uebergaenge(L, cpos, spos, q, pc, anteile, max_zustaende=None):
    """Zustandsraum und Übergänge: (Zustände, Kanten (von, nach, Wahrscheinlichkeit), erwartete Räumungen je Tick und Zustand, erwartete Entnahmen je Tick und Zustand)."""
    C = len(cpos)
    ps = spos[0]
    eins = pc - pc + 1                                       # 1 in der Zahlenart von pc (Fraction oder float)
    start = (tuple([0] * L), tuple([0] * C))
    index = {start: 0}
    zust = [start]
    kanten, e_raum, e_take = [], [], []
    i = 0
    while i < len(zust):
        ring, n = zust[i]
        belegte = [c for c in range(C) if n[c] > 0]
        er = et = 0 * eins
        for aus in itertools.product((0, 1), repeat=len(belegte)):
            pw = eins
            n2 = list(n)
            fertig = 0
            for c, a in zip(belegte, aus):
                if a:
                    pw = pw * pc
                    n2[c] -= 1
                    fertig += 1
                else:
                    pw = pw * (eins - pc)
            r2 = list(ring)
            genommen = 0
            for c in range(C):
                if r2[cpos[c]] == c + 1 and n2[c] < q:
                    r2[cpos[c]] = 0
                    n2[c] += 1
                    genommen += 1
            er = er + pw * fertig
            et = et + pw * genommen
            folgen = [(c + 1, anteile[c]) for c in range(C)] if r2[ps] == 0 else [(None, eins)]
            for c1, pe in folgen:
                r3 = list(r2)
                if c1 is not None:
                    r3[ps] = c1
                r3 = [r3[-1]] + r3[:-1]                      # der Ring dreht: Inhalt von Ort p nach p + 1
                z = (tuple(r3), tuple(n2))
                if z not in index:
                    if max_zustaende is not None and len(zust) >= max_zustaende:
                        raise ValueError("mehr als %d Zustände" % max_zustaende)
                    index[z] = len(zust)
                    zust.append(z)
                kanten.append((i, index[z], pw * pe))
        e_raum.append(er)
        e_take.append(et)
        i += 1
    return zust, kanten, e_raum, e_take


def kette_bruch(L, cpos, spos, q, pc, anteile, max_zustaende=600):
    """Exakter Durchsatz X (Räumungen je Tick) in Brüchen, Entnahmen je Tick und Zahl der Zustände. pc und anteile müssen `Fraction` sein."""
    zust, kanten, e_raum, e_take = uebergaenge(L, cpos, spos, q, Fraction(pc), [Fraction(a) for a in anteile], max_zustaende)
    nz = len(zust)
    A = [[Fraction(0)] * (nz + 1) for _ in range(nz)]            # π (P − I) = 0 transponiert, Zeile 0 durch die Normierung Σπ = 1 ersetzt
    for von, nach, p in kanten:
        A[nach][von] += p
    for k in range(nz):
        A[k][k] -= 1
    A[0] = [Fraction(1)] * nz + [Fraction(1)]
    for col in range(nz):
        piv = next(r for r in range(col, nz) if A[r][col] != 0)
        A[col], A[piv] = A[piv], A[col]
        pv = A[col][col]
        A[col] = [v / pv for v in A[col]]
        for r in range(nz):
            if r != col and A[r][col] != 0:
                f = A[r][col]
                A[r] = [a - f * b for a, b in zip(A[r], A[col])]
    pi = [A[k][nz] for k in range(nz)]
    X = sum(p * e for p, e in zip(pi, e_raum))
    T = sum(p * e for p, e in zip(pi, e_take))
    return X, T, nz


def kette_dicht(L, cpos, spos, q, pc, anteile, max_zustaende=3000):
    """Wie `kette_bruch`, in Gleitkomma mit numpy (dichtes Gleichungssystem). Rückgabe: X, Entnahmen je Tick, Zahl der Zustände, größter Rest der Stationärgleichung."""
    zust, kanten, e_raum, e_take = uebergaenge(L, cpos, spos, q, float(pc), [float(a) for a in anteile], max_zustaende)
    nz = len(zust)
    P = np.zeros((nz, nz))
    for von, nach, p in kanten:
        P[von, nach] += p
    A = P.T - np.eye(nz)
    A[0, :] = 1.0
    b = np.zeros(nz)
    b[0] = 1.0
    pi = np.linalg.solve(A, b)
    rest = float(np.abs(P.T @ pi - pi).max())
    return float(pi @ np.array(e_raum)), float(pi @ np.array(e_take)), nz, rest
